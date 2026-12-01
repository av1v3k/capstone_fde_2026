"""Measure how well the drafting prompt recognises tickets the articles cannot answer, on development tickets.

Takes unique ticket texts that reach the drafting step (not a must-not intent), half labelled not answerable from
the documentation and half answerable, drafts each with the current PR-01, and reports how often the model says
unsure in each group. Development data only, so the prompt is not tuned on the validation set.

Usage: python -m scripts.eval_answerability --tickets <development_tickets.json> --per-group 20
"""
from __future__ import annotations

import argparse
import json
import random

from src.config import MUST_NOT_AUTO_INTENTS
from src.generate import generate
from src.ingest import load_tickets
from src.llm import LLMClient, ProviderUnavailable
from src.retrieve import Retriever


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--tickets", required=True)
    ap.add_argument("--per-group", type=int, default=20)
    ap.add_argument("--seed", type=int, default=7)
    args = ap.parse_args()
    seen, groups = set(), {True: [], False: []}
    for t in load_tickets(args.tickets):
        if t.body in seen or t.labels["intent"] in MUST_NOT_AUTO_INTENTS:
            continue
        seen.add(t.body)
        groups[bool(t.labels["answerable_from_docs"])].append(t)
    rnd = random.Random(args.seed)
    retriever, llm = Retriever(), LLMClient()
    out = {}
    for answerable, ts in groups.items():
        sample = rnd.sample(ts, min(args.per_group, len(ts)))
        unsure = done = 0
        for t in sample:
            passages = retriever.search(t.text)
            if not passages:
                continue
            try:
                d = generate(t, t.labels["intent"], passages, llm)
            except ProviderUnavailable:
                continue
            done += 1
            unsure += d.unsure
        out["answerable" if answerable else "not_answerable"] = {"drafted": done, "unsure": unsure,
                                                                 "unsure_rate": round(unsure / done, 3) if done else None}
    out["llm_stats"] = llm.stats
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
