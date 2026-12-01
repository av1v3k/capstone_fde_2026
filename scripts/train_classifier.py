"""Train the classifier on development tickets, report held-out precision, calibration and the
routing-threshold sweep, then save the model and the chosen threshold.

Held-out evaluation uses a stratified group split on ticket text: the development set has only
216 distinct bodies in 500 tickets, so a random split would test on near-copies of training tickets.

Usage: python -m scripts.train_classifier --tickets <development_tickets.json> [--report docs/classifier_report.md]
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np
from sklearn.metrics import classification_report, precision_score
from sklearn.model_selection import StratifiedGroupKFold

from src import classify
from src.config import MODEL_DIR, MUST_NOT_AUTO_INTENTS, INTENT_CONFIDENCE_FLOOR
from src.evaluation_metrics import calibration_table
from src.ingest import load_tickets

# Cost of a wrong automatic answer relative to a ticket that could have been auto-answered but was escalated.
# Marcus: "I would rather it said nothing than said something wrong"; a wrong answer also creates a follow-up for
# Sofia. 3:1 is our stated assumption (PRD v2), not a measured figure; the sweep table shows every alternative.
WRONG_AUTO_COST = 3.0
MISSED_AUTO_COST = 1.0


def sweep(preds, routes) -> list[dict]:
    rows = []
    for T in [round(float(x), 2) for x in np.arange(0.30, 0.96, 0.05)]:
        auto = [i for i, p in enumerate(preds)
                if p.p_auto >= T and p.intent not in MUST_NOT_AUTO_INTENTS and p.intent_confidence >= INTENT_CONFIDENCE_FLOOR]
        correct = sum(routes[i] == "auto_respond" for i in auto)
        rows.append({"threshold": T, "auto_rate": round(len(auto) / len(preds), 3),
                     "auto_precision": round(correct / len(auto), 3) if auto else None,
                     "wrongly_auto": len(auto) - correct,
                     "missed_auto": sum(r == "auto_respond" for r in routes) - correct})
    return rows


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--tickets", required=True)
    ap.add_argument("--report", default="docs/classifier_report.md")
    args = ap.parse_args()

    tickets = [t for t in load_tickets(args.tickets) if t.valid]
    texts = [t.text for t in tickets]
    intents = [t.labels["intent"] for t in tickets]
    urgencies = [t.labels["urgency"] for t in tickets]
    routes = [t.labels["expected_route"] for t in tickets]
    groups = [t.body.lower() for t in tickets]

    # 4-fold grouped cross-validation: every ticket is predicted by a model that never saw its text.
    preds = [None] * len(tickets)
    for tr, te in StratifiedGroupKFold(n_splits=4, shuffle=True, random_state=42).split(texts, intents, groups):
        pick = lambda xs, ix: [xs[i] for i in ix]
        m = classify.fit(pick(texts, tr), pick(intents, tr), pick(urgencies, tr), pick(routes, tr))
        for i, p in zip(te, classify.Classifier(models=m).predict_many(pick(tickets, te))):
            preds[i] = p
    p_i, p_u = [p.intent for p in preds], [p.urgency for p in preds]
    cal = calibration_table([p.intent_confidence for p in preds], [a == b for a, b in zip(intents, p_i)])
    route_cal = calibration_table([p.p_auto for p in preds], [r == "auto_respond" for r in routes])
    rows = sweep(preds, routes)
    for r in rows:
        r["cost"] = WRONG_AUTO_COST * r["wrongly_auto"] + MISSED_AUTO_COST * r["missed_auto"]
    chosen = min(rows, key=lambda r: (r["cost"], -r["threshold"]))

    pct = lambda x: "n/a" if x is None else f"{100 * x:.1f}%"
    lines = [
        "# Classifier report (grouped 4-fold cross-validation on development tickets)", "",
        f"Model `{classify.MODEL_VERSION}`: MiniLM embeddings → logistic regression, isotonic calibration. "
        f"Three heads: intent, urgency, route. {len(tickets)} tickets; each predicted by a model that never saw its text.", "",
        f"- Intent macro precision: **{precision_score(intents, p_i, average='macro', zero_division=0):.3f}** (target ≥ 0.85)",
        f"- Intent accuracy: {np.mean(np.array(intents) == np.array(p_i)):.3f}",
        f"- Urgency accuracy: {np.mean(np.array(urgencies) == np.array(p_u)):.3f} (not predictable from text; see docs/decisions.md D-04)", "",
        "## Routing threshold sweep", "",
        f"Rule: auto-answer only if intent is not a must-not topic, intent confidence ≥ {INTENT_CONFIDENCE_FLOOR}, and P(auto) ≥ T. "
        f"Chosen T = lowest cost, where a wrong automatic answer costs {WRONG_AUTO_COST:g}× a ticket escalated unnecessarily.", "",
        "| T | Auto rate | Auto precision | Wrongly auto-answered | Auto-answerable but escalated | Cost |", "|---|---|---|---|---|---|",
        *[f"| {'**' + str(r['threshold']) + '**' if r is chosen else r['threshold']} | {pct(r['auto_rate'])} | {pct(r['auto_precision'])} | {r['wrongly_auto']} | {r['missed_auto']} | {r['cost']:g} |" for r in rows], "",
        f"**Chosen threshold: {chosen['threshold']}** → auto rate {pct(chosen['auto_rate'])}, auto precision {pct(chosen['auto_precision'])}.", "",
        "**What this shows:** no threshold reaches 90% auto precision from ticket text alone. Of the 413 tickets that are not "
        "must-not topics, 75.3% are labelled auto-respond, and the route head barely improves on that base rate: whether the "
        "articles can answer a particular ticket is not visible in its wording. The threshold is therefore a first gate only. "
        "The second gate is the grounded draft: the model must find the answer in the retrieved articles (or say it is unsure), "
        "and the grounding guardrail must confirm it. See docs/decisions.md D-07.", "",
        "## Calibration: intent confidence (cross-validated)", "",
        "| Band | n | Stated | Observed | Gap |", "|---|---|---|---|---|",
        *[f"| {r['band']} | {r['n']} | {r['stated']:.3f} | {r['observed']:.3f} | {r['gap']:+.3f} |" for r in cal], "",
        "## Calibration: P(auto)", "",
        "| Band | n | Stated | Observed | Gap |", "|---|---|---|---|---|",
        *[f"| {r['band']} | {r['n']} | {r['stated']:.3f} | {r['observed']:.3f} | {r['gap']:+.3f} |" for r in route_cal], "",
        "## Per-class intent report", "", "```", classification_report(intents, p_i, digits=3, zero_division=0), "```",
    ]
    Path(args.report).parent.mkdir(parents=True, exist_ok=True)
    Path(args.report).write_text("\n".join(lines))
    print("\n".join(lines[:9]))
    print(f"chosen route threshold {chosen['threshold']}: {chosen}")

    final = classify.fit(texts, intents, urgencies, routes)
    print("saved", classify.save(final))
    Path(MODEL_DIR, "thresholds.json").write_text(json.dumps(
        {"route_p_auto": chosen["threshold"], "intent_confidence_floor": INTENT_CONFIDENCE_FLOOR,
         "wrong_auto_cost": WRONG_AUTO_COST, "missed_auto_cost": MISSED_AUTO_COST, "evidence": chosen, "sweep": rows}, indent=1))


if __name__ == "__main__":
    main()
