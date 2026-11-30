"""Train the classifier on development tickets, report held-out precision and calibration, save the model.

Held-out evaluation uses a group split on ticket text: the development set has only 216
distinct bodies in 500 tickets, so a random split would test on near-copies of training
tickets and overstate accuracy.

Usage: python -m scripts.train_classifier --tickets <development_tickets.json> [--report docs/classifier_report.md]
"""
from __future__ import annotations

import argparse
from pathlib import Path

import numpy as np
from sklearn.metrics import classification_report, precision_score
from sklearn.model_selection import StratifiedGroupKFold

from src import classify
from src.evaluation_metrics import calibration_table
from src.ingest import load_tickets


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--tickets", required=True)
    ap.add_argument("--report", default="docs/classifier_report.md")
    args = ap.parse_args()

    tickets = [t for t in load_tickets(args.tickets) if t.valid]
    texts = [t.text for t in tickets]
    intents = [t.labels["intent"] for t in tickets]
    urgencies = [t.labels["urgency"] for t in tickets]
    groups = [t.body.lower() for t in tickets]

    tr, te = next(StratifiedGroupKFold(n_splits=4, shuffle=True, random_state=42).split(texts, intents, groups))
    pick = lambda xs, ix: [xs[i] for i in ix]
    held = classify.fit(pick(texts, tr), pick(intents, tr), pick(urgencies, tr))
    preds = classify.Classifier(models=held).predict_many(pick(tickets, te))
    y_i, p_i = pick(intents, te), [p.intent for p in preds]
    y_u, p_u = pick(urgencies, te), [p.urgency for p in preds]
    cal = calibration_table([p.intent_confidence for p in preds], [a == b for a, b in zip(y_i, p_i)])

    lines = [
        "# Classifier report (held-out development split)",
        "",
        f"Model `{classify.MODEL_VERSION}`: MiniLM embeddings → logistic regression, isotonic calibration (5-fold).",
        f"Train {len(tr)} / held-out {len(te)} tickets, grouped by ticket text so near-duplicates never straddle the split.",
        "",
        f"- Intent macro precision: **{precision_score(y_i, p_i, average='macro', zero_division=0):.3f}** (target ≥ 0.85)",
        f"- Intent accuracy: {np.mean(np.array(y_i) == np.array(p_i)):.3f}",
        f"- Urgency accuracy: {np.mean(np.array(y_u) == np.array(p_u)):.3f}",
        "",
        "## Calibration (intent)",
        "",
        "| Band | n | Stated confidence | Observed accuracy | Gap |",
        "|---|---|---|---|---|",
        *[f"| {r['band']} | {r['n']} | {r['stated']:.3f} | {r['observed']:.3f} | {r['gap']:+.3f} |" for r in cal],
        "",
        "## Per-class intent report",
        "",
        "```",
        classification_report(y_i, p_i, digits=3, zero_division=0),
        "```",
        "",
        "## Urgency report",
        "",
        "```",
        classification_report(y_u, p_u, digits=3, zero_division=0),
        "```",
    ]
    Path(args.report).parent.mkdir(parents=True, exist_ok=True)
    Path(args.report).write_text("\n".join(lines))
    print("\n".join(lines[:12]))

    final = classify.fit(texts, intents, urgencies)  # production model uses all development data
    print("saved", classify.save(final))


if __name__ == "__main__":
    main()
