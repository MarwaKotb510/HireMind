# HireMind

**HireMind** is a bilingual AI-powered career guidance chatbot that helps users explore suitable career paths and build personalized learning roadmaps based on their background, skills, interests, available study time, and budget.

## Key Features

- **Personalized Career Guidance:** Recommends suitable career paths based on the user's profile.
- **Learning Roadmap:** Suggests practical learning steps to help users progress toward their selected career.
- **Explainability:** Explains why a roadmap step is recommended, connecting the recommendation to the user's profile and career requirements.
- **Bilingual Interaction:** Supports Arabic and English.
- **User Control:** Supports user interaction with roadmap steps through the available controls in the app.

## Technologies and AI Services

- **Backend:** Python and FastAPI.
- **Language Model:** Groq API, using the configured chat model (`openai/gpt-oss-120b` by default).
- **Embeddings:** Google Gemini API, using `gemini-embedding-001` by default for semantic retrieval.
- **Knowledge Retrieval:** A retrieval-augmented generation (RAG) pipeline that uses the project's career knowledge base.

## Installation and Setup

### 1. Clone the repository

```bash
git clone https://github.com/MarwaKotb510/HireMind.git
cd HireMind
```

### 2. Create a virtual environment

```bash
py -m venv .venv
```

Activate it on Windows PowerShell:

```powershell
.\.venv\Scripts\Activate.ps1
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

### 4. Configure API keys

Create a `.env` file in the project root using `.env.example` as a template.

Add the required API keys:

```env
GEMINI_API_KEY=your_gemini_api_key
GROQ_API_KEY=your_groq_api_key
```

The project also supports configuration values such as the Gemini embedding model, Groq chat model, minimum retrieval similarity, and CORS origins. Check `.env.example` for the available settings and defaults.

**Important:** Never commit `.env` or real API keys to GitHub. Each developer should configure their own local `.env` file.

## Running the Application

Start the FastAPI backend from the project root:

```bash
uvicorn app.main:app --reload
```

When the server starts, open:

- **Application:** http://127.0.0.1:8000/
- **API documentation:** http://127.0.0.1:8000/docs

## What HireMind Does Not Do

HireMind does not guarantee employment or replace professional career counseling. Its recommendations are guidance based on the information provided by the user and the project's knowledge base. External references may require independent verification, and users should review recommendations before acting on them.<img width="1366" height="768" alt="Screenshot (111)" src="https://github.com/user-attachments/assets/b247110e-a2fe-4490-9461-147bdcc04146" />
