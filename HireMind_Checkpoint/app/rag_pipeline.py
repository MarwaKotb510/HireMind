"""The full RAG flow: guardrails -> retrieve -> prompt -> model -> validate (retry once) -> assemble.

What changed:
  * Retrieval now sees the conversation (earlier user turns + tracks already mentioned + the user's intent),
    so "make me a roadmap", "I have 2 hours a day" or "yes" are no longer out-of-scope one-liners.
  * Diagnostics: every failure path logs WHY (invalid JSON / truncated / validation problems), and a
    truncated or malformed JSON is salvaged (its "reply" text is shown) instead of showing the generic fallback.
  * Coaching-quality checks (repeating the previous answer, several questions) trigger ONE better draft, but can
    never turn a safe answer into a fallback.
"""
from __future__ import annotations

import json
import logging
import re
from typing import Callable

from pydantic import ValidationError

from . import guardrails
from .fallbacks import (ACCEPT_ACK, ACCEPT_QR, FALLBACK_QR, LANG_SWITCHED, NO_EVIDENCE, SOURCE_STATUS, SOURCES_INTRO,
                        SOURCES_OUTRO, VALIDATION_FAILED, lang_key)
from .kb_store import KnowledgeBase
from .keyword_router import Retriever, detect_intent, detect_tracks, resolve_track
from .prompt_builder import (SYSTEM_RULES, build_user_prompt, format_context, format_sources, prior_history,
                             user_text_corpus)
from .schemas_rag import ChatRequest, ChatResponse, ModelOutput, StepOut, WhyItem
from .text_cleanup import clean_text
from .validator import quality_problems, validate

log = logging.getLogger("rag")

# generate(system_instruction, user_prompt) -> raw JSON string. Any API error should be raised
# (the route maps it to 502/503 exactly like the existing /chat).
Generate = Callable[[str, str], str]

_REPLY_FIELD = re.compile(r'"reply"\s*:\s*"((?:[^"\\]|\\.)*)', re.S)


def _parse(raw: str) -> ModelOutput:
    raw = raw.strip()
    raw = re.sub(r"^```(?:json)?|```$", "", raw, flags=re.M).strip()
    return ModelOutput.model_validate(json.loads(raw))


def _salvage(raw: str) -> ModelOutput | None:
    """The JSON is broken or cut off, but the "reply" text may be complete: keep it (no steps)."""
    m = _REPLY_FIELD.search(raw or "")
    if not m:
        return None
    try:
        text = json.loads('"' + m.group(1) + '"').strip()
    except json.JSONDecodeError:
        text = m.group(1).replace("\\n", "\n").replace('\\"', '"').strip()
    return ModelOutput(reply=text, quick_replies=[], steps=[]) if len(text) >= 20 else None


def _strip_ids(text: str, ids) -> str:
    """Chunk ids are for the backend. If the model leaks them into visible text (e.g. "(DA-requirements)"), remove them."""
    if not text:
        return text
    text = re.sub(r"\s*[\(\[]\s*[CS]\d{1,2}(?:\s*[,،;]\s*[CS]\d{1,2})*\s*[\)\]]", "", text)   # "(C1)", "(C1, C2)", "(S03)"
    alt = "|".join(re.escape(i) for i in sorted(ids, key=len, reverse=True))
    if not alt:
        return text
    one = rf"(?:{alt})"
    text = re.sub(rf"\s*[\(\[]\s*{one}(?:\s*[,،;]\s*{one})*\s*[\)\]]", "", text)   # "(DA-fit, DS-fit)"
    text = re.sub(rf"\s*(?<![\w-]){one}(?![\w-])", "", text)                          # bare ids
    return re.sub(r"[ \t]{2,}", " ", text).strip()


