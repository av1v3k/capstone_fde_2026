"""Metric helpers shared by the harness and training scripts (Evaluation Framework §2–3)."""
from __future__ import annotations

import statistics


def calibration_table(confidences: list[float], correct: list[bool], bands: int = 5) -> list[dict]:
    rows = []
    for i in range(bands):
        lo, hi = i / bands, (i + 1) / bands
        idx = [k for k, c in enumerate(confidences) if lo <= c < hi or (i == bands - 1 and c == 1.0)]
        if not idx:
            continue
        stated = sum(confidences[k] for k in idx) / len(idx)
        observed = sum(correct[k] for k in idx) / len(idx)
        rows.append({"band": f"{lo:.1f}-{hi:.1f}", "n": len(idx), "stated": round(stated, 3),
                     "observed": round(observed, 3), "gap": round(stated - observed, 3)})
    return rows


def percentile(values: list[float], p: float) -> float:
    if not values:
        return 0.0
    ordered = sorted(values)
    k = max(0, min(len(ordered) - 1, int(round(p * (len(ordered) - 1)))))
    return ordered[k]


def summary(values: list[float]) -> dict:
    if not values:
        return {"mean": 0.0, "median": 0.0, "p95": 0.0}
    return {"mean": round(statistics.mean(values), 4), "median": round(statistics.median(values), 4),
            "p95": round(percentile(values, 0.95), 4)}
