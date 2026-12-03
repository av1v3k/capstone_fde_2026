"""B-08 check: draft replies for development tickets with nothing saved, and measure format, citations and time.

Usage: python -m scripts.eval_drafting --tickets <development_tickets.json> --n 30 --models groq:openai/gpt-oss-120b
"""
import argparse
import json
import random
import time
from collections import Counter

from src.config import MUST_NOT_AUTO_INTENTS
from src.evaluation_metrics import percentile
from src.generate import generate
from src.guardrails import check_grounding
from src.ingest import load_tickets
from src.llm import LLMClient
from src.retrieve import Retriever


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--tickets", required=True)
    ap.add_argument("--n", type=int, default=30)
    ap.add_argument("--models", default=None)
    a = ap.parse_args()
    unique = {t.body.lower(): t for t in load_tickets(a.tickets)
              if t.labels["answerable_from_docs"] and t.labels["intent"] not in MUST_NOT_AUTO_INTENTS}
    sample = random.Random(11).sample(list(unique.values()), a.n)
    retriever, llm = Retriever(), LLMClient(models=a.models.split(",") if a.models else None, cache_dir=None)
    ok = cites = good = grounded = 0
    total, service, errors, models = [], [], Counter(), Counter()
    for t in sample:
        passages = retriever.search(t.text)
        start = time.perf_counter()
        try:
            d = generate(t, t.labels["intent"], passages, llm)
        except Exception as exc:
            errors[str(exc)[:100]] += 1
            continue
        took = time.perf_counter() - start
        total.append(took)
        service.append(max(0, took - d.wait_s))
        models[d.model] += 1
        ok += bool(d.answer)
        ids = {p.doc_id for p in passages}
        cites += len(d.citations)
        good += sum(c["doc_id"] in ids for c in d.citations)
        grounded += not check_grounding(d, passages)
    print(json.dumps({"tickets": a.n, "valid_replies": ok, "citations": cites, "citations_to_found_articles": good,
                      "passed_grounding_check": grounded, "p50_s": round(percentile(total, .5), 2), "p95_s": round(percentile(total, .95), 2),
                      "p50_without_waits_s": round(percentile(service, .5), 2), "p95_without_waits_s": round(percentile(service, .95), 2),
                      "models": models, "errors": errors, "stats": llm.stats}, indent=1))


if __name__ == "__main__":
    main()
