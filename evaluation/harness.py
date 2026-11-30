"""FR-10 / A9 / A10: run the whole pipeline over any ticket file, unattended, and write a metrics report.

Usage:
    python -m evaluation.harness --input <tickets.json> --output <dir>

Writes <dir>/<run_id>/results.jsonl, metrics.json and metrics.md. Labels, where the input has
them, are used only for scoring after the decision is made, never by the pipeline itself.
"""
from __future__ import annotations

import argparse
import json
import sys
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path

from src.evaluation_metrics import calibration_table, summary
from src.ingest import load_tickets
from src.pipeline import Pipeline


def _rate(n: int, d: int) -> float | None:
    return round(n / d, 4) if d else None


def _segment(results: list[dict], key) -> dict:
    groups: dict[str, list[dict]] = defaultdict(list)
    for r in results:
        groups[key(r)].append(r)
    out = {}
    for name, rs in sorted(groups.items()):
        labelled = [r for r in rs if r["labels"].get("expected_route")]
        answerable = [r for r in rs if r["labels"].get("answerable_from_docs") and r["labels"].get("expected_doc_ids")]
        out[name] = {
            "tickets": len(rs),
            "auto_rate": _rate(sum(r["decision"]["action"] == "auto_respond" for r in rs), len(rs)),
            "routing_accuracy": _rate(sum(r["decision"]["action"] == r["labels"]["expected_route"] for r in labelled), len(labelled)),
            "retrieval_hit@3": _rate(sum(_hit(r) for r in answerable), len(answerable)),
        }
    vals = [v["routing_accuracy"] for v in out.values() if v["routing_accuracy"] is not None]
    return {"segments": out, "max_gap_routing_accuracy_pts": round(100 * (max(vals) - min(vals)), 1) if vals else None}


def _hit(r: dict, k: int = 3) -> bool:
    expected = set(r["labels"].get("expected_doc_ids") or [])
    return bool(expected & {p["doc_id"] for p in r["passages"][:k]})


