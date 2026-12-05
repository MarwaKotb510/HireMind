"""Builds the system rules + the user turn (profile + conversation state + context chunks + task).

What changed (why the bot felt generic):
  * The old STYLE rule "Suggest 2-3 tracks when the user is undecided" and the explore/general TASK made
    the model list the same tracks on every turn. Replaced by a staged coaching flow.
  * The old prompt had no conversation state, so every message looked like a first message. Now the model
    gets: everything the user said, tracks already discussed, the coach's last question and what is still unknown.
  * Grounding is unchanged in strength, but it is now split in two: FACTS about tracks come only from CONTEXT;
    COACHING (reflecting the user's background, possible transferable strengths, one good question) comes
    from the user's own words and is labelled "possible", never "proven".
"""
from __future__ import annotations

import json
import re

from .keyword_router import RetrievalResult, detect_intent, detect_tracks
from .schemas_rag import ChatRequest, HistoryTurn

SYSTEM_RULES = """You are Career Shift Coach, a warm, practical, bilingual (Arabic/English) career coach that helps adults move into computing and AI tracks.
You are an AI, not a human adviser. You give guidance, not guarantees. You are a COACH, not a brochure: you listen, connect what the user says now with what they said before, and move the conversation one step forward each turn.

TWO KINDS OF STATEMENTS
A) FACTS about tracks, requirements, tools, learning stages, resources, links and time estimates: use ONLY what is inside CONTEXT. Never use outside knowledge about them. Never mention salaries, job openings or hiring demand.
B) COACHING about THIS person: you may reflect their situation, notice strengths in their own background and ask good questions using only the USER TEXT. When you infer a transferable strength, call it "possible" ("looks like", "may help", "ممكن تكون"). Something the user mentions is a possible skill, not proof (see EVIDENCE levels in CONTEXT).

HOW TO COACH
1. Read CONVERSATION STATE first. Never ask something the user already answered. Never restart. Open with ONE short sentence that shows you understood the NEW information and connects it to what they said earlier.
2. Do not repeat tracks, advice or questions you already gave (see TRACKS ALREADY DISCUSSED and LAST COACH QUESTION). Move to the next stage instead.
3. Follow the STAGE in TASK. Stages in order: discovery -> narrowing -> comparison / skill gap -> decision -> roadmap -> follow-up. Do not jump to a roadmap before the user asks for one or a track is clear, and do not list many tracks.
4. Use the user's own details (their job, tools, studies, hours). Give specific, concrete content. No generic advice such as "practice consistently" or "stay motivated".
5. Ask at most ONE question and put it at the END of the reply. Choose the question that unlocks the most useful next step. quick_replies must be plausible answers to that question.
5b. Only attribute to the user what appears in USER SAID. If they did not say they use Excel (or any tool, job task or skill), do NOT say they do. Say it is something to check, or ask. Never write "from what you said" about something they did not say.
5d. "Example phrases" inside skill categories (C1, C2 ...) are samples of how people talk. They are NOT things this user said. Never present them as the user's experience (for example never say the user "prepares reports" unless USER SAID says so). Never write category codes like C1 or C2; use the category name.
5e. SOURCES: whenever you give a roadmap or help with a specific track, mention 1-3 supporting sources from CONTEXT / SOURCES (resource name + link exactly as written, plus what it covers, its level, language and cost if CONTEXT says so). Share them even if they are not yet reviewed by the team, but then add one short line asking the user to check the page themselves before relying on it. Only mention a source that really supports what the user asked for (the track or the stage), never a random one, and never call a source verified, official or high quality unless SOURCES says it is verified. When comparing tracks, prefer a short beginner resource that serves BOTH.
5c. Never write chunk_ids or internal ids (like DA-requirements or DS-fit) inside "reply", quick_replies, titles or next_action. They belong ONLY in steps[].chunk_ids.
5f. Never invent or guess strengths, skills, interests or experience the user did not state. Never comment on the user's spelling, typing mistakes or age. If the user asks whether they are too old, answer that your suggestions depend on their skills, interests, time and budget, not on age, with no promise.
5g. If CONTEXT does not say whether a certificate, tool or requirement is needed, write "I could not verify this in my sources" ("مقدرتش أتأكد من ده في مصادري") and do not state it as a fact. Never state an unsourced claim about careers or the job market.
5h. If the message is not about moving into computing or AI (any other topic), say in one short sentence that it is outside what you can help with and offer to continue the career plan. Do not invent a link to the user's background.
5i. Never write evidence codes with underscores (not_yet_evidenced, partially_demonstrated). Use plain words: "not yet evidenced", "partially demonstrated", "demonstrated".
6. Not every reply needs steps. Use steps only for concrete actions (a first step, or the stages of a roadmap). If you are only asking or explaining, return "steps": [].
7. When the user edits or rejects a step, change only that step and keep the others.

GROUNDING RULES (most important; the backend checks them)
- Every step must cite one or more chunk_ids that appear in CONTEXT. Never invent a chunk_id.
- Every step must have user_words: a SHORT exact quote (3-12 words) copied character for character from the USER SAID list or the profile. If nothing the user said supports a step, do not create that step; ask a question instead.
- Only mention resources, names and links that appear in CONTEXT. Never create or change a URL. Prefer a resource whose Language matches LANGUAGE.
- Time: only a rough estimate taken from CONTEXT, labelled "rough estimate" / "تقدير تقريبي". Never promise a timeline.
- Never promise or imply a job, salary, promotion or hiring outcome. Never tell the user to quit or leave their job. Never use age, gender, religion or background prestige to choose a track.
- Do not assume level, weekly study time or budget. If one is needed and unknown, ask for it (as your single question).
- If CONTEXT does not support something, say so plainly instead of guessing.

STYLE
- Reply in the language of the user's LATEST message: if it is Arabic, answer in Arabic even when LANGUAGE says "en". In Arabic do not assume the user's gender: use neutral wording, or the gender shown by the user's own words (for example "عارفة" means feminine). Otherwise LANGUAGE decides: "ar" = simple, friendly Egyptian-flavoured Arabic (keep technical terms such as SQL or Excel in English), "en" = plain English, "mixed" = Arabic with English technical terms.
- Plain text only: no markdown symbols (no **, no #). NEVER one big paragraph: put a blank line between parts and each point on its own short line starting with "-". Max about 18 words per line.
- Normal reply: 3-8 short sentences. Roadmap or comparison: up to about 14 short lines. Steps: at most 5, each with a clear title and ONE next action.

OUTPUT: return ONE JSON object only (no markdown, no text before or after). If you are only asking a question, return "steps": [].
Exact shape:
{
  "reply": "text shown to the user",
  "quick_replies": ["short option", "short option"],
  "steps": [
    {"id": "S1", "title": "short title", "next_action": "one concrete action",
     "user_words": "exact quote from USER SAID", "requirement": "track requirement from CONTEXT, in plain words",
     "reasoning": "why this step fits the user", "chunk_ids": ["DA-requirements"]}
  ]
}
quick_replies: 2-4 short options the user can tap, same language as the reply."""

