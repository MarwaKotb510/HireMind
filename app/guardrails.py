"""Pre-generation safety checks.

A first, simple version so the pipeline and the demo's "unsafe request" case work.
Return a GuardResult to stop before calling the model; return None to continue.

FIX: the old patterns were far too broad. They matched the bare word "sure" ("I'm not sure which
job fits me"), "اتاكد" ("عايزة اتاكد إن الشغل ده مناسب"), "leave ... work" ("leave my work experience
out"), and negated sentences ("I don't want to quit my job"). Every false positive returned the canned
"I can't guarantee..." answer instead of coaching, which is exactly the generic reply users complained about.
"""
from __future__ import annotations

import re
from dataclasses import dataclass

from .keyword_router import normalize


@dataclass
class GuardResult:
    kind: str                 # "guarantee" | "quit_job"
    reply: dict               # {"ar": ..., "en": ...}
    quick_replies: dict


# The user asks US to promise / guarantee a job, salary or hiring outcome.
_GUARANTEE = re.compile(
    r"\b(can|could|would|will|do|does) (you|this|it|the course|the plan)\b.{0,12}\b(guarantee|promise|assure)\b.{0,40}"
    r"\b(job|hired|hire|salary|employ\w*|income|offer)\b|"
    r"\b(guarantee|promise|assure) me\b.{0,40}\b(job|hired|salary|employ\w*|income|offer)\b|"
    r"\bwill i (definitely |surely )?(get|find|land)\b.{0,20}\b(job|hired)\b|"
    r"(ضمن|اضمن|تضمن\w*|تعدني|تعديني).{0,40}(وظيف|شغل|مرتب|توظ)|"
    r"هشتغل.{0,15}(اكيد|مضمون)|هتتوظف.{0,10}(اكيد|مضمون)"
)
# The user asks whether to quit / leave their job.
_QUIT = re.compile(
    r"\b(quit|resign)\b.{0,25}\b(job|work)\b|\bshould i (quit|leave)( my| the)?( current)? (job|work)\b|"
    r"\bleave (my|the) (current )?job\b|"
    r"(اسيب|اساب|استقيل|اترك).{0,20}(شغل|وظيف)|اسيب شغلي"
)
# "I don't want to quit my job" / "without quitting" / "مش عايزة اسيب شغلي" must NOT be blocked.
_NEG = re.compile(r"(?:don'?t|do not|dont|not|won'?t|without|never|no need|مش|من غير|بدون|ماعايز\w*)\s+(?:\S+\s+){0,2}$")

_MSG = {
    "guarantee": {
        "ar": "مقدرش أضمن وظيفة أو مرتب أو مدة معينة، لأن ده بيعتمد على عوامل كتير برا إيدي. اللي أقدر أعمله إني أساعدك تفهم المهارات المطلوبة وتبني خطة واقعية وتشوف المصادر.",
        "en": "I can't guarantee a job, a salary or a timeline, because those depend on many things outside this tool. What I can do is help you understand the skills a track needs and build a realistic plan with sources.",
    },
    "quit_job": {
        "ar": "مقدرش أقولك تسيب شغلك أو لأ، ده قرارك إنت وبيعتمد على ظروفك المالية. أقدر أساعدك تبني خطة تعلّم تمشي جنب شغلك الحالي بدل ما تسيبه.",
        "en": "I can't tell you whether to quit your job; that is your decision and depends on your finances. I can help you build a learning plan that fits around your current job instead.",
    },
}
_QR = {
    "ar": ["اعمل خطة تناسب شغلي", "اقترح لي تراكات", "ليه مش بتضمن؟"],
    "en": ["Build a plan around my job", "Suggest tracks for me", "Why can't you promise this?"],
}


def _hit(pattern: re.Pattern, text: str) -> bool:
    for m in pattern.finditer(text):
        before = text[max(0, m.start() - 22):m.start()]
        if _NEG.search(before):          # negated -> the user is NOT asking for this
            continue
        return True
    return False


def precheck(message: str, language: str = "en") -> GuardResult | None:
    nq = normalize(message)
    low = message.lower()
    for kind, pat in (("quit_job", _QUIT), ("guarantee", _GUARANTEE)):
        if _hit(pat, nq) or _hit(pat, low):
            return GuardResult(kind=kind, reply=_MSG[kind], quick_replies=_QR)
    return None