class RagPipeline:
    def __init__(self, kb: KnowledgeBase, generate: Generate, model_name: str | None = None, retriever=None):
        self.kb = kb
        self.retriever = retriever or Retriever(kb)   # any object with retrieve(query, tracks, language, ...)
        self.generate = generate
        self.model_name = model_name

    # ------------------------------------------------------------------
    def handle(self, req: ChatRequest) -> ChatResponse:
        # 0a. language: an explicit "switch to English" request, or an Arabic message while the page says English
        switch = guardrails.language_request(req.message) if not req.action else None
        language = switch or (guardrails.detect_language(req.message, req.language) if not req.action else req.language)
        if language != req.language:
            req = req.model_copy(update={"language": language})
        lk = lang_key(req.language)
        if switch:
            return ChatResponse(reply=LANG_SWITCHED[lk], mode="info", quick_replies=FALLBACK_QR[lk],
                                grounded_in_knowledge_base=False, switch_language=switch)

        # 0. deterministic action: accept needs no model
        if req.action and req.action.type == "accept":
            steps = [StepOut(id=s.id, title=s.title, next_action=s.next_action,
                             status="accepted" if s.id == req.action.step_id else s.status) for s in req.steps]
            return ChatResponse(reply=ACCEPT_ACK[lk].format(sid=req.action.step_id), mode="action_ack",
                                quick_replies=ACCEPT_QR[lk], steps=steps, grounded_in_knowledge_base=False)

        # 1. safety check before generation
        guard = guardrails.precheck(req.message, req.language)
        if guard:
            return ChatResponse(reply=guard.reply[lk], mode=guard.mode, quick_replies=guard.quick_replies[lk],
                                grounded_in_knowledge_base=False, reset_session=guard.reset_session)

        # 1b. "where does your information come from / how sure are you" is answered from the sources registry
        if not req.action and guardrails.is_sources_question(req.message):
            return self._sources_reply(lk)

        # 2. retrieve, using the whole conversation (not just the last message)
        hist = prior_history(req)
        user_turns = [t.text for t in hist if t.role == "user"]
        bot_turns = [t.text for t in hist if t.role == "bot"]
        history_query = "\n".join(user_turns[-6:])
        query = " ".join(x for x in [req.message, req.profile.field, req.profile.skills, req.profile.interests,
                                     req.action.note if req.action else ""] if x)
        intent = detect_intent(req.message, hist) if not req.action else "explore"
        # tracks the conversation already pointed at, newest first: what the USER said wins over what the coach said
        hints = []
        for tr in (detect_tracks(req.message) + [x for t in reversed(user_turns) for x in detect_tracks(t)]
                   + [x for t in reversed(bot_turns) for x in detect_tracks(t)]
                   + [x for s in req.steps for x in detect_tracks(s.title + " " + s.next_action)]):
            if tr not in hints:
                hints.append(tr)
        sel = resolve_track(req.profile.track)
        result = self.retriever.retrieve(query, [sel] if sel else None, req.language,
                                         history_query=history_query, intent=intent, hint_tracks=hints)
        log.info("retrieve: intent=%s mode=%s tracks=%s chunks=%d history_turns=%d",
                 intent, result.mode, result.candidate_tracks, len(result.chunks), len(hist))
        if not result.enough_evidence:
            return ChatResponse(reply=NO_EVIDENCE[lk], mode="fallback", quick_replies=FALLBACK_QR[lk],
                                grounded_in_knowledge_base=False)

        # 3-5. generate, validate, retry once with stricter grounding
        corpus = user_text_corpus(req)
        retrieved_text = format_context(result) + "\n" + format_sources(result, self.kb)   # links from SOURCES are allowed too
        problems: list[str] = []
        out: ModelOutput | None = None
        candidate: ModelOutput | None = None        # a safe answer that only had coaching-quality problems
        last_raw = ""
        parse_failed = False                        # salvage is ONLY for broken/cut JSON, never for failed validation
        for attempt in range(2):
            last = attempt == 1
            raw = self.generate(SYSTEM_RULES, build_user_prompt(req, result, problems or None, kb=self.kb))
            last_raw = raw or last_raw
            parse_failed = False
            try:
                out = _parse(raw)
            except (json.JSONDecodeError, ValidationError) as e:
                parse_failed = True
                log.warning("attempt %d: model output not usable (%s), chars=%d, tail=%r",
                            attempt + 1, type(e).__name__, len(raw or ""), (raw or "")[-100:])
                problems = ["the output was not valid, complete JSON for the schema; it may have been cut off, so keep the reply and steps shorter"]
                out = None
                continue
            hard = validate(out, result.ids, corpus, self.kb, retrieved_text)
            if hard:
                log.warning("attempt %d: validation failed: %s", attempt + 1, hard)
                problems, out = hard, None
                continue
            soft = quality_problems(out, bot_turns)
            if soft and not last:
                log.info("attempt %d: quality issues, asking for a better draft: %s", attempt + 1, soft)
                problems, candidate, out = soft, out, None
                continue
            break

        if out is None and candidate is not None:       # 2nd attempt failed hard, but the 1st was safe
            out = candidate
        if out is None and parse_failed:                # truncated / malformed JSON: show the reply text if it is safe
            salvaged = _salvage(last_raw)
            if salvaged and not validate(salvaged, result.ids, corpus, self.kb, retrieved_text):
                log.warning("using salvaged reply text from malformed JSON")
                out = salvaged
        if out is None:
            return ChatResponse(reply=VALIDATION_FAILED[lk], mode="fallback", quick_replies=FALLBACK_QR[lk],
                                grounded_in_knowledge_base=False, retrieved_chunk_ids=sorted(result.ids))

        return self._assemble(out, req, result)

    # ------------------------------------------------------------------
    def _assemble(self, out: ModelOutput, req: ChatRequest, result) -> ChatResponse:
        kb = self.kb
        steps, why = [], {}
        status = {s.id: s.status for s in req.steps}
        for s in out.steps:
            source_ids = sorted({sid for cid in s.chunk_ids for sid in kb.chunks[cid].source_ids})
            new_status = "suggested"
            if req.action and req.action.step_id == s.id:
                new_status = "edited" if req.action.type == "edit" else "suggested"
            elif status.get(s.id) in ("accepted",):
                new_status = "accepted"
            steps.append(StepOut(id=s.id, title=s.title, next_action=s.next_action, status=new_status))
            why[s.id] = WhyItem(
                user_words=s.user_words, track_requirement=s.requirement, reasoning=s.reasoning,
                chunk_ids=s.chunk_ids, source_ids=source_ids,          # source ids come from the KB, not the model
                sources=kb.source_info(source_ids),
                label=kb.label_for(s.chunk_ids),                       # label comes from the registry, not the model
            )
        grounded = bool(steps)
        ids = kb.chunks.keys()
        lk = lang_key(req.language)

        def tidy(text: str) -> str:          # remove leaked ids, then evidence codes, "\\n", ** and citation leftovers
            return clean_text(_strip_ids(text, ids), lk)

        for st in steps:
            st.title, st.next_action = tidy(st.title), tidy(st.next_action)
        for item in why.values():
            item.track_requirement, item.reasoning = tidy(item.track_requirement), tidy(item.reasoning)
        return ChatResponse(
            reply=tidy(out.reply), mode="recommendation" if grounded else "clarifying",
            quick_replies=[tidy(q) for q in out.quick_replies[:4]], steps=steps, why=why,
            grounded_in_knowledge_base=grounded, retrieved_chunk_ids=sorted(result.ids), model=self.model_name,
        )

    # ------------------------------------------------------------------
    def _sources_reply(self, lk: str) -> ChatResponse:
        """Built from the registry (not by the model): the sources, whether the team reviewed them, and when."""
        st = SOURCE_STATUS[lk]
        lines = []
        for sid in sorted(self.kb.sources):
            src = self.kb.sources[sid]
            if src.internal:
                status = st["internal"]
            elif self.kb.source_is_verified(sid):
                status = st["reviewed"].format(date=src.last_reviewed)
            else:
                status = st["unreviewed"]
            lines.append(f"- {src.title}: {status}")
        text = SOURCES_INTRO[lk] + "\n" + "\n".join(lines) + "\n\n" + SOURCES_OUTRO[lk]
        return ChatResponse(reply=text, mode="info", quick_replies=FALLBACK_QR[lk], grounded_in_knowledge_base=False)
