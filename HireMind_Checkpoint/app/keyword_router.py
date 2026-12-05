"""Zero-dependency retriever: BM25 + track hints (Arabic/English).

No embeddings and no extra services, so it runs anywhere the backend runs.
"""
from __future__ import annotations

import math
import re
from collections import Counter, defaultdict
from dataclasses import dataclass, field

from .kb_store import Chunk, KnowledgeBase

TRACKS = ["FE", "BE", "DA", "DS", "QA", "SEC", "DEVOPS", "UX"]

# ---------------------------------------------------------------- text utils
_AR_DIAC = re.compile(r"[\u0617-\u061A\u064B-\u0652\u0640]")
_AR_MAP = str.maketrans({"أ": "ا", "إ": "ا", "آ": "ا", "ى": "ي", "ة": "ه", "ؤ": "و", "ئ": "ي"})
_STOP = {
    "the", "a", "an", "and", "or", "of", "to", "in", "on", "for", "with", "is", "are", "be", "it", "this", "that",
    "i", "my", "me", "you", "your", "at", "as", "by", "can", "do", "does", "not", "no", "from", "how", "what",
    "في", "من", "علي", "الي", "عن", "ان", "انا", "انت", "هو", "هي", "ده", "دي", "ما", "مش", "و", "او", "مع", "كل",
}


def normalize(text: str) -> str:
    t = _AR_DIAC.sub("", (text or "").lower()).translate(_AR_MAP)
    return re.sub(r"\s+", " ", t).strip()


def tokenize(text: str) -> list[str]:
    toks = re.findall(r"[a-z0-9+#]+|[\u0621-\u064A]+", normalize(text))
    out = []
    for t in toks:
        if t.startswith("ال") and len(t) > 4:
            t = t[2:]
        if len(t) < 2 or t in _STOP:
            continue
        out.append(t)
    return out


# ------------------------------------------------------------- track hints
_RAW_HINTS: dict[str, list[str]] = {
    "FE": ["frontend", "front end", "front-end", "html", "css", "javascript", "react", "web page", "website",
           "واجهات", "فرونت", "مواقع", "ويب"],
    "BE": ["backend", "back end", "back-end", "api", "server", "database", "node", "django", "flask", "fastapi",
           "باك اند", "سيرفر", "قواعد بيانات"],
    "DA": ["data analysis", "data analyst", "analyst", "excel", "power bi", "tableau", "sql", "reports", "dashboard",
           "تحليل بيانات", "تحليل البيانات", "اكسل", "إكسل", "تقارير"],
    "DS": ["data science", "machine learning", "deep learning", "ml", "ai", "model", "neural", "ذكاء اصطناعي",
           "تعلم الاله", "تعلم الالة", "داتا ساينس"],
    "QA": ["qa", "testing", "tester", "test cases", "bug", "quality assurance", "اختبار", "تست", "جوده"],
    "SEC": ["cybersecurity", "cyber security", "security", "hacking", "penetration", "owasp", "سيبراني", "امن المعلومات",
            "امن سيبراني", "اختراق", "حمايه"],
    "DEVOPS": ["devops", "cloud", "docker", "linux", "aws", "azure", "ci/cd", "kubernetes", "سحابه", "لينكس", "ديف اوبس"],
    "UX": ["ux", "ui/ux", "ui", "user experience", "design", "figma", "wireframe", "تصميم", "يو اكس", "تجربه مستخدم"],
}
HINTS = {t: [normalize(k) for k in ks] for t, ks in _RAW_HINTS.items()}

