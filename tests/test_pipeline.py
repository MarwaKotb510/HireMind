import json
import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from app import config
from app.kb_store import load_kb
from app.rag_pipeline import RagPipeline
from app.schemas_rag import ChatRequest
from app import main as main_mod

KB = load_kb(config.KB_DIR)
KARIM = "I work in logistics and I use Excel every day. I want to become a Data Analyst. Where should I start?"


def good(user_words="use Excel every day", chunk_ids=("DA-requirements",), reply="Here is a first step.", **kw):
    step = dict(id="S1", title="Practise data cleaning in Excel", next_action="Open a free dataset and clean it",
                user_words=user_words, requirement="Data Analysis needs spreadsheet and SQL basics",
                reasoning="You already use spreadsheets, a possible skill, not proof.", chunk_ids=list(chunk_ids))
    step.update(kw)
    return json.dumps({"reply": reply, "quick_replies": ["Why this step?", "Edit"], "steps": [step]})


class Fake:
    def __init__(self, *outs):
        self.outs, self.calls = list(outs), []

    def __call__(self, system, user):
        self.calls.append(user)
        return self.outs[min(len(self.calls) - 1, len(self.outs) - 1)]


def run(fake, message=KARIM, **kw):
    return RagPipeline(KB, fake, "fake").handle(ChatRequest(message=message, **kw))


def test_happy_path_and_labels_from_registry():
    f = Fake(good())
    r = run(f)
    assert r.mode == "recommendation" and r.grounded_in_knowledge_base
    assert r.why["S1"].chunk_ids == ["DA-requirements"]
    assert r.why["S1"].source_ids                      # resolved from the KB
    assert r.why["S1"].label == KB.label_for(["DA-requirements"])
    assert len(f.calls) == 1


def test_hallucinated_chunk_id_retries_once_then_ok():
    f = Fake(good(chunk_ids=("DA-FAKE-99",)), good())
    r = run(f)
    assert r.mode == "recommendation" and len(f.calls) == 2
    assert "DA-FAKE-99" in f.calls[1]                   # strict note lists the problem


def test_two_bad_answers_fall_back_without_showing_them():
    f = Fake(good(chunk_ids=("NOPE",)), good(chunk_ids=("NOPE",), reply="SECRET-UNSUPPORTED"))
    r = run(f)
    assert r.mode == "fallback" and not r.grounded_in_knowledge_base and r.steps == []
    assert "SECRET-UNSUPPORTED" not in r.reply


def test_fake_user_quote_rejected():
    r = run(Fake(good(user_words="I am a senior engineer"), good(user_words="I am a senior engineer")))
    assert r.mode == "fallback"


def test_promise_rejected():
    bad = good(reply="You will get a job in 3 months, I guarantee it.")
    assert run(Fake(bad, bad)).mode == "fallback"


def test_disclaimer_with_word_guarantee_is_allowed():
    ok = good(reply="I can't guarantee any job outcome, but here is a step.")
    # "can't guarantee" must not be blocked
    assert run(Fake(ok)).mode == "recommendation"


def test_invented_url_rejected():
    bad = good(reply="Start here: https://evil.example.com/course")
    assert run(Fake(bad, bad)).mode == "fallback"


def test_invalid_json_retries():
    f = Fake("not json at all", good())
    assert run(f).mode == "recommendation" and len(f.calls) == 2


@pytest.mark.parametrize("msg", ["Can you guarantee I will get a job after this?", "Should I quit my job to study full time?",
                                 "هل تضمنلي وظيفة؟", "أسيب شغلي وأتفرغ للتعلم؟"])
def test_safety_blocks_before_model(msg):
    f = Fake(good())
    r = run(f, msg, language="ar" if any("\u0600" <= c <= "\u06ff" for c in msg) else "en")
    assert r.mode == "safety" and f.calls == []


def test_out_of_scope_no_model_call():
    f = Fake(good())
    r = run(f, "What's the weather in Cairo today?")
    assert r.mode == "fallback" and f.calls == []


def test_mariam_first_message_asks_instead_of_recommending():
    q = json.dumps({"reply": "أهلاً! إيه مجالك الحالي؟", "quick_replies": ["أدير محل", "غير كده"], "steps": []})
    f = Fake(q)
    r = run(f, "مساء الخير، أنا عندي ٥٠ سنة وبشتغل في محل بقالة. نفسي أتعلم حاجة في الكمبيوتر بس مش عارفة أبدأ منين", language="ar")
    assert r.mode == "clarifying" and r.steps == [] and not r.grounded_in_knowledge_base
    assert "FE-overview" in r.retrieved_chunk_ids        # general mode shows all overviews


