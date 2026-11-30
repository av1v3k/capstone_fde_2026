"""Single shared sentence-transformer, loaded once per process."""
from __future__ import annotations

from functools import lru_cache

import numpy as np

from src.config import EMBEDDING_MODEL


@lru_cache(maxsize=1)
def _model():
    from sentence_transformers import SentenceTransformer

    return SentenceTransformer(EMBEDDING_MODEL)


def embed(texts: list[str]) -> np.ndarray:
    """L2-normalised embeddings, so dot product == cosine similarity."""
    return _model().encode(texts, batch_size=64, normalize_embeddings=True, show_progress_bar=False)
