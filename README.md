# HireMind - Career Shift Coach (backend)

Bilingual (Arabic/English) career-transition chatbot. Every recommendation is grounded in the team knowledge base (102 chunks) and carries the user's own words, a track requirement, chunk IDs and sources ("Why this step?").

## How a message is handled
1. `guardrails` - refuses job/salary guarantees and "should I quit my job" before any model call.
2. `hybrid_retriever` - Gemini embeddings (`gemini-embedding-001`, cosine over `vector_store/embeddings.json`) + keyword/track router. If the embedding API fails, it falls back to keyword-only.
3. `prompt_builder` - strict rules + only the retrieved chunks as context.
4. Groq chat model (`openai/gpt-oss-120b`) returns JSON.
5. `validator` - chunk IDs must be among the retrieved ones, `user_words` must be an exact quote of the user, no promises, no invented links. One retry, then a safe fallback.
6. `kb_store` - source IDs and the verified/unverified label come from `kb/sources_registry.csv`, not from the model.

## Run
```
python -m venv venv
venv\Scripts\activate            (Windows)
pip install -r requirements.txt
copy .env.example .env           (then fill GEMINI_API_KEY and GROQ_API_KEY)
uvicorn app.main:app --reload
```
Open http://127.0.0.1:8000/docs . Put the web page in `frontend/` (served at `/`).

`vector_store/embeddings.json` is committed. To rebuild it: `python -m app.embedding`.

## Tests
`pytest tests -q` runs offline (the models are faked). `python calibrate_similarity.py` needs real keys.

## Data and privacy
Only fictional personas and fictional job descriptions are used. The user's message is sent to Gemini (embedding) and Groq (answer). Never type real personal data. No API key is stored in this repository.
