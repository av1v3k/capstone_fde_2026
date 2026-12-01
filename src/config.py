"""Central configuration. Values come from .env (see .env.example); nothing secret is hard-coded."""
from __future__ import annotations

import os
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()

ROOT = Path(__file__).resolve().parent.parent

# Where the capstone datasets live. Point this at the pack's 05_Datasets folder.
DATA_DIR = Path(os.getenv("DATA_DIR", ROOT / "data")).expanduser()
DOCS_PATH = Path(os.getenv("DOCS_PATH", DATA_DIR / "documentation.json")).expanduser()
DEV_TICKETS_PATH = Path(os.getenv("DEV_TICKETS_PATH", DATA_DIR / "development_tickets.json")).expanduser()

STORAGE_DIR = Path(os.getenv("STORAGE_DIR", ROOT / "storage")).expanduser()
CHROMA_PATH = Path(os.getenv("CHROMA_PATH", STORAGE_DIR / "chroma")).expanduser()
MODEL_DIR = Path(os.getenv("MODEL_DIR", STORAGE_DIR / "models")).expanduser()

EMBEDDING_MODEL = os.getenv("EMBEDDING_MODEL", "all-MiniLM-L6-v2")
RETRIEVAL_TOP_K = int(os.getenv("RETRIEVAL_TOP_K", "5"))
# "whole" chosen over "section" and "chars": best hit@3 and smallest fluent/non-fluent gap (docs/decisions.md)
RETRIEVAL_STRATEGY = os.getenv("RETRIEVAL_STRATEGY", "whole")
# Minimum cosine similarity for a passage to count as relevant. Chosen from dev data
# by scripts/compare_chunking.py; see docs/decisions.md.
RETRIEVAL_MIN_SCORE = float(os.getenv("RETRIEVAL_MIN_SCORE", "0.30"))
# Intent confidence below this always escalates. 0.80 is the bottom of the calibrated band (docs/classifier_report.md).
INTENT_CONFIDENCE_FLOOR = float(os.getenv("CONFIDENCE_THRESHOLD", "0.80"))
CONFIDENCE_THRESHOLD = INTENT_CONFIDENCE_FLOOR  # name used in .env.example


def route_threshold() -> float:
    """P(auto) threshold. Chosen from development data by scripts/train_classifier.py; env var overrides."""
    if os.getenv("ROUTE_THRESHOLD"):
        return float(os.environ["ROUTE_THRESHOLD"])
    path = MODEL_DIR / "thresholds.json"
    if path.exists():
        import json
        return float(json.loads(path.read_text())["route_p_auto"])
    return 0.5


# Kill switch (Governance §5): set AUTO_RESPOND_ENABLED=false and every ticket escalates. Read on every ticket,
# so it takes effect for the API without a restart.
def auto_respond_enabled() -> bool:
    return os.getenv("AUTO_RESPOND_ENABLED", "true").strip().lower() not in {"0", "false", "no", "off"}


# Model provider (OpenRouter, OpenAI-compatible API)
OPENROUTER_URL = os.getenv("OPENROUTER_URL", "https://openrouter.ai/api/v1/chat/completions")
MODEL_NAME = os.getenv("MODEL_NAME", "google/gemma-4-31b-it:free")
MODEL_FALLBACK = os.getenv("MODEL_FALLBACK", "openrouter/free")
LLM_TIMEOUT_S = float(os.getenv("LLM_TIMEOUT_S", "45"))
LLM_MAX_RETRIES = int(os.getenv("LLM_MAX_RETRIES", "3"))
LLM_MIN_INTERVAL_S = float(os.getenv("LLM_MIN_INTERVAL_S", "3.0"))  # free tier ~20 requests/minute
LLM_CACHE_DIR = Path(os.getenv("LLM_CACHE_DIR", STORAGE_DIR / "llm_cache")).expanduser()
ESCALATION_SUMMARY_LLM = os.getenv("ESCALATION_SUMMARY_LLM", "false").strip().lower() in {"1", "true", "yes", "on"}
DATABASE_PATH = Path(os.getenv("DATABASE_URL", f"sqlite:///{STORAGE_DIR / 'decisions.db'}").replace("sqlite:///", "")).expanduser()

CHANNELS = ("email", "chat", "docs_comment", "forum")

# Intents that must never be answered automatically (dataset labels + Daniel's interview).
MUST_NOT_AUTO_INTENTS = frozenset(
    {"security_incident", "compliance_request", "feature_request", "unclear_request"}
)