# words showing the user is talking about learning / career in tech, even with no track keyword
_INTENT = [normalize(w) for w in [
    "computer", "computers", "tech", "technology", "career", "job", "learn", "study", "course", "skills", "roadmap",
    "programming", "coding", "software", "transition", "switch", "shift",
    "كمبيوتر", "الكمبيوتر", "تكنولوجيا", "اتعلم", "اتعلم", "اتعلمه", "اشتغل", "شغل", "وظيفه", "مجال", "برمجه", "اتعلم", "ابدا", "ابدأ",
    # roadmap / planning / follow-up wording (a short follow-up must still count as "in scope")
    "plan", "track", "tracks", "skill", "python", "java", "sql", "excel", "beginner", "hours", "budget", "free",
    "خطه", "خطة", "رودماب", "مسار", "مسارات", "تراك", "مهارات", "مهاره", "كورس", "كورسات", "اتحول", "اغير مجالي",
    "ساعات", "ساعه", "ميزانيه", "مجانا", "مجاني", "مبتدئ", "مستوايا",
]]

_GOAL = re.compile(r"\b(become|want to be|aim to be|work as|be an?)\b|ابقي|اكون|اشتغل ك")
_CORE_KINDS = {"track_overview", "track_daily_work", "track_requirements", "track_stages", "track_fit", "track_caveats"}
SEM_WEIGHT = 10.0       # how much a semantic (cosine) score counts next to a BM25 score when ordering chunks
MIN_TRACK_SCORE = 3.0   # minimum BM25 evidence before we trust a track match without a keyword hint

_COMPARE = re.compile(
    r"\b(compare|comparison|versus|vs\.?|difference between|between|torn|confused)\b|"
    r"قارن|مقارنه|الفرق بين|ولا|محتار|حيران", re.I)
# weaker "A or B" wording: only counts as a comparison when TWO different tracks are named
_CHOICE = re.compile(r"\bor\b|(?<![\w])او(?![\w])|بين", re.I)
_ROADMAP = re.compile(
    r"road ?map|study plan|learning plan|learning path|(make|build|give|create|need|want|write).{0,20}\bplan\b|"
    r"where (do|should|can) i (start|begin)|how (do|should|can) i (start|begin)|"
    r"رودماب|رود ماب|خطه|مسار تعلم|ابدا منين|منين ابدا|ابدا ازاي|اتعلم ازاي")
_GAP = re.compile(
    r"skill gap|missing skills|what (do|should) i (need|learn)|what skills|ناقصني|ناقص عندي|"
    r"المهارات (الناقصه|المطلوبه)|اتعلم ايه|محتاج[ه]? اتعلم|ايه اللي ناقص")
_DECIDE = re.compile(
    r"which (one|track|path) (should|is best|fits)|help me (choose|decide|pick)|best (track|path) for me|"
    r"اختار|اي واحد|انهي (واحد|مسار)|الانسب|ايه احسن")
_AFFIRM = re.compile(
    r"^(yes|yeah|yep|ok|okay|sure|go on|continue|go ahead|please|اه|ايوه|ايوا|اجل|نعم|تمام|اوكي|ماشي|كمل|يلا|طيب|موافق[ه]?)[\s.!؟?،,]*$")


def _contains(norm_query: str, key: str) -> bool:
    # Arabic glues "و" (and) / "ب" / "ل" onto the next word: "وData Science", "بExcel", "لPython".
    # For Latin keys only ASCII letters count as word characters, so those prefixes do not hide the keyword.
    if key[:1].isascii() and key[-1:].isascii():
        pat = rf"(?<![a-z0-9+#_]){re.escape(key)}(?![a-z0-9+#_])"
    else:
        pat = rf"(?<![\w+#])(?:وال|بال|لل|ال|و|ب|ل)?{re.escape(key)}(?![\w+#])"
    return re.search(pat, norm_query) is not None


def detect_tracks(query: str) -> list[str]:
    nq = normalize(query)
    scored = []
    for t, keys in HINTS.items():
        n = sum(1 for k in keys if _contains(nq, k))
        if n:
            scored.append((n, t))
    scored.sort(key=lambda x: (-x[0], TRACKS.index(x[1])))
    return [t for _, t in scored]


def has_career_intent(query: str) -> bool:
    nq = normalize(query)
    return any(_contains(nq, w) for w in _INTENT)