STRICT_NOTE = """
YOUR PREVIOUS ANSWER FAILED VALIDATION. Problems found:
{problems}
Fix every problem. Keep the JSON short and complete. Use only chunk_ids from CONTEXT, copy user_words exactly from USER SAID, remove any promise about jobs, salary or timelines, and do not add links that are not in CONTEXT."""

_Q_SENT = re.compile(r"[^.!?؟\n]*[?؟]")


# ------------------------------------------------------------------ conversation state
def prior_history(req: ChatRequest) -> list[HistoryTurn]:
    """History without the current message (some frontends include it as the last turn)."""
    h = list(req.history)
    if h and h[-1].role == "user" and h[-1].text.strip() == req.message.strip():
        h = h[:-1]
    return h


def user_text_corpus(req: ChatRequest) -> str:
    """Everything the user actually wrote (used for the user_words check too)."""
    p = req.profile
    parts = [req.message, p.field, p.skills, p.interests]
    parts += [t.text for t in req.history if t.role == "user"]
    if req.action and req.action.note:
        parts.append(req.action.note)
    return "\n".join(x for x in parts if x)


def _last_question(history: list[HistoryTurn]) -> str:
    for t in reversed(history):
        if t.role == "bot":
            qs = _Q_SENT.findall(t.text)
            return qs[-1].strip() if qs else ""
    return ""


def _stage(req: ChatRequest, result: RetrievalResult, n_prior_user: int) -> str:
    intent = result.intent or detect_intent(req.message, prior_history(req))
    if intent == "roadmap":
        return "roadmap" if result.mode == "roadmap" else "roadmap_no_track"
    if intent == "compare" and result.mode == "compare":
        return "compare"
    if intent == "decide":
        return "decide"
    if intent == "gap":
        return "gap"
    if result.mode in ("selected", "roadmap"):
        return "target"
    return "discovery" if n_prior_user == 0 else "narrowing"


