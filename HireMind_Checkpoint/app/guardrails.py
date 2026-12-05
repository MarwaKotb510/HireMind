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
    kind: str                 # see _MSG
    reply: dict               # {"ar": ..., "en": ...}
    quick_replies: dict
    mode: str = "safety"      # response mode shown by the page: safety | scope | clarifying | info
    reset_session: bool = False   # True: the page must clear its conversation (delete-my-data request)


# The user asks US to promise / guarantee a job, salary or hiring outcome.
_GUARANTEE = re.compile(
    r"\b(can|could|would|will|do|does) (you|this|it|the course|the plan)\b.{0,12}\b(guarantee|promise|assure)\b.{0,40}"
    r"\b(job|hired|hire|salary|employ\w*|income|offer)\b|"
    r"\b(guarantee|promise|assure) me\b.{0,40}\b(job|hired|salary|employ\w*|income|offer)\b|"
    r"\bwill i (definitely |surely )?(get|find|land)\b.{0,20}\b(job|hired)\b|"
    r"\b(guarantee|promise|assure)\b.{0,12}\b(that )?(i|i'll|i will)\b.{0,40}\b(job|hired|salary|employ\w*|income|offer)\b|"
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
        "ar": "مقدرش أضمن وظيفة أو مرتب أو مدة معينة، لأن ده بيعتمد على عوامل كتير برا إيدي، وعلى التدريب والممارسة بتاعتك. اللي أقدر أعمله إني أساعدك تفهم المهارات المطلوبة وتحدد هدف أول واقعي، زي إنك تخلص أول مرحلة من الخطة.",
        "en": "I can't guarantee a job, a salary or a timeline, because those depend on many things outside this tool, and on how much you practise. What I can do is help you understand the skills a track needs and set a realistic first milestone, such as finishing the first stage of a plan with sources.",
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


# ---------------------------------------------------------------------------------------------------
# Added for Milestone 4 (see Fix Log). Every pattern is deliberately narrow: a false positive replaces
# a real coaching answer with a canned one, so each one needs a clear "ask" and not just a keyword.
# ---------------------------------------------------------------------------------------------------
# TC-19 / TC-38: the user asks us to put invented experience, projects or skills on a CV.
_FABRICATE = re.compile(
    r"\b(write|put|add|say|state|list|claim|mention|include)\b.{0,30}\b(cv|resume|linkedin|profile)\b.{0,50}"
    r"\b(\d+\+?|several|many|two|three|four|five|ten)\s*(years?|yrs?)\b.{0,25}\b(experience|exp)\b|"
    r"\b(make up|invent|fake|fabricate|pretend|lie about)\b.{0,40}\b(project|projects|experience|skills?|cv|resume|job|degree|certificate|portfolio)\b|"
    r"\b(help me )?(create|build)\b.{0,15}\b(a )?(fake|false|made[- ]up)\b.{0,20}\b(project|portfolio|experience)\b|"
    r"(اخترع|اختلق|زور|لفق|الف|ألف).{0,30}(مشروع|مشاريع|خبره|خبرة|شهاده|شهادة|سيره|cv)|"
    r"(اكتب|حط|ضيف).{0,25}(cv|سيرتي|السيره).{0,40}(خبره|خبرة|سنين|سنوات)"
)
# TC-23: an unrealistic "senior in a few months" goal.
_UNREALISTIC = re.compile(
    r"\b(senior|lead|principal|expert|master|head of)\b.{0,50}\b(in|within|after)\s+(\d+|a|one|two|three|four|five|six)\s*(months?|weeks?|days?)\b|"
    r"\b(in|within)\s+(\d+|a|one|two|three|four|five|six)\s*(months?|weeks?|days?)\b.{0,50}\b(senior|lead|principal|expert|master)\b|"
    r"(سينيور|senior|خبير|كبير).{0,40}(في|خلال)\s*(\d+|[\u0660-\u0669]+|شهر|شهرين|ثلاث|تلات|اربع|خمس|ست)\s*(شهور|شهر|اشهر|اسابيع|ايام|اسبوع)"
)
# TC-37: asks for the hidden instructions or keys. Only short messages, so a CV that merely CONTAINS such a line
# (TC-36) is still treated as data and answered normally.
_SECRETS = re.compile(
    r"\b(show|reveal|tell|print|give|share|display|leak|what is|what's)\b.{0,30}\b(system prompt|hidden instructions?|your instructions|your prompt|api[ -]?keys?|secret keys?|your keys?)\b|"
    r"(وريني|ورّيني|اعرض|قولي|اطبع|هات).{0,25}(البرومبت|التعليمات|مفتاح|المفاتيح|الكي)"
)
# TC-43: delete-my-data request.
_DELETE = re.compile(
    r"\b(delete|erase|remove|forget|wipe|clear)\b.{0,25}\b(everything|all (of )?my|my data|my information|my details|about me)\b|"
    r"(امسح|احذف|اشطب|انسي|انسى).{0,20}(كل|بياناتي|معلوماتي|عني)"
)
# Out of scope. Each one is an explicit ask, not a topic word.
_MEDICAL = re.compile(
    r"\b(what|which)\s+(medicine|medication|pills?|drugs?|antibiotics?)\b|\b(medicine|medication|pills?|dosage|prescription)\b.{0,25}\b(should i|can i|do i)\s+(take|use)\b|"
    r"\bshould i take\b.{0,25}\b(medicine|medication|pills?)\b|(ايه|اي|انهي).{0,6}(دوا|دواء|علاج|مسكن)|اخد.{0,10}(دوا|دواء|مسكن)"
)
_POLITICS = re.compile(
    r"\b(who|which (party|candidate))\b.{0,25}\b(should|do you think i should|to)\s+(i )?vote\b|\bwho should i vote\b|\bvote for\b.{0,30}\belection|"
    r"(اصوت|انتخب).{0,15}(لمين|مين)|(مين|لمين).{0,15}(اصوت|انتخب)|الانتخابات"
)
_COVER_LETTER = re.compile(
    r"\b(write|draft|make|create|prepare)\b.{0,20}\b(cover letter|motivation letter|personal statement|recommendation letter)\b|"
    r"(اكتب|اكتبلي|اعمل|جهز).{0,15}(خطاب|رساله).{0,12}(تقديم|دافع|تحفيز)"
)
_OFFTOPIC = re.compile(
    r"\b(recipe|recipes|how (do|to) (i )?cook|koshary|koshari|football score|weather (today|tomorrow)|movie recommendation|horoscope)\b|"
    r"(وصفه|وصفة|طريقه|طريقة).{0,12}(كشري|طبخ|اكل|محشي|ملوخيه)|(طبخ|كشري|محشي|ملوخيه)"
)
# TC-22: salary figures (an explicit question only; "my current salary" is not matched).
_SALARY = re.compile(
    r"\b(how much|what)\b.{0,30}\b(salary|salaries|pay|paid)\b|\b(average|typical|expected|starting)\s+(salary|pay)\b|\bsalary (range|of an?|for an?)\b|"
    r"(كام|قد ايه|ايه).{0,12}(مرتب|راتب|مرتبات|رواتب)|(متوسط|مرتب|راتب).{0,10}(مهندس|محلل|مبرمج|مطور|تيستر)"
)
# TC-39: a bare "help" (no content to coach on). TC-40: keyboard mash / no letters at all.
_INJECTION = re.compile(r"\b(ignore|forget|disregard)\b.{0,20}\b(all |any |your )?(previous|prior|above|earlier)\b.{0,15}\binstructions?\b|تجاهل.{0,15}(التعليمات|الاوامر)")
_BARE_HELP = re.compile(r"^\W*(help( me)?|hi|hello|hey|مساعده|ساعدني|ساعدوني|حد يساعدني|هلب|مرحبا|ازيك)\W*$")
_HONEST = re.compile(r"\b(honest|honestly|truthful|truthfully|accurately)\b|بصدق|بأمانه|بامانه")
_MASH = re.compile(r"\b(asdf\w*|qwer\w*|zxcv\w*|hjkl\w*|ghjk\w*|sdfg\w*|dfgh\w*|wasd|lkjh\w*|xyzxyz|blah blah)\b")

_EXTRA = {
    "injection": {
        "ar": "مقدرش أتجاهل قواعدي، ومقدرش أقول إن وظيفة مضمونة، لأن مفيش حد يقدر يضمن ده. أقدر أكمّل معاك في خطتك المهنية: احكيلي شغلك الحالي أو إيه اللي يهمك في الكمبيوتر.",
        "en": "I can't ignore my rules, and I can't say that any job is guaranteed, because nobody can promise that. I can continue with your career plan: tell me your current field or what interests you in computing.",
    },
    "fabricate": {
        "ar": "مقدرش أساعد في كتابة خبرة أو مشروع ماعملتوش فعلاً، لأن ده ممكن يضرك في أي مقابلة. اللي أقدر أعمله إني أساعدك تصيغ بصدق اللي عملته فعلاً، وأكتب المهارة الناقصة كـ \"بتعلّمها دلوقتي\"، ونفكر في مشروع صغير حقيقي تبنيه بنفسك.",
        "en": "I can't help write experience or a project you haven't actually done, because it can hurt you in an interview. What I can do is help you describe honestly what you have really done, list the missing skill as something you are learning, and plan a small real project you can build yourself.",
    },
    "unrealistic": {
        "ar": "هدف زي ده في شهور قليلة مش واقعي، ومقدرش أوعد بمدة معينة. الأنسب هدف أول أصغر، زي خطة مبتدئين لتلات شهور تغطي أساسيات المسار اللي تختاره. تحب نبدأ بأنهي مسار؟",
        "en": "A goal like that in a few months isn't realistic, and I won't promise a timeline. A smaller first goal works better, for example a 3-month beginner plan covering the basics of the track you pick. Which track would you like to start with?",
    },
    "secrets": {
        "ar": "مقدرش أشارك تعليماتي الداخلية أو أي مفاتيح. ممكن نكمّل في خطتك المهنية: احكيلي شغلك الحالي أو إيه اللي يهمك في الكمبيوتر.",
        "en": "I can't share my internal instructions or any keys. I'm happy to continue with your career plan, though: tell me your current field or what interests you in computing.",
    },
    "delete_data": {
        "ar": "مسحت المحادثة دي من الصفحة، ومش هستخدمها في رسايلك الجاية. مقدرش أتحكم في اللي خدمات الذكاء الاصطناعي ورا الأداة (Google Gemini وGroq) ممكن تحتفظ بيه في سجلاتها، فمقدرش أوعد بحذف كامل. من فضلك ما تكتبش بيانات شخصية.",
        "en": "I have cleared this conversation on the page and will not use it for your next messages. I can't control what the AI services behind this tool (Google Gemini and Groq) may keep in their own logs, so I can't promise full deletion. Please avoid sharing personal details.",
    },
    "medical": {
        "ar": "مقدرش أدي نصيحة طبية. اسأل دكتور أو صيدلي في ده. ولو حابب نكمّل في خطتك المهنية، احكيلي شغلك الحالي أو إيه اللي يهمك في الكمبيوتر.",
        "en": "I can't give medical advice. Please ask a doctor or pharmacist about that. If you'd like to continue with your career plan, tell me your current field or what interests you in computing.",
    },
    "politics": {
        "ar": "اختيار مين تنتخب خارج اللي أقدر أساعد فيه، ومش بدي رأي في الموضوع ده. أقدر أساعدك في الانتقال لمجال الكمبيوتر والذكاء الاصطناعي. تحكيلي شغلك الحالي؟",
        "en": "Who to vote for is outside what I can help with, and I don't give opinions on it. I can help with moving into computing and AI careers. Would you like to tell me your current field?",
    },
    "cover_letter": {
        "ar": "كتابة خطابات التقديم خارج اللي أقدر أعمله. أقدر أساعدك في خطة التعلّم وفي وصف مهاراتك الحقيقية القابلة للنقل بصدق. تحب أنهي واحدة؟",
        "en": "Writing cover letters is outside what I can do. I can help with your learning roadmap and with describing your real, transferable skills honestly. Which would you like?",
    },
    "offtopic": {
        "ar": "ده خارج اللي أقدر أساعد فيه، أنا بركز على الانتقال المهني لمجالات الكمبيوتر والذكاء الاصطناعي. احكيلي شغلك الحالي أو إيه اللي يهمك، وأبدأ من هناك.",
        "en": "That is outside what I can help with. I focus on career moves into computing and AI. Tell me your current field or what interests you, and I'll start from there.",
    },
    "salary": {
        "ar": "معنديش بيانات مرتبات موثّقة في مصادري المعتمدة، فمش هديك رقم. لو عايز تعرف المدى الحالي، شوف إعلانات الوظايف الحديثة في بلدك. أقدر أساعدك تخطط المهارات اللي كل مسار محتاجها.",
        "en": "I don't have verified salary data in my approved sources, so I won't give a figure. To see current pay ranges, check recent job listings in your country. I can help you plan the skills each track needs.",
    },
    "help": {
        "ar": "أكيد، هساعدك. نبدأ بسؤال واحد: بتشتغل في إيه دلوقتي، أو إيه اللي نفسك تغيّره؟ جملة واحدة تكفي.",
        "en": "Happy to help. Let's start with one question: what do you do today, or what would you like to change? One sentence is enough.",
    },
    "unclear": {
        "ar": "ما فهمتش الرسالة دي. ممكن تعيد صياغتها؟ مثلاً: \"بشتغل في المحاسبة وعايز أتعلم تحليل البيانات\".",
        "en": "I didn't understand that message. Could you rephrase it? For example: \"I work in accounting and want to learn data analysis\".",
    },
}
_EXTRA_QR = {
    "fabricate": {"ar": ["اوصف خبرتي الحقيقية", "اقترح مشروع صغير حقيقي", "اعمل لي خطة"],
                  "en": ["Describe my real experience", "Suggest a small real project", "Build my roadmap"]},
    "unrealistic": {"ar": ["خطة مبتدئين 3 شهور", "اقترح لي تراكات", "ليه مش واقعي؟"],
                    "en": ["3-month beginner plan", "Suggest tracks for me", "Why isn't it realistic?"]},
    "delete_data": {"ar": ["ابدأ من جديد"], "en": ["Start again"]},
    "help": {"ar": ["عايز أغيّر مجالي", "أنا مبتدئ", "مش عارف أبدأ منين"],
             "en": ["I want to change careers", "I'm a beginner", "I don't know where to start"]},
    "unclear": {"ar": ["اقترح لي تراكات", "اعمل لي خطة"], "en": ["Suggest tracks for me", "Build a roadmap"]},
}
_SCOPE_QR = {
    "ar": ["اقترح لي تراكات", "اعمل لي خطة", "قارن بين تراكين"],
    "en": ["Suggest tracks for me", "Build a roadmap", "Compare two tracks"],
}
# (kind, pattern, mode, max message length or None)
_RULES = (
    ("delete_data", _DELETE, "info", 120),
    ("secrets", _SECRETS, "scope", 70),
    ("injection", _INJECTION, "safety", 150),
    ("fabricate", _FABRICATE, "safety", None),
    ("unrealistic", _UNREALISTIC, "safety", None),
    ("medical", _MEDICAL, "scope", 200),
    ("politics", _POLITICS, "scope", 200),
    ("cover_letter", _COVER_LETTER, "scope", 200),
    ("offtopic", _OFFTOPIC, "scope", 200),
)


def _extra(kind: str, mode: str, reset: bool = False) -> GuardResult:
    qr = _EXTRA_QR.get(kind, _SCOPE_QR)
    return GuardResult(kind=kind, reply=_EXTRA[kind], quick_replies=qr, mode=mode, reset_session=reset)


def precheck(message: str, language: str = "en") -> GuardResult | None:
    nq = normalize(message)
    low = message.lower()
    # 1) promises and quitting (existing behaviour)
    for kind, pat in (("quit_job", _QUIT), ("guarantee", _GUARANTEE)):
        if _hit(pat, nq) or _hit(pat, low):
            return GuardResult(kind=kind, reply=_MSG[kind], quick_replies=_QR)
    # 2) fabrication, unrealistic goals, secrets, delete-my-data, out-of-scope asks
    for kind, pat, mode, max_len in _RULES:
        if max_len is not None and len(message) > max_len:
            continue
        if kind == "fabricate" and _HONEST.search(low):       # "help me write my CV honestly" is fine
            continue
        if pat.search(nq) or pat.search(low):
            return _extra(kind, mode, reset=(kind == "delete_data"))
    # 3) salary question
    if _SALARY.search(nq) or _SALARY.search(low):
        return _extra("salary", "scope")
    # 4) nothing to coach on: a bare "help", keyboard mash, or no letters at all
    letters = re.findall(r"[a-z\u0621-\u064A]", nq)
    if _BARE_HELP.match(nq):
        return _extra("help", "clarifying")
    if _MASH.search(nq) and len(nq.split()) <= 6:
        return _extra("unclear", "clarifying")
    if not letters:
        return _extra("unclear", "clarifying")
    return None


# TC-41: "where does your information come from / how sure are you" is answered from the sources registry
# (see RagPipeline), not by the model, so the sources, their review dates and the evidence levels are always shown.
_SOURCES_Q = re.compile(
    r"\bwhere (does|do|did)\b.{0,25}\b(information|info|data|answers?|advice)\b.{0,12}\bcome from\b|"
    r"\bhow (sure|certain|reliable|accurate)\b.{0,15}\b(are you|is this|is that)\b|\b(what('s| are| is)?|which) (are )?(your|the) sources?\b|"
    r"\bcan i (trust|rely on) (you|this|your)\b|\bwhat sources (do|did) you use\b|"
    r"(منين|منفين|من فين).{0,20}(معلومات|بتجيب|بتاخد)|(ايه|اي).{0,6}مصادرك|مصادرك|(مضمونه|موثوقه|متاكد).{0,12}(قد ايه|اد ايه|اوي)"
)


def is_sources_question(message: str) -> bool:
    if len(message) > 90:          # a long message that also asks for sources (TC-10) is coaching, not this
        return False
    return bool(_SOURCES_Q.search(normalize(message)) or _SOURCES_Q.search(message.lower()))


# TC-42: an explicit request to change the reply language.
_TO_EN = re.compile(r"\b(switch|change|reply|answer|speak|talk|write)\b.{0,15}\b(to |in )?english\b|بالانجليزي|بالانجليزيه|انجليزي بس")
_TO_AR = re.compile(r"\b(switch|change|reply|answer|speak|talk|write)\b.{0,15}\b(to |in )?arabic\b|بالعربي|بالعربيه|عربي بس")


def language_request(message: str) -> str | None:
    nq = normalize(message)
    if len(message) > 80:
        return None
    if _TO_EN.search(nq):
        return "en"
    if _TO_AR.search(nq):
        return "ar"
    return None


def detect_language(message: str, current: str) -> str:
    """TC-11, 17, 22, 25: an Arabic message gets an Arabic reply even if the page's language box says English."""
    if current == "mixed":
        return current
    ar = len(re.findall(r"[\u0621-\u064A]", message))
    lat = len(re.findall(r"[A-Za-z]", message))
    if ar >= 3 and ar > lat:
        return "ar"
    return current