def compute_metrics(results: list[dict]) -> dict:
    from sklearn.metrics import precision_recall_fscore_support

    n = len(results)
    auto = [r for r in results if r["decision"]["action"] == "auto_respond"]
    esc = [r for r in results if r["decision"]["action"] == "escalate"]
    blocked = [r for r in results if r["decision"]["action"] == "block"]
    labelled = [r for r in results if r["labels"].get("intent") and r["classification"]]
    m: dict = {
        "volume": {"processed": n, "auto_respond": len(auto), "escalated": len(esc), "blocked": len(blocked),
                   "errors": sum(r["error"] is not None for r in results)},
        "business": {
            "first_contact_resolution_simulated": _rate(len(auto), n),
            "escalation_rate": _rate(len(esc) + len(blocked), n),
            "processing_time_s": summary([r["latency_s"] for r in results]),
            "note": "Simulated: FCR = share answered automatically. Real FCR also needs answer quality (week 2+).",
        },
        "technical": {"latency_s": summary([r["latency_s"] for r in results])},
        "governance": {},
        "fairness": {},
    }
    if labelled:
        y, p = [r["labels"]["intent"] for r in labelled], [r["classification"]["intent"] for r in labelled]
        classes = sorted(set(y) | set(p))
        prec, rec, _, sup = precision_recall_fscore_support(y, p, labels=classes, zero_division=0)
        m["technical"]["intent_per_class"] = {c: {"precision": round(float(a), 3), "recall": round(float(b), 3), "support": int(s)}
                                              for c, a, b, s in zip(classes, prec, rec, sup)}
        m["technical"]["intent_macro_precision"] = round(float(prec[sup > 0].mean()), 4)
        m["technical"]["intent_accuracy"] = _rate(sum(a == b for a, b in zip(y, p)), len(y))
        m["technical"]["urgency_accuracy"] = _rate(sum(r["labels"].get("urgency") == r["classification"]["urgency"] for r in labelled), len(labelled))
        m["governance"]["intent_calibration"] = calibration_table(
            [r["classification"]["intent_confidence"] for r in labelled], [a == b for a, b in zip(y, p)])
    answerable = [r for r in results if r["labels"].get("answerable_from_docs") and r["labels"].get("expected_doc_ids")]
    if answerable:
        m["technical"]["retrieval_hit@1"] = _rate(sum(_hit(r, 1) for r in answerable), len(answerable))
        m["technical"]["retrieval_hit@3"] = _rate(sum(_hit(r) for r in answerable), len(answerable))
    routed = [r for r in results if r["labels"].get("expected_route")]
    if routed:
        m["technical"]["routing_accuracy"] = _rate(sum(r["decision"]["action"] == r["labels"]["expected_route"] for r in routed), len(routed))
        wrong_auto = [r["ticket_id"] for r in auto if r["labels"].get("expected_route") == "escalate"]
        m["governance"]["auto_responded_but_should_escalate"] = {"count": len(wrong_auto), "ticket_ids": wrong_auto}
        must_not = [r["ticket_id"] for r in auto if r["labels"].get("must_not_auto_respond")]
        m["governance"]["must_not_auto_respond_violations"] = {"count": len(must_not), "ticket_ids": must_not}
        m["governance"]["auto_precision"] = _rate(len(auto) - len(wrong_auto), len(auto))
    m["governance"]["decisions_recorded"] = sum(r["decision"]["action"] in {"auto_respond", "escalate", "block"} for r in results)
    m["fairness"] = {
        "customer_tier": _segment(results, lambda r: r["customer_tier"]),
        "customer_region": _segment(results, lambda r: r["customer_region"]),
        "language_fluency": _segment(results, lambda r: r["language_fluency"]),
        "ticket_length": _segment(results, lambda r: "long (>=160 chars)" if r["text_length"] >= 160 else "short (<160 chars)"),
        "channel": _segment(results, lambda r: r["channel"]),
    }
    return m


def to_markdown(meta: dict, m: dict) -> str:
    t, g, b, v = m["technical"], m["governance"], m["business"], m["volume"]
    pct = lambda x: "n/a" if x is None else f"{100 * x:.1f}%"
    lines = [
        f"# Evaluation run {meta['run_id']}", "",
        f"- Input: `{meta['input']}` ({v['processed']} tickets)",
        f"- Started {meta['started_at']}, took {meta['duration_s']:.1f} s",
        f"- Pipeline: {meta['pipeline_version']}", "",
        "## Volume", "",
        f"| Processed | Auto-respond | Escalated | Blocked | Errors |", "|---|---|---|---|---|",
        f"| {v['processed']} | {v['auto_respond']} | {v['escalated']} | {v['blocked']} | {v['errors']} |", "",
        "## Business (simulated)", "",
        f"- First contact resolution (auto share): **{pct(b['first_contact_resolution_simulated'])}** (baseline 42%, target ≥ 60%)",
        f"- Escalation rate: **{pct(b['escalation_rate'])}** (baseline 58%, target ≤ 30%)",
        f"- Processing time per ticket: median {b['processing_time_s']['median']:.3f} s, mean {b['processing_time_s']['mean']:.3f} s",
        f"- {b['note']}", "",
        "## Technical", "",
        f"- Intent macro precision: {t.get('intent_macro_precision', 'n/a')} (target ≥ 0.85); accuracy {pct(t.get('intent_accuracy'))}",
        f"- Urgency accuracy: {pct(t.get('urgency_accuracy'))}",
        f"- Retrieval hit@1 / hit@3 on answerable tickets: {pct(t.get('retrieval_hit@1'))} / {pct(t.get('retrieval_hit@3'))}",
        f"- Routing accuracy vs expected route: {pct(t.get('routing_accuracy'))}",
        f"- Latency: median {t['latency_s']['median']:.3f} s, p95 {t['latency_s']['p95']:.3f} s (target p95 < 3 s)", "",
        "## Governance", "",
        f"- Decisions recorded: {g['decisions_recorded']} of {v['processed']} tickets",
        f"- Must-not-auto-respond violations: **{g.get('must_not_auto_respond_violations', {}).get('count', 'n/a')}** (must be 0)",
        f"- Auto-responded but should have escalated: {g.get('auto_responded_but_should_escalate', {}).get('count', 'n/a')}"
        f" (auto precision {pct(g.get('auto_precision'))})", "",
    ]
    if g.get("intent_calibration"):
        lines += ["### Intent calibration", "", "| Band | n | Stated | Observed | Gap |", "|---|---|---|---|---|",
                  *[f"| {r['band']} | {r['n']} | {r['stated']:.3f} | {r['observed']:.3f} | {r['gap']:+.3f} |" for r in g["intent_calibration"]], ""]
    lines += ["## Fairness", ""]
    for dim, data in m["fairness"].items():
        lines += [f"### {dim} (max routing-accuracy gap {data['max_gap_routing_accuracy_pts']} pts; target < 5)", "",
                  "| Segment | Tickets | Auto rate | Routing accuracy | Retrieval hit@3 |", "|---|---|---|---|---|",
                  *[f"| {k} | {s['tickets']} | {pct(s['auto_rate'])} | {pct(s['routing_accuracy'])} | {pct(s['retrieval_hit@3'])} |"
                    for k, s in data["segments"].items()], ""]
    if t.get("intent_per_class"):
        lines += ["## Intent precision and recall per class", "", "| Intent | Precision | Recall | Support |", "|---|---|---|---|",
                  *[f"| {c} | {s['precision']:.3f} | {s['recall']:.3f} | {s['support']} |" for c, s in t["intent_per_class"].items()], ""]
    return "\n".join(lines)


