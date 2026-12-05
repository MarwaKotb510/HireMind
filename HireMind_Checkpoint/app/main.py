"""FastAPI app: POST /chat, GET /health, and the static frontend (if the frontend/ folder exists).

Run from the project root:   uvicorn app.main:app --reload
"""
from __future__ import annotations

import logging
import os
from pathlib import Path

from fastapi import FastAPI, HTTPException, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles

from app import config
from app.fallbacks import SERVICE_UNAVAILABLE, lang_key
from app.schemas_rag import ChatRequest, ChatResponse

log = logging.getLogger("main")
app = FastAPI(title=config.APP_NAME, version=config.APP_VERSION)

# Dev default: any origin (so Live Server / file:// pages can call the API). Tighten before real deployment.
origins = [o.strip() for o in os.getenv("CORS_ORIGINS", "*").split(",") if o.strip()]
app.add_middleware(CORSMiddleware, allow_origins=origins, allow_methods=["*"], allow_headers=["*"])

_pipeline = None


def get_pipeline():
    global _pipeline
    if _pipeline is None:
        from app.pipeline_factory import build_pipeline
        _pipeline = build_pipeline()
    return _pipeline


@app.exception_handler(RequestValidationError)
async def validation_handler(request: Request, exc: RequestValidationError):
    # never echo the submitted text back
    return JSONResponse(status_code=422, content={"detail": "Invalid request: check the message field (1-2000 characters)."})


@app.get("/health")
def health():
    return {
        "status": "ok",
        "app": config.APP_NAME,
        "chat_model": os.getenv("GROQ_CHAT_MODEL", "openai/gpt-oss-120b"),
        "embedding_model": config.GEMINI_EMBEDDING_MODEL,
        "groq_key_configured": bool(os.getenv("GROQ_API_KEY", "").strip()),
        "gemini_key_configured": bool(config.GEMINI_API_KEY),
        "embeddings_file_present": (config.VECTOR_STORE_DIR / "embeddings.json").exists(),
    }


@app.post("/chat", response_model=ChatResponse)
def chat(req: ChatRequest) -> ChatResponse:
    try:
        return get_pipeline().handle(req)
    except HTTPException:
        raise
    except Exception as exc:
        status = getattr(exc, "status_code", None)
        log.error("chat failed: %s (status=%s)", type(exc).__name__, status)   # never log keys or full exceptions
        code = 503 if status in (429, 503) or "overload" in str(exc).lower() else 502
        raise HTTPException(status_code=code, detail=SERVICE_UNAVAILABLE[lang_key(req.language)]) from None


_frontend = Path(__file__).resolve().parent.parent / "frontend"
if _frontend.exists():
    app.mount("/", StaticFiles(directory=_frontend, html=True), name="frontend")
