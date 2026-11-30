"""Compare chunking strategies on the development set and suggest a relevance threshold.

Usage: python -m scripts.compare_chunking --tickets <development_tickets.json> --docs <documentation.json>
"""
from __future__ import annotations

import argparse
import json
import statistics
import tempfile

from src.ingest import load_tickets
from src.retrieve import Retriever


def evaluate(strategy: str, tickets, docs_path: str) -> dict:
    r = Retriever(docs_path=docs_path, chroma_path=tempfile.mkdtemp(), strategy=strategy, min_score=0.0)
    hit1 = hit3 = n_ans = 0
    ans_scores, unans_scores = [], []
    by_fluency: dict[str, list[int]] = {}
    for t in tickets:
        res = r.search(t.text, top_k=5, min_score=0.0)
        top = res[0].score if res else 0.0
        expected = set(t.labels.get("expected_doc_ids") or [])
        if t.labels.get("answerable_from_docs") and expected:
            n_ans += 1
            ids = [p.doc_id for p in res]
            h1, h3 = int(ids[:1] and ids[0] in expected), int(bool(expected & set(ids[:3])))
            hit1 += h1
            hit3 += h3
            by_fluency.setdefault(t.language_fluency, []).append(h3)
            ans_scores.append(top)
        else:
            unans_scores.append(top)
    q = lambda xs, p: sorted(xs)[int(p * (len(xs) - 1))]
    return {
        "strategy": strategy,
        "chunks": r.collection.count(),
        "answerable_tickets": n_ans,
        "hit@1": round(hit1 / n_ans, 3),
        "hit@3": round(hit3 / n_ans, 3),
        "hit@3_by_fluency": {k: round(sum(v) / len(v), 3) for k, v in by_fluency.items()},
        "top_score_answerable_p10": round(q(ans_scores, 0.10), 3),
        "top_score_answerable_median": round(statistics.median(ans_scores), 3),
        "top_score_unanswerable_median": round(statistics.median(unans_scores), 3),
        "top_score_unanswerable_p90": round(q(unans_scores, 0.90), 3),
    }


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--tickets", required=True)
    ap.add_argument("--docs", required=True)
    args = ap.parse_args()
    tickets = load_tickets(args.tickets)
    print(json.dumps([evaluate(s, tickets, args.docs) for s in ("section", "chars", "whole")], indent=1))


if __name__ == "__main__":
    main()