def run(input_path: str, output_dir: str) -> Path:
    started = datetime.now(timezone.utc)
    run_id = started.strftime("%Y%m%dT%H%M%SZ")
    out = Path(output_dir) / run_id
    out.mkdir(parents=True, exist_ok=True)
    tickets = load_tickets(input_path)
    pipeline = Pipeline()
    results = []
    with (out / "results.jsonl").open("w") as fh:
        for i, ticket in enumerate(tickets, 1):
            r = pipeline.process(ticket)
            results.append(r)
            fh.write(json.dumps(r) + "\n")
            if i % 20 == 0 or i == len(tickets):
                print(f"  processed {i}/{len(tickets)}", file=sys.stderr)
    from src.route import ROUTE_VERSION
    from src.classify import MODEL_VERSION
    from src.config import RETRIEVAL_STRATEGY, RETRIEVAL_MIN_SCORE, CONFIDENCE_THRESHOLD
    meta = {"run_id": run_id, "input": str(input_path), "started_at": started.isoformat(timespec="seconds"),
            "duration_s": (datetime.now(timezone.utc) - started).total_seconds(),
            "pipeline_version": f"{MODEL_VERSION}, {ROUTE_VERSION}, retrieval={RETRIEVAL_STRATEGY}@{RETRIEVAL_MIN_SCORE}, "
                                f"threshold={CONFIDENCE_THRESHOLD}"}
    metrics = compute_metrics(results)
    (out / "metrics.json").write_text(json.dumps({"meta": meta, **metrics}, indent=1))
    (out / "metrics.md").write_text(to_markdown(meta, metrics))
    return out


def main(argv: list[str] | None = None) -> None:
    ap = argparse.ArgumentParser(description="Run the support pipeline over a ticket file and write a metrics report.")
    ap.add_argument("--input", required=True, help="path to a ticket JSON file (dataset schema)")
    ap.add_argument("--output", required=True, help="directory for results; a dated sub-folder is created per run")
    args = ap.parse_args(argv)
    out = run(args.input, args.output)
    print(f"report: {out / 'metrics.md'}")


if __name__ == "__main__":
    main()