def has_goal_phrase(query: str) -> bool:
    return bool(_GOAL.search(normalize(query)))


def is_compare_request(query: str) -> bool:
    nq = normalize(query)
    if _COMPARE.search(nq) or _COMPARE.search(query or ""):
        return True
    return len(detect_tracks(query)) >= 2 and bool(_CHOICE.search(nq))


def detect_intent(message: str, history=()) -> str:
    """What does the user want RIGHT NOW? roadmap | compare | gap | decide | explore.
    Only decides WHICH knowledge to retrieve; the model still makes the coaching decisions.
    A bare 'yes / اه / كمل' inherits the intent of the coach's last offer."""
    nq = normalize(message)
    if _AFFIRM.match(nq):
        last_bot = next((t.text for t in reversed(list(history)) if t.role == "bot"), "")
        nb = normalize(last_bot)
        if _ROADMAP.search(nb):
            return "roadmap"
        if is_compare_request(last_bot) and len(detect_tracks(last_bot)) >= 2:
            return "compare"
        return "explore"
    if is_compare_request(message) and len(detect_tracks(message)) >= 2:
        return "compare"
    if _ROADMAP.search(nq):
        return "roadmap"
    if _GAP.search(nq):
        return "gap"
    if _DECIDE.search(nq):
        return "decide"
    return "explore"


def latest_tracks(texts: list[str]) -> list[str]:
    """Tracks mentioned in `texts` (newest text first), de-duplicated, keeping that recency order."""
    seen: list[str] = []
    for t in texts:
        for tr in detect_tracks(t):
            if tr not in seen:
                seen.append(tr)
    return seen


def resolve_track(value: str | None) -> str | None:
    """Turn 'DA', 'Data Analysis', 'تحليل بيانات' ... into a track code."""
    if not value:
        return None
    v = value.strip()
    if v.upper() in TRACKS:
        return v.upper()
    found = detect_tracks(v)
    return found[0] if found else None


# ------------------------------------------------------------------ results
@dataclass
class RetrievalResult:
    chunks: list[Chunk]
    mode: str                       # selected | roadmap | compare | explore | general | none
    candidate_tracks: list[str] = field(default_factory=list)
    scores: dict[str, float] = field(default_factory=dict)
    enough_evidence: bool = False
    intent: str = ""                # roadmap | compare | gap | decide | explore (set by retrieve)

    @property
    def ids(self) -> set[str]:
        return {c.chunk_id for c in self.chunks}


