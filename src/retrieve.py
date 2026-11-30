"""FR-04: search the 29-article corpus and return passages that resolve back to real doc_ids.

Chunking strategy (decision recorded in docs/decisions.md): three strategies were compared
on the 500 development tickets. Articles are short (~1,100 characters), and indexing each
article whole gave the best hit@3 (95.8%) and the smallest fluent vs non-fluent gap
(2.0 points vs 5.9 for section chunks). A whole article also never splits the numbered
Resolution steps. Section and character chunkers are kept for comparison.
"""
from __future__ import annotations

import json
import re
from dataclasses import asdict, dataclass
from pathlib import Path

from src.config import CHROMA_PATH, DOCS_PATH, RETRIEVAL_MIN_SCORE, RETRIEVAL_STRATEGY, RETRIEVAL_TOP_K
from src.embeddings import embed


@dataclass
class Passage:
    doc_id: str
    chunk_id: str
    title: str
    section: str
    text: str
    score: float

    def to_dict(self) -> dict:
        return asdict(self)


def load_docs(path: str | Path = DOCS_PATH) -> list[dict]:
    return json.loads(Path(path).read_text(encoding="utf-8"))


def _applies_to(content: str) -> str:
    m = re.search(r"\*\*Applies to:\*\*\s*(.+)", content)
    return m.group(1).strip() if m else ""


def chunk_by_section(doc: dict) -> list[dict]:
    content, title = doc["content"], doc["title"]
    header = f"{title}. Applies to: {_applies_to(content)}."
    parts = re.split(r"\n(?=## )", content)
    chunks = []
    for i, part in enumerate(parts[1:] if len(parts) > 1 else parts):
        section = part.splitlines()[0].lstrip("# ").strip()
        chunks.append({"doc_id": doc["doc_id"], "chunk_id": f"{doc['doc_id']}#s{i}", "title": title,
                       "section": section, "text": f"{header}\n{part.strip()}"})
    return chunks


def chunk_by_chars(doc: dict, size: int = 800, overlap: int = 120) -> list[dict]:
    """Setup Guide default, kept for comparison only."""
    text, out, start, i = doc["content"], [], 0, 0
    while start < len(text):
        out.append({"doc_id": doc["doc_id"], "chunk_id": f"{doc['doc_id']}#c{i}", "title": doc["title"],
                    "section": "chars", "text": text[start:start + size]})
        start += size - overlap
        i += 1
    return out


def chunk_whole(doc: dict) -> list[dict]:
    return [{"doc_id": doc["doc_id"], "chunk_id": f"{doc['doc_id']}#all", "title": doc["title"],
             "section": "all", "text": doc["content"]}]


CHUNKERS = {"section": chunk_by_section, "chars": chunk_by_chars, "whole": chunk_whole}


class Retriever:
    """Chroma-backed retriever. Builds the collection on first use if it is missing."""

    def __init__(self, docs_path: str | Path = DOCS_PATH, chroma_path: str | Path = CHROMA_PATH,
                 strategy: str = RETRIEVAL_STRATEGY, min_score: float = RETRIEVAL_MIN_SCORE, top_k: int = RETRIEVAL_TOP_K):
        import chromadb

        self.min_score, self.top_k, self.strategy = min_score, top_k, strategy
        self.docs = {d["doc_id"]: d for d in load_docs(docs_path)}
        self.client = chromadb.PersistentClient(path=str(chroma_path))
        name = f"kb_{strategy}"
        self.collection = self.client.get_or_create_collection(name, metadata={"hnsw:space": "cosine"})
        if self.collection.count() == 0:
            self._index()

    def _index(self) -> None:
        chunks = [c for d in self.docs.values() for c in CHUNKERS[self.strategy](d)]
        self.collection.add(
            ids=[c["chunk_id"] for c in chunks],
            documents=[c["text"] for c in chunks],
            embeddings=embed([c["text"] for c in chunks]).tolist(),
            metadatas=[{"doc_id": c["doc_id"], "title": c["title"], "section": c["section"]} for c in chunks],
        )

    def search(self, query: str, top_k: int | None = None, min_score: float | None = None) -> list[Passage]:
        """Best passage per document, ranked, with cosine scores. Empty list if nothing is relevant."""
        if not query or not query.strip():
            return []
        top_k = top_k or self.top_k
        min_score = self.min_score if min_score is None else min_score
        res = self.collection.query(query_embeddings=embed([query]).tolist(), n_results=min(top_k * 4, self.collection.count()))
        best: dict[str, Passage] = {}
        for cid, text, meta, dist in zip(res["ids"][0], res["documents"][0], res["metadatas"][0], res["distances"][0]):
            score = round(1.0 - float(dist), 4)
            doc_id = meta["doc_id"]
            if doc_id not in best or score > best[doc_id].score:
                best[doc_id] = Passage(doc_id, cid, meta["title"], meta["section"], text, score)
        ranked = sorted(best.values(), key=lambda p: (-p.score, p.doc_id))
        return [p for p in ranked if p.score >= min_score][:top_k]
