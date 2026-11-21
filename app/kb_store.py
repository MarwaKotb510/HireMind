"""Loads the HireMind knowledge base (chunks + sources registry + resources).

Responsibilities (Role A):
  * read chunks.jsonl, sources_registry.csv, resources.csv
  * keep chunk_id / source_ids exactly as written by the team
  * decide the verified / unverified label from the registry (never from the model)
"""
from __future__ import annotations

import csv
import json
import os
from dataclasses import dataclass, field
from pathlib import Path

DEFAULT_KB_DIR = Path(__file__).parent / "kb"


@dataclass(frozen=True)
class Chunk:
    chunk_id: str
    kind: str
    track: str | None          # e.g. "DA", "DA|DS", or None for generic chunks
    text: str
    source_ids: tuple[str, ...]

    @property
    def tracks(self) -> list[str]:
        return self.track.split("|") if self.track else []


@dataclass(frozen=True)
class Source:
    source_id: str
    title: str
    url: str
    internal: bool
    reviewed_by_team: bool
    last_reviewed: str          # "" when the team has not filled it yet
    publisher: str = ""
    access_cost: str = ""
    verified_on: str = ""
    verification_basis: str = ""


@dataclass
class KnowledgeBase:
    chunks: dict[str, Chunk] = field(default_factory=dict)
    sources: dict[str, Source] = field(default_factory=dict)
    resource_evidence: dict[str, str] = field(default_factory=dict)  # R01 -> evidence_level

    # ---- label logic -------------------------------------------------
    def source_is_verified(self, source_id: str) -> bool:
        """Internal (team-written) sources count as verified.
        External sources are verified only when the team reviewed the content
        AND filled last_reviewed (README step 1 + 3)."""
        s = self.sources.get(source_id)
        if s is None:
            return False
        if s.internal:
            return True
        return s.reviewed_by_team and bool(s.last_reviewed.strip())

    def chunk_label(self, chunk_id: str) -> str:
        c = self.chunks.get(chunk_id)
        if c is None:
            return "unverified"
        # Resources we only saw as a listing page are never "verified"
        if self.resource_evidence.get(chunk_id) == "listing_page_only":
            return "unverified"
        if not c.source_ids:
            return "unverified"
        return "verified" if all(self.source_is_verified(s) for s in c.source_ids) else "unverified"

    def label_for(self, chunk_ids: list[str]) -> str:
        """Worst case wins: one unverified chunk makes the whole step unverified."""
        if not chunk_ids:
            return "unverified"
        return "verified" if all(self.chunk_label(c) == "verified" for c in chunk_ids) else "unverified"

    def source_info(self, source_ids: list[str]) -> list[dict]:
        out = []
        for sid in source_ids:
            s = self.sources.get(sid)
            if not s:
                continue
            out.append({
                "source_id": s.source_id,
                "title": s.title,
                "url": None if s.internal else s.url,
                "last_reviewed": s.last_reviewed or None,
                "verified": self.source_is_verified(sid),
                "publisher": s.publisher or None,
                "access_cost": s.access_cost or None,
            })
        return out


def load_kb(kb_dir: str | Path | None = None) -> KnowledgeBase:
    kb_dir = Path(kb_dir or os.getenv("KB_DIR") or DEFAULT_KB_DIR)
    kb = KnowledgeBase()

    with open(kb_dir / "chunks.jsonl", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            r = json.loads(line)
            kb.chunks[r["chunk_id"]] = Chunk(
                chunk_id=r["chunk_id"],
                kind=r["kind"],
                track=r.get("track"),
                text=r["text"],
                source_ids=tuple(r.get("source_ids") or ()),
            )

    with open(kb_dir / "sources_registry.csv", encoding="utf-8-sig", newline="") as f:
        for row in csv.DictReader(f):
            kb.sources[row["source_id"]] = Source(
                source_id=row["source_id"],
                title=row["title"],
                url=row["url"],
                internal=(row.get("reuse_decision", "").strip() == "internal" or row["url"].strip() == "internal"),
                reviewed_by_team=row.get("content_reviewed_by_team", "").strip().upper() == "YES",
                last_reviewed=(row.get("last_reviewed") or "").strip(),
                publisher=(row.get("publisher") or "").strip(),
                access_cost=(row.get("access_cost") or "").strip(),
                verified_on=(row.get("verified_on") or "").strip(),
                verification_basis=(row.get("verification_basis") or "").strip(),
            )

    res_path = kb_dir / "resources.csv"
    if res_path.exists():
        with open(res_path, encoding="utf-8-sig", newline="") as f:
            for row in csv.DictReader(f):
                kb.resource_evidence[row["resource_id"]] = (row.get("evidence_level") or "").strip()

    # sanity: every source id used by a chunk must exist in the registry
    missing = {s for c in kb.chunks.values() for s in c.source_ids if s not in kb.sources}
    if missing:
        raise ValueError(f"Chunks reference unknown source ids: {sorted(missing)}")
    return kb