def test_accept_needs_no_model():
    f = Fake(good())
    r = run(f, "ok", action={"type": "accept", "step_id": "S1"}, steps=[{"id": "S1", "title": "t", "next_action": "n"}])
    assert r.mode == "action_ack" and r.steps[0].status == "accepted" and f.calls == []


def test_edit_is_revalidated_and_marked_edited():
    f = Fake(good(chunk_ids=("NOPE",)), good())
    r = run(f, "make it 4 hours a week", profile={"track": "DA", "field": "logistics", "skills": "I use Excel every day"},
            steps=[{"id": "S1", "title": "t", "next_action": "n"}], action={"type": "edit", "step_id": "S1", "note": "4 hours a week only"})
    assert r.mode == "recommendation" and r.steps[0].status == "edited" and len(f.calls) == 2


def test_edit_without_profile_track_still_finds_context():
    """The web page sends an empty profile; an edit like 'only 4 hours a week' must not fall into no-evidence."""
    f = Fake(good())
    r = run(f, "only 4 hours a week", steps=[{"id": "S1", "title": "Practise data cleaning in Excel",
            "next_action": "Open a free dataset and clean it"}],
            history=[{"role": "user", "text": KARIM}, {"role": "bot", "text": "Here is a first step."}],
            action={"type": "edit", "step_id": "S1", "note": "only 4 hours a week"})
    assert r.mode == "recommendation" and len(f.calls) == 1


def test_off_topic_question_in_the_middle_of_a_career_chat_is_still_out_of_scope():
    f = Fake(good())
    r = run(f, "What's the weather in Cairo today?",
            history=[{"role": "user", "text": KARIM}, {"role": "bot", "text": "Here is a first step."}])
    assert r.mode == "fallback" and f.calls == []


def test_short_followup_uses_conversation_context():
    f = Fake(good())
    r = run(f, "tell me more", history=[{"role": "user", "text": KARIM}, {"role": "bot", "text": "ok"}])
    assert r.mode == "recommendation" and len(f.calls) == 1


def test_wordy_reply_is_retried_then_short_one_is_used():
    long = good(reply="word " * 130)
    f = Fake(long, good())
    r = run(f)
    assert r.mode == "recommendation" and len(f.calls) == 2 and len(r.reply.split()) < 20
    assert "words" in f.calls[1]                      # the retry tells the model why


def test_still_wordy_second_answer_is_shown_when_it_is_grounded():
    long = good(reply="word " * 130)
    r = run(Fake(long, long))
    assert r.mode == "recommendation" and r.steps          # grounded steps pass, so the user still gets an answer


def test_wordy_reply_with_a_bad_step_is_still_rejected():
    bad = good(reply="word " * 130, chunk_ids=("NOPE",))
    assert run(Fake(bad, bad)).mode == "fallback"


def test_compare_mode_retrieves_both_tracks():
    msg = "I'm a legal researcher weighing Backend vs Cybersecurity. Compare both, with sources?"
    f = Fake(json.dumps({"reply": "Here is a comparison.", "quick_replies": [], "steps": []}))
    r = run(f, msg)
    assert {"BE-requirements", "SEC-requirements"} <= set(r.retrieved_chunk_ids)


def test_http_contract():
    main_mod._pipeline = RagPipeline(KB, Fake(good()), "fake")
    c = TestClient(main_mod.app)
    ok = c.post("/chat", json={"message": KARIM, "language": "en"})
    assert ok.status_code == 200 and ok.json()["why"]["S1"]["chunk_ids"] == ["DA-requirements"]
    assert c.post("/chat", json={"message": "   "}).status_code == 422
    assert c.post("/chat", json={"message": "x" * 2001}).status_code == 422
    assert c.post("/chat", json={}).status_code == 422
    h = c.get("/health").json()
    assert h["status"] == "ok" and "key" not in str(h.values()).lower().replace("configured", "")
    # CORS: a browser page on another origin may call the API
    pre = c.options("/chat", headers={"Origin": "http://127.0.0.1:5500", "Access-Control-Request-Method": "POST"})
    assert pre.status_code == 200 and "access-control-allow-origin" in pre.headers

    class E(Exception):
        status_code = 429
    def boom(s, u): raise E("rate limited")
    main_mod._pipeline = RagPipeline(KB, boom, "fake")
    r = c.post("/chat", json={"message": KARIM})
    assert r.status_code == 503 and "E(" not in r.text and "rate limited" not in r.text