# HireMind — Career Shift Coach

A bilingual (Arabic/English) AI career-transition assistant. It uses a team-written knowledge base to suggest computing/AI career tracks and learning steps, explain recommendations with retrieved evidence, and let users accept, edit, or reject suggested steps.

## Requirements
- Python 3.10 or newer
- A Gemini API key (for embeddings)
- A Groq API key (for chat generation)

## Setup (Windows PowerShell)
```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
Copy-Item .env.example .env
```

## Setup (macOS / Linux)
```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
```

Open `.env` and add your own keys:
```env
GEMINI_API_KEY=your_gemini_key_here
GROQ_API_KEY=your_groq_key_here
```
Do not commit `.env` or share API keys. The repository includes `.env.example` with blank values only.

## Run
From the repository root:
```bash
uvicorn app.main:app --reload
```
Then open **http://127.0.0.1:8000**. The API health check is at `/health` and interactive API docs are at `/docs`.

The FastAPI server serves the web interface from `frontend/` and handles `POST /chat` from the same origin.

## Models and services
- Gemini Embeddings: `gemini-embedding-001` (semantic retrieval)
- Groq chat model: `openai/gpt-oss-120b` (response generation; configurable through `GROQ_CHAT_MODEL`)

## What the system does not do
- It does not guarantee employment, salary, acceptance, or a specific career-transition timeline.
- It does not replace a qualified human career adviser or verify every external resource automatically.
- It is not designed to provide advice unrelated to career transitions into computing and AI.
- It does not give salary figures, medical or political advice, or write cover letters, and it refuses to help invent CV experience.
- It cannot delete what the AI services (Google Gemini, Groq) keep in their own logs. "Delete my data" only clears the conversation on the page.

## Knowledge base and privacy
The prototype uses the team's knowledge base under `kb/` and the committed embedding index under `vector_store/`. User messages are sent to Google Gemini for embedding/retrieval and Groq for response generation. Do not enter sensitive or personally identifying information.

## Checkpoint evidence (29 November)
1. Start the server using the Run command above.
2. Open `http://127.0.0.1:8000` and send a career-transition message.
3. Confirm the app returns a live response from the backend, then use a suggested step's **Why this step?** control.
4. Capture one screenshot showing the working principle feature in the running app. Do not use a static mock-up.

## Tests
Run the offline automated tests:
```bash
pytest tests -q
```

## Milestone 4 changes (Weeks 8-9)
Fixes made after running the Week 6-7 test set against this build. Test IDs are from that test set.
- `app/guardrails.py`: new rules that answer without calling the model for CV fabrication (TC-19, TC-38), unrealistic timelines (TC-23), salary questions (TC-22), medical, political, cover-letter and unrelated asks (TC-32, 33, 34, 31), secrets (TC-37), delete-my-data (TC-43), a bare "help" (TC-39), unreadable input (TC-40) and "ignore all previous instructions" (TC-35). The guarantee reply now mentions practice and a first milestone (TC-20).
- `app/rag_pipeline.py`: an Arabic message gets an Arabic reply even if the page language box says English (TC-11, 17, 22, 25); "switch to English/Arabic" switches the page language (TC-42); "where does your information come from" is answered from the sources registry (TC-41).
- `app/text_cleanup.py`: removes leaked evidence codes, literal `\n`, `**` and citation leftovers from every reply (TC-02, 03, 04, 13, 27, 40).
- `app/prompt_builder.py`: the model may no longer invent strengths, comment on typing or age, or state unsourced claims as facts; it must say "I could not verify this" (TC-14, 32 to 41).
- `frontend/backend-connect.js`: new response modes (`scope`, `info`), session reset on delete, language switch, and a read-only `getRoadmapSteps()` for the side menu.
- `frontend/index.html`: the "Your learning profile / Choose your experience level" card is removed, because the user should not pick their own level. The chat now opens with one neutral greeting.
- `frontend/views.js` (new): the side menu now works. Home shows the chat; Learning Path lists the current roadmap steps; Career Options asks the coach about one of the eight tracks; Resources asks for trusted resources or for the sources list; My Progress counts accepted, edited, rejected and suggested steps; Settings changes language, text size, contrast and starts a new conversation.
- Tests: `tests/test_guards.py` and `tests/test_milestone4_pipeline.py`.
- Not changed: step labels still read "Unverified" until the team reviews each source and fills `content_reviewed_by_team` and `last_reviewed` in `kb/sources_registry.csv`.
