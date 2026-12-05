"""Hybrid retriever = YOUR SemanticRetriever (Gemini embeddings) + the keyword/track router.

* ONE embedding call per user message (cosine against vector_store/embeddings.json).
* If the embedding API fails (quota / network), it silently falls back to keyword-only retrieval,
  so the chatbot keeps answering.
"""
from __future__ import annotations

import logging
import os

from .keyword_router import RetrievalResult, Retriever
from .kb_store import KnowledgeBase

log = logging.getLogger("hybrid_retriever")

# Cosine score above which a message counts as "about our content" even without known keywords.
# CALIBRATE with calibrate_similarity.py using real queries (see README).
DEFAULT_MIN_SIMILARITY = float(os.getenv("MIN_SIMILARITY", "0.55"))


class HybridRetriever:
    def __init__(self, kb: KnowledgeBase, semantic, min_similarity: float = DEFAULT_MIN_SIMILARITY):
        self.kw = Retriever(kb)
        self.semantic = semantic                # an app.retriever.SemanticRetriever (or compatible)
        self.min_similarity = min_similarity
        self._ids = [d["chunk_id"] for d in semantic.documents] if semantic is not None else []

    def retrieve(self, query: str, selected_tracks=None, language: str = "en", history_query: str = "",
                 intent: str | None = None, hint_tracks=None) -> RetrievalResult:
        sem_map = None
        if self.semantic is not None:
            try:
                # a short follow-up ("2 hours a day") means little alone: embed it together with the user's last turns
                embed_text = f"{query}\n{history_query[-400:]}".strip() if history_query else query
                qvec = self.semantic.embed_query(embed_text)
                sims = self.semantic.cosine_similarity(qvec)
                sem_map = {cid: float(s) for cid, s in zip(self._ids, sims)}
            except Exception as exc:            # keep working without embeddings
                log.warning("semantic retrieval unavailable, using keyword-only: %s", type(exc).__name__)
        return self.kw.retrieve(query, selected_tracks, language, semantic=sem_map,
                                min_similarity=self.min_similarity, history_query=history_query,
                                intent=intent, hint_tracks=hint_tracks)