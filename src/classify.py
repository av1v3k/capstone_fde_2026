"""FR-02/FR-03: intent and urgency with calibrated confidence and top-3 alternatives.

A classifier, not an LLM prompt: features are MiniLM sentence embeddings, models are
logistic regressions wrapped in isotonic calibration. This gives (a) deterministic
output for the same input (A5) and (b) a confidence that can be checked against observed
accuracy (governance calibration condition). LLM self-reported confidence offers neither.
"""
from __future__ import annotations

from collections import Counter
from dataclasses import asdict, dataclass, field
from pathlib import Path

import joblib
import numpy as np
from sklearn.calibration import CalibratedClassifierCV
from sklearn.linear_model import LogisticRegression

from src.config import MODEL_DIR
from src.embeddings import embed
from src.ingest import Ticket

FALLBACK_INTENT = "unclear_request"
MODEL_FILE = "classifier.joblib"
MODEL_VERSION = "clf-v1.0"


@dataclass
class Classification:
    intent: str
    intent_confidence: float
    urgency: str
    urgency_confidence: float
    alternatives: list[dict] = field(default_factory=list)
    fallback: bool = False
    model_version: str = MODEL_VERSION

    def to_dict(self) -> dict:
        return asdict(self)


def _make_model(labels: list[str]) -> CalibratedClassifierCV:
    base = LogisticRegression(C=4.0, max_iter=2000)
    smallest = min(Counter(labels).values())
    return CalibratedClassifierCV(base, method="isotonic", cv=max(2, min(5, smallest)))


def fit(texts: list[str], intents: list[str], urgencies: list[str]) -> dict:
    X = embed(texts)
    return {"intent": _make_model(intents).fit(X, intents), "urgency": _make_model(urgencies).fit(X, urgencies),
            "version": MODEL_VERSION}


def save(models: dict, model_dir: str | Path = MODEL_DIR) -> Path:
    path = Path(model_dir) / MODEL_FILE
    path.parent.mkdir(parents=True, exist_ok=True)
    joblib.dump(models, path)
    return path


class Classifier:
    def __init__(self, model_dir: str | Path = MODEL_DIR, models: dict | None = None):
        self.models = models or joblib.load(Path(model_dir) / MODEL_FILE)

    def predict_many(self, tickets: list[Ticket]) -> list[Classification]:
        out: list[Classification | None] = [None] * len(tickets)
        idx = [i for i, t in enumerate(tickets) if t.valid and t.text.strip()]
        if idx:
            X = embed([tickets[i].text for i in idx])
            pi, pu = self.models["intent"].predict_proba(X), self.models["urgency"].predict_proba(X)
            ci, cu = self.models["intent"].classes_, self.models["urgency"].classes_
            for row, i in enumerate(idx):
                order = np.argsort(-pi[row], kind="stable")[:3]
                u = int(np.argmax(pu[row]))
                out[i] = Classification(
                    intent=str(ci[order[0]]), intent_confidence=round(float(pi[row][order[0]]), 4),
                    urgency=str(cu[u]), urgency_confidence=round(float(pu[row][u]), 4),
                    alternatives=[{"intent": str(ci[j]), "confidence": round(float(pi[row][j]), 4)} for j in order],
                )
        return [c or Classification(FALLBACK_INTENT, 0.0, "medium", 0.0, [], fallback=True) for c in out]

    def predict(self, ticket: Ticket) -> Classification:
        return self.predict_many([ticket])[0]
