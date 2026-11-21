"""Uses YOUR real SemanticRetriever class + YOUR real embeddings.json; only the Gemini embed call is faked."""
import numpy as np
import pytest

from app import config
from app.kb_store import load_kb
from app.hybrid_retriever import HybridRetriever
from app.retriever import SemanticRetriever

KB = load_kb(config.KB_DIR)


@pytest.fixture(scope="module")
def sem():
    s = SemanticRetriever()
    assert len(s.documents) == 102
    return s


def vec_of(sem, chunk_id):
    i = [d["chunk_id"] for d in sem.documents].index(chunk_id)
    return sem.embeddings[i]


def fake_embed(sem, chunk_id):
    sem.embed_query = lambda q: vec_of(sem, chunk_id)      # pretend the query "means" this chunk


def test_semantic_scores_flow_into_selection(sem):
    fake_embed(sem, "R03")
    r = HybridRetriever(KB, sem, 0.55).retrieve("Excel reports every day. I want to become a Data Analyst", None, "en")
    assert r.mode == "selected" and r.candidate_tracks == ["DA"]
    assert "R03" in r.ids                                   # semantic match pulled the best resource in


def test_meaning_alone_makes_unknown_wording_in_scope(sem):
    fake_embed(sem, "DA-overview")
    # no keyword from our dictionaries, but semantically close to a track overview
    r = HybridRetriever(KB, sem, 0.55).retrieve("عايزة اشتغل من البيت في مجال التقنية", None, "ar")
    assert r.enough_evidence and r.mode == "general"


def test_far_query_is_out_of_scope(sem):
    rng = np.random.default_rng(1)
    junk = rng.normal(size=sem.embeddings.shape[1]).astype(np.float32)
    sem.embed_query = lambda q: junk
    r = HybridRetriever(KB, sem, 0.55).retrieve("what is the weather in cairo today", None, "en")
    assert not r.enough_evidence and r.mode == "none"


def test_embedding_failure_falls_back_to_keywords(sem):
    def boom(q): raise RuntimeError("429 quota")
    sem.embed_query = boom
    r = HybridRetriever(KB, sem, 0.55).retrieve("I want to become a Data Analyst, I use Excel", None, "en")
    assert r.enough_evidence and r.candidate_tracks == ["DA"]


def test_keyword_only_mode_without_semantic():
    r = HybridRetriever(KB, None).retrieve("Compare Backend vs Cybersecurity", None, "en")
    assert r.mode == "compare"
