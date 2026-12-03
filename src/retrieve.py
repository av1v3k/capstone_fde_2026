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

from langchain_chroma import Chroma
from langchain_community.retrievers import BM25Retriever
from langchain_core.documents import Document
from langchain_core.embeddings import Embeddings

from src.config import HYBRID_SEARCH, CHROMA_PATH, DOCS_PATH, RETRIEVAL_MIN_SCORE, RETRIEVAL_STRATEGY, RETRIEVAL_TOP_K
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


class MiniLM(Embeddings):
    """LangChain embeddings using the one shared all-MiniLM-L6-v2 model."""

    def embed_documents(self, texts: list[str]) -> list[list[float]]:
        return embed(texts).tolist()

    def embed_query(self, text: str) -> list[float]:
        return embed([text])[0].tolist()


def _words(text: str) -> list[str]:
    return re.findall(r"[a-z0-9]+", text.lower())


class Retriever:
    """Hybrid search (Project Brief figure 4): LangChain Chroma for meaning, LangChain BM25 for exact words.

    Meaning decides what is relevant (cosine score and threshold). Both rankings decide the order, joined with
    reciprocal rank fusion and equal weights. Builds the collection on first use if it is missing.
    """

    def __init__(self, docs_path: str | Path = DOCS_PATH, chroma_path: str | Path = CHROMA_PATH,
                 strategy: str = RETRIEVAL_STRATEGY, min_score: float = RETRIEVAL_MIN_SCORE,
                 top_k: int = RETRIEVAL_TOP_K, hybrid: bool = HYBRID_SEARCH):
        self.min_score, self.top_k, self.strategy, self.hybrid = min_score, top_k, strategy, hybrid
        self.docs = {d["doc_id"]: d for d in load_docs(docs_path)}
        chunks = [c for d in self.docs.values() for c in CHUNKERS[strategy](d)]
        documents = [Document(page_content=c["text"], id=c["chunk_id"], metadata={
            "doc_id": c["doc_id"], "title": c["title"], "section": c["section"], "chunk_id": c["chunk_id"]}) for c in chunks]
        self.store = Chroma(collection_name=f"lc_{strategy}", embedding_function=MiniLM(),
                            persist_directory=str(chroma_path), collection_metadata={"hnsw:space": "cosine"})
        self.size = len(documents)
        if len(self.store.get()["ids"]) != self.size:
            self.store.add_documents(documents, ids=[d.id for d in documents])
        self.keywords = BM25Retriever.from_documents(documents, preprocess_func=_words, k=self.size)

    def search(self, query: str, top_k: int | None = None, min_score: float | None = None) -> list[Passage]:
        """Best passage per document, ranked, with cosine scores. Empty list if nothing is relevant."""
        if not query or not query.strip():
            return []
        top_k = top_k or self.top_k
        min_score = self.min_score if min_score is None else min_score
        best: dict[str, Passage] = {}
        for d, dist in self.store.similarity_search_with_score(query, k=self.size):
            m, score = d.metadata, round(1.0 - float(dist), 4)
            if m["doc_id"] not in best or score > best[m["doc_id"]].score:
                best[m["doc_id"]] = Passage(m["doc_id"], m["chunk_id"], m["title"], m["section"], d.page_content, score)
        ranked = sorted(best.values(), key=lambda p: (-p.score, p.doc_id))
        if self.hybrid:
            meaning = {p.doc_id: i for i, p in enumerate(ranked)}
            exact: dict[str, int] = {}
            for d in self.keywords.invoke(query):
                exact.setdefault(d.metadata["doc_id"], len(exact))
            fused = {k: 1 / (60 + meaning[k]) + 1 / (60 + exact.get(k, len(exact))) for k in meaning}
            ranked.sort(key=lambda p: (-fused[p.doc_id], -p.score, p.doc_id))
        return [p for p in ranked if p.score >= min_score][:top_k]
