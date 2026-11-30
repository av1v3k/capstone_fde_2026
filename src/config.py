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
CONFIDENCE_THRESHOLD = float(os.getenv("CONFIDENCE_THRESHOLD", "0.80"))

CHANNELS = ("email", "chat", "docs_comment", "forum")

# Intents that must never be answered automatically (dataset labels + Daniel's interview).
MUST_NOT_AUTO_INTENTS = frozenset(
    {"security_incident", "compliance_request", "feature_request", "unclear_request"}
)
