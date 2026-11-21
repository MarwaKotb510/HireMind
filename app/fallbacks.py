"""Safe messages used when the system must not guess."""
from __future__ import annotations

FALLBACK_QR = {
    "ar": ["اقترح لي تراكات", "اعمل لي خطة", "قارن بين تراكين", "شوف المصادر"],
    "en": ["Suggest tracks for me", "Build a roadmap", "Compare two tracks", "View known sources"],
}

NO_EVIDENCE = {
    "ar": "مش لاقي في المصادر اللي معايا حاجة تدعم إجابة موثوقة على ده. ممكن تعيد صياغة سؤالك أو تحكيلي عن مجالك الحالي أو اللي مهتم بيه في الكمبيوتر، وأنا هساعدك من المصادر المعروفة.",
    "en": "I can't find anything in my known sources that supports a reliable answer to that. You can rephrase, or tell me your current field or what interests you in computing, and I'll help using those sources.",
}

VALIDATION_FAILED = {
    "ar": "مقدرش أعرض إجابة مش مدعومة بالمصادر. جرّب تعيد صياغة سؤالك أو اختار من الخيارات تحت.",
    "en": "I can't show an answer that my sources don't support. Please rephrase, or pick one of the options below.",
}

SERVICE_UNAVAILABLE = {
    "ar": "الخدمة مش متاحة دلوقتي. حاول تاني بعد شوية.",
    "en": "The service is unavailable right now. Please try again in a moment.",
}

ACCEPT_ACK = {
    "ar": "تمام، اتسجلت الخطوة {sid} كمقبولة. تحب تعدل خطوة تانية أو تشوف ليه اتقترحت؟",
    "en": "Done, step {sid} is marked as accepted. Want to edit another step or see why it was suggested?",
}
ACCEPT_QR = {
    "ar": ["ليه الخطوة دي؟", "عدّل خطوة تانية", "خلصنا"],
    "en": ["Why this step?", "Edit another step", "I'm done"],
}


def lang_key(language: str) -> str:
    return "en" if language == "en" else "ar"