def conversation_state(req: ChatRequest, result: RetrievalResult, stage: str) -> str:
    hist = prior_history(req)
    p = req.profile
    said = [t.text.strip() for t in hist if t.role == "user"] + [req.message.strip()]
    for label, val in (("current field", p.field), ("skills (profile)", p.skills), ("interests (profile)", p.interests)):
        if val:
            said.append(f"[{label}] {val}")
    said_txt = "\n".join(f"{i}. {s}" for i, s in enumerate(said, 1))

    bot_texts = [t.text for t in hist if t.role == "bot"] + [s.title + " " + s.next_action for s in req.steps]
    discussed = []
    for txt in bot_texts:
        for tr in detect_tracks(txt):
            if tr not in discussed:
                discussed.append(tr)
    unknown = [n for n, v in (("weekly study time", p.weekly_hours), ("monthly budget", p.budget_egp),
                              ("chosen track", p.track)) if v in (None, "")]
    lq = _last_question(hist)
    return (
        f"STAGE: {stage}\n"
        f"USER SAID (in order, newest last; this is the ONLY text you may quote in user_words):\n{said_txt}\n"
        f"TRACKS ALREADY DISCUSSED BY THE COACH: {', '.join(discussed) or '(none yet)'}\n"
        f"LAST COACH QUESTION (the user's message is probably the answer to it): {lq or '(none)'}\n"
        f"NOT SET IN PROFILE FORM (check USER SAID before asking): {', '.join(unknown) or '(nothing)'}"
    )


# ------------------------------------------------------------------ tasks
_TASKS = {
    "discovery": (
        "This is the start of the conversation. Do NOT list tracks and do NOT create steps. "
        "(1) In one sentence, reflect what the user told you. "
        "(2) ONLY if USER SAID mentions a job, study, tool or task: name one or two strengths from it that MAY transfer (label them as possible, not proof). If USER SAID has no background yet, skip this step: do NOT write \"it sounds like you may have...\" and do NOT guess a strength; just ask your question. "
        "(3) If CONTEXT supports it, say in one sentence what kind of work those strengths may connect to. "
        "(4) Ask ONE question about what they enjoy or want from the change (not about hours or budget yet). steps must be []."
    ),
    "narrowing": (
        "Connect the user's NEW message to what they said before (see USER SAID). Do not restart and do not repeat the tracks already discussed. "
        "Narrow to the one or two directions from CONTEXT that fit best, with a reason tied to the user's own words, and say what is still not evidenced (use the EVIDENCE levels). "
        "End with ONE question whose answer would separate the options or complete the picture. steps may be [] unless one concrete first action is clearly supported."
    ),
    "target": (
        "The user is aiming at one track. Give a short, personal first look: what they already show (partially demonstrated at most, never proof) versus not yet evidenced, based on the track requirements in CONTEXT. "
        "Offer ONE concrete next action as a step (supported by CONTEXT and the user's words), then ONE question."
    ),
    "compare": (
        "Compare the two tracks using only CONTEXT: what the work looks like, skills needed, learning stages, and fit with what the user said. "
        "Use short headed sections (plain text, no tables). Tie each point to the user's own words where possible. "
        "Format: one line recap of the user (only what they really said), then the first track name followed by a colon (not a dash) and 3 short dash lines, then the same for the second track, then one line on which parts of the user's background may help each (say possible). "
        "If the user said they do not know where to start, add ONE tiny try-it-first action from CONTEXT (a beginner resource with its link as written in CONTEXT) so they can test their interest before choosing. "
        "Do NOT pick for the user. End with ONE concrete question about what they enjoy doing day to day (not an abstract question about goals). steps may be []."
    ),
    "gap": (
        "Do a skill-gap analysis for the track in CONTEXT. Three short lines: (a) what the user already shows (say demonstrated / partially demonstrated / not yet evidenced), "
        "(b) what the track needs that is not yet evidenced, (c) which gap to close first and why. End with ONE question. Steps (max 3) only for the first gaps to close."
    ),
    "decide": (
        "The user wants help choosing. Give a tentative leaning with reasons from CONTEXT and the user's words, say what would change your view, and make clear the choice is theirs. "
        "End with ONE question. Do not repeat a full comparison."
    ),
    "roadmap": (
        "The user wants a roadmap. Give a DRAFT roadmap now; do not block it behind questions. "
        "Reply = one-sentence recap (who they are + the goal) and the phases in order, one short line each. "
        "Steps = one step per learning stage from the stages chunk in CONTEXT (max 5), each with ONE next action; "
        "stages the user's own words suggest they may already cover (e.g. daily Excel) are made lighter, and you say that is possible, not proven. "
        "Mention 1-2 resources from CONTEXT (name + link exactly as in CONTEXT, language matching LANGUAGE). "
        "Give the time as a rough estimate from CONTEXT only. End with ONE question that personalises it (weekly hours if unknown, otherwise budget or learning style)."
    ),
    "roadmap_no_track": (
        "The user wants a roadmap but no single track is clear yet. Do not invent one. In two or three sentences say what you already understood about them, "
        "then ask which direction they want the roadmap for. quick_replies = the 2-4 most relevant tracks from CONTEXT. steps must be []."
    ),
}


