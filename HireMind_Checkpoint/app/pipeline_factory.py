"""Builds the full pipeline from your existing pieces (Gemini embeddings + Groq chat model)."""
from __future__ import annotations

import logging

from app import config
from app.hybrid_retriever import HybridRetriever
from app.kb_store import load_kb
from app.llm_groq import make_groq_generate
from app.rag_pipeline import RagPipeline

log = logging.getLogger("pipeline_factory")


def build_pipeline() -> RagPipeline:
    kb = load_kb(config.KB_DIR)
    try:
        from app.retriever import SemanticRetriever     # your class (needs GEMINI_API_KEY + embeddings.json)
        semantic = SemanticRetriever()
    except Exception as exc:
        log.warning("Semantic retriever not available (%s). Running keyword-only.", type(exc).__name__)
        semantic = None
    generate = make_groq_generate()
    return RagPipeline(kb, generate, model_name=generate.model_name,
                       retriever=HybridRetriever(kb, semantic))