class Retriever:
    K1, B = 1.5, 0.75

    def __init__(self, kb: KnowledgeBase):
        self.kb = kb
        self._docs = {cid: tokenize(c.text) for cid, c in kb.chunks.items()}
        self._len = {cid: max(len(t), 1) for cid, t in self._docs.items()}
        self._avgdl = sum(self._len.values()) / max(len(self._len), 1)
        df: Counter = Counter()
        for toks in self._docs.values():
            df.update(set(toks))
        n = len(self._docs)
        self._idf = {t: math.log(1 + (n - d + 0.5) / (d + 0.5)) for t, d in df.items()}
        self._tf = {cid: Counter(toks) for cid, toks in self._docs.items()}

    # ---- scoring ------------------------------------------------------
    def bm25(self, query: str) -> dict[str, float]:
        q = [t for t in tokenize(query) if t in self._idf]
        scores: dict[str, float] = {}
        for cid, tf in self._tf.items():
            s = 0.0
            for t in q:
                f = tf.get(t, 0)
                if f:
                    s += self._idf[t] * f * (self.K1 + 1) / (f + self.K1 * (1 - self.B + self.B * self._len[cid] / self._avgdl))
            if s > 0:
                scores[cid] = s
        return scores

    def _by_kind(self, track: str, kind: str) -> list[Chunk]:
        return [c for c in self.kb.chunks.values() if c.kind == kind and track in c.tracks]

    def _must(self, track: str, kinds: list[str]) -> list[Chunk]:
        out = []
        for k in kinds:
            out.extend(self._by_kind(track, k))
        return out

    def _generic(self, scores: dict[str, float], n: int = 2) -> list[Chunk]:
        cats = [c for c in self.kb.chunks.values() if c.kind == "skill_category"]
        cats.sort(key=lambda c: -scores.get(c.chunk_id, 0))
        picked = [c for c in cats if scores.get(c.chunk_id, 0) > 0][:n]
        ev = self.kb.chunks.get("EVIDENCE-levels")
        if ev:
            picked.append(ev)
        return picked

    # ---- main entry ----------------------------------------------------
    def retrieve(self, query: str, selected_tracks: list[str] | None = None, language: str = "en",
                 k: int = 12, semantic: dict[str, float] | None = None,
                 min_similarity: float = 0.0, history_query: str = "", intent: str | None = None,
                 hint_tracks: list[str] | None = None) -> RetrievalResult:
        """query          : the user's latest message (+ profile text).
        history_query  : what the user said earlier in the chat. Without it a short follow-up such as
                         "I have 2 hours a day" or "make me a roadmap" has no keywords and gets nothing.
        intent         : roadmap | compare | gap | decide | explore (from detect_intent).
        hint_tracks    : tracks the conversation has already pointed at, newest first.
        semantic       : optional {chunk_id: cosine}; improves ORDER and the in-scope check only."""
        intent = intent or detect_intent(query)
        scores = self.bm25(query)
        if history_query:                       # earlier turns count, but less than the latest message
            for cid, sv in self.bm25(history_query).items():
                scores[cid] = scores.get(cid, 0.0) + 0.5 * sv
        order = dict(scores)
        if semantic:
            for cid, sv in semantic.items():
                order[cid] = order.get(cid, 0.0) + SEM_WEIGHT * sv

        hinted = detect_tracks(query)
        hist_hinted = [t for t in (hint_tracks or []) if t in TRACKS]
        for t in detect_tracks(history_query):
            if t not in hist_hinted:
                hist_hinted.append(t)
        pool = hinted + [t for t in hist_hinted if t not in hinted]      # newest evidence first
        selected = [t for t in (selected_tracks or []) if t in TRACKS]

        # ---- mode selection
        compare_ask = is_compare_request(query) or intent == "compare"
        if len(selected) >= 2 or (not selected and len(pool) >= 2 and compare_ask
                                  and (len(hinted) >= 2 or intent == "compare")):
            tracks = (selected or pool)[:2]
            mode = "compare"
        elif intent == "roadmap" and (selected or pool):
            tracks, mode = [(selected or pool)[0]], "roadmap"
        elif selected:
            tracks, mode = selected[:1], "selected"
        elif len(hinted) == 1 and (has_goal_phrase(query) or intent == "gap") and not is_compare_request(query):
            tracks, mode = hinted[:1], "selected"
        else:
            tracks, mode = [], "explore"

        chosen: list[Chunk] = []

        if mode == "compare":
            for t in tracks:
                chosen += self._must(t, ["track_overview", "track_requirements", "track_fit", "track_daily_work"])
            # a short beginner resource that serves BOTH tracks is the best "try it before you choose" step
            shared = [c for c in self.kb.chunks.values()
                      if c.kind == "resource" and all(t in c.tracks for t in tracks)]
            shared.sort(key=lambda c: (-order.get(c.chunk_id, 0), c.chunk_id))
            chosen += shared[:2]
            for t in tracks:
                chosen += self._fill(order, [t], chosen, k, kinds=("resource",), limit=1, language=language)
            chosen += self._generic(order if semantic else scores)
            return self._result(chosen, mode, tracks, scores, True, intent)

        if mode == "roadmap":
            t = tracks[0]
            chosen += self._must(t, ["track_overview", "track_requirements", "track_stages", "track_caveats"])
            chosen += self._fill(order, tracks, chosen, k, kinds=("resource",), limit=4, language=language)
            chosen += self._generic(order if semantic else scores)
            return self._result(chosen, mode, tracks, scores, True, intent)

        if mode == "selected":
            t = tracks[0]
            chosen += self._must(t, ["track_overview", "track_requirements", "track_stages", "track_caveats"])
            chosen += self._fill(order, tracks, chosen, k, kinds=("resource",), limit=3, language=language)
            chosen += self._fill(order, tracks, chosen, k, kinds=("job_description_fictional",), limit=1, language=language)
            chosen += self._generic(order if semantic else scores)
            return self._result(chosen, mode, tracks, scores, True, intent)

        # explore (undecided): score each track from content matches + hints (latest message AND earlier turns)
        track_score: dict[str, float] = defaultdict(float)
        for cid, s in scores.items():
            c = self.kb.chunks[cid]
            if c.kind in _CORE_KINDS:               # resources / fictional JDs are too noisy for ranking
                for t in c.tracks:
                    track_score[t] += s
        for t in list(track_score):
            if track_score[t] < MIN_TRACK_SCORE:    # weak accidental match -> ignore
                del track_score[t]
        for t in hist_hinted:
            track_score[t] += 2.0
        for t in hinted:
            track_score[t] += 3.0
        ranked = [t for t, s in sorted(track_score.items(), key=lambda x: -x[1]) if s > 0][:3]

        if ranked:
            for t in ranked:
                chosen += self._must(t, ["track_overview", "track_requirements", "track_fit"])
            # the leading track also gets daily work, stages and caveats, so a skill-gap or
            # next-step answer is possible without waiting for the user to "select" a track
            chosen += self._must(ranked[0], ["track_daily_work", "track_stages", "track_caveats"])
            chosen += self._fill(order, ranked[:1], chosen, k, kinds=("resource",), limit=2, language=language)
            chosen += self._generic(order if semantic else scores)
            return self._result(chosen, "explore", ranked, scores, True, intent)

        in_scope_by_meaning = False
        if semantic:
            core_best = max((semantic.get(c.chunk_id, 0.0) for c in self.kb.chunks.values()
                             if c.kind in _CORE_KINDS), default=0.0)
            in_scope_by_meaning = core_best >= min_similarity

        # in scope but no clear keywords -> show all tracks. An ongoing career conversation stays in scope.
        if has_career_intent(query) or has_career_intent(history_query) or in_scope_by_meaning:
            for t in TRACKS:
                chosen += self._by_kind(t, "track_overview")
            chosen += [c for c in self.kb.chunks.values() if c.kind == "skill_category"]
            ev = self.kb.chunks.get("EVIDENCE-levels")
            if ev:
                chosen.append(ev)
            return self._result(chosen, "general", [], scores, True, intent)

        return RetrievalResult(chunks=[], mode="none", enough_evidence=False, intent=intent)

    def _fill(self, scores, tracks, already, k, kinds, limit, language="en") -> list[Chunk]:
        have = {c.chunk_id for c in already}
        cand = [c for c in self.kb.chunks.values()
                if c.kind in kinds and c.chunk_id not in have and any(t in c.tracks for t in tracks)]

        def key(c: Chunk):
            bonus = 0.8 if (language == "ar" and c.kind == "resource" and "Language: ar" in c.text) else 0.0
            return (-(scores.get(c.chunk_id, 0) + bonus), c.chunk_id)

        cand.sort(key=key)
        return cand[:limit]

    @staticmethod
    def _result(chunks, mode, tracks, scores, ok, intent: str = "") -> RetrievalResult:
        seen, uniq = set(), []
        for c in chunks:
            if c.chunk_id not in seen:
                seen.add(c.chunk_id)
                uniq.append(c)
        return RetrievalResult(chunks=uniq, mode=mode, candidate_tracks=list(tracks), scores=scores,
                               enough_evidence=ok, intent=intent)