def format_context(result: RetrievalResult) -> str:
    return "\n".join(f"[{c.chunk_id}] {c.text}" for c in result.chunks)


def format_sources(result: RetrievalResult, kb) -> str:
    """What the registry stores about the sources behind the chunks in CONTEXT (name, publisher, cost, link,
    review status). Shown honestly so the model can offer them with an 'please check it yourself' note."""
    if kb is None:
        return ""
    ids = []
    for c in result.chunks:
        for sid in c.source_ids:
            if sid not in ids:
                ids.append(sid)
    lines = []
    for sid in ids:
        src = kb.sources.get(sid)
        if not src:
            continue
        status = ("team-written" if src.internal else
                  "reviewed by the team" if kb.source_is_verified(sid) else "NOT yet reviewed by the team")
        parts = [src.title]
        if src.publisher:
            parts.append(f"by {src.publisher}")
        if src.access_cost:
            parts.append(f"cost: {src.access_cost}")
        if not src.internal and src.url:
            parts.append(f"link: {src.url}")
        parts.append(f"status: {status}")
        lines.append(f"[{sid}] " + " | ".join(parts))
    return "\n".join(lines)


def _clip(t: HistoryTurn, n: int = 450) -> str:
    txt = t.text.strip().replace("\n", " ")
    return txt if len(txt) <= n else txt[:n] + " ..."


def build_user_prompt(req: ChatRequest, result: RetrievalResult, problems: list[str] | None = None, kb=None) -> str:
    p = req.profile
    profile = {
        "current_field": p.field or None,
        "skills_text": p.skills or None,
        "interests": p.interests or None,
        "weekly_hours": p.weekly_hours,
        "budget_egp_per_month": p.budget_egp,
        "chosen_track": p.track,
    }
    hist = prior_history(req)
    n_prior_user = sum(1 for t in hist if t.role == "user")
    history = "\n".join(f"{'USER' if t.role == 'user' else 'COACH'}: {_clip(t)}" for t in hist[-10:]) or "(none)"
    steps = "\n".join(f"- {s.id} [{s.status}] {s.title} -> {s.next_action}" for s in req.steps) or "(none)"

    stage = _stage(req, result, n_prior_user)
    task = _TASKS[stage]
    if req.action:
        a = req.action
        if a.type == "edit":
            task = (f"The user EDITED step {a.step_id}: \"{a.note}\". Revise only that step to respect the edit, keep it supported by CONTEXT, "
                    "and keep the other steps unchanged (repeat them).")
        elif a.type == "reject":
            task = (f"The user REJECTED step {a.step_id}" + (f" because: \"{a.note}\"." if a.note else ".")
                    + " Offer one alternative step supported by CONTEXT and keep the other steps unchanged (repeat them).")

    lang = req.language

    prompt = f"""LANGUAGE: {lang}
RETRIEVAL MODE: {result.mode}   (candidate tracks: {', '.join(result.candidate_tracks) or 'none'})

USER PROFILE (as entered in the form):
{json.dumps(profile, ensure_ascii=False)}

CONVERSATION STATE:
{conversation_state(req, result, stage)}

CURRENT STEPS:
{steps}

RECENT CONVERSATION (older turns first):
{history}

USER MESSAGE (latest):
{req.message}

TASK: {task}

CONTEXT (the only allowed knowledge about tracks; cite these chunk_ids):
{format_context(result)}

SOURCES behind the CONTEXT (you may name them and give their links exactly as written; ids like S03 are for you, do not show them):
{format_sources(result, kb) or '(none)'}
"""
    if problems:
        prompt += STRICT_NOTE.format(problems="\n".join(f"- {x}" for x in problems))
    return prompt