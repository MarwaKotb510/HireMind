"""Backend grounding validator (the part the model cannot talk its way around)."""
from __future__ import annotations

import difflib
import re

from .kb_store import KnowledgeBase
from .keyword_router import normalize
from .schemas_rag import ModelOutput

MAX_STEPS = 6

# Positive promises / directives that must never reach the user.
PROMISE_PATTERNS = [
    r"\bi (can )?guarantee\b", r"\bwe guarantee\b", r"\bguaranteed (job|salary|income|employment)\b",
    # FIX: was r"you will (get|land|find|become|...)" which also blocked harmless sentences such as
    # "you will find the stages below" or "you will become comfortable with Excel". Now it only fires
    # when the promise is about a job / role / salary.
    r"\byou will (definitely |surely )?(get|land|find|be hired|earn|become)\b.{0,30}\b(job|role|position|offer|salary|income|analyst|developer|engineer|scientist|tester)\b",
    r"\byou('| a)?re (sure|certain) to\b",
    r"\byou should (quit|leave|resign)\b", r"\bquit your (current )?job\b(?! without)",
    r"\bsalary (of|will be|around|up to)\b", r"\bearn \$?\d",
    r"هتتوظف", r"هتشتغل (اكيد|فعلا)", r"مضمون (هتتوظف|الوظيفه|الشغل)", r"اترك شغلك", r"سيب شغلك", r"مرتب (هيكون|حوالي)",
]
_PROMISE = [re.compile(p) for p in PROMISE_PATTERNS]
_URL = re.compile(r"https?://[^\s)\]>\"']+")


def _norm_words(text: str) -> str:
    t = normalize(text)
    t = re.sub(r"[^\w\s+#]", " ", t)
    return re.sub(r"\s+", " ", t).strip()


def _all_text(out: ModelOutput) -> str:
    parts = [out.reply, *out.quick_replies]
    for s in out.steps:
        parts += [s.title, s.next_action, s.requirement, s.reasoning]
    return "\n".join(parts)


def validate(out: ModelOutput, retrieved_ids: set[str], user_text: str, kb: KnowledgeBase,
             retrieved_text: str) -> list[str]:
    """Return a list of problems. Empty list = the answer may be shown."""
    problems: list[str] = []

    if not out.reply.strip():
        problems.append("reply is empty")
    if len(out.steps) > MAX_STEPS:
        problems.append(f"too many steps ({len(out.steps)}), max {MAX_STEPS}")

    corpus = _norm_words(user_text)
    seen_ids: set[str] = set()
    for s in out.steps:
        if s.id in seen_ids:
            problems.append(f"duplicate step id {s.id}")
        seen_ids.add(s.id)
        if not s.title.strip() or not s.next_action.strip():
            problems.append(f"step {s.id} needs a title and a next action")
        if not s.chunk_ids:
            problems.append(f"step {s.id} cites no chunk_ids")
        for cid in s.chunk_ids:
            if cid not in retrieved_ids:
                problems.append(f"step {s.id} cites {cid}, which is not in CONTEXT")
        uw = _norm_words(s.user_words)
        if len(uw) < 3:
            problems.append(f"step {s.id} has no user_words")
        elif uw not in corpus:
            problems.append(f"step {s.id} user_words is not an exact quote from the USER TEXT")

    text = _all_text(out)
    low = text.lower()
    for pat in _PROMISE:
        if pat.search(low) or pat.search(normalize(text)):
            problems.append(f"contains a promise or directive matching /{pat.pattern}/")
            break

    for url in set(_URL.findall(text)):
        if url.rstrip(".,") not in retrieved_text:
            problems.append(f"link {url} is not in CONTEXT")

    return problems


# --------------------------------------------------------------------------- coaching quality
# These are NOT safety checks. They never block the very last attempt; the pipeline only uses them to ask
# the model for one better draft (a bot that repeats itself or asks three questions is not coaching).
_Q = re.compile(r"[?؟]")


def quality_problems(out: ModelOutput, prior_bot_texts: list[str]) -> list[str]:
    problems: list[str] = []
    reply = (out.reply or "").strip()
    for prev in prior_bot_texts[-2:]:
        if prev and difflib.SequenceMatcher(None, normalize(reply), normalize(prev)).ratio() > 0.8:
            problems.append("the reply repeats your previous answer; move the conversation forward with NEW content")
            break
    if len(_Q.findall(reply)) > 2:
        problems.append("the reply asks several questions; ask exactly ONE question, at the end")
    return problems