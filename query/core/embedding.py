"""Embedding and cross-encoder reranker loaders."""

import os
from sentence_transformers import CrossEncoder, SentenceTransformer

from ..config import load_env

load_env()

DEFAULT_EMBEDDING_MODEL = "AITeamVN/Vietnamese_Embedding_v2"
DEFAULT_RERANKER_MODEL = "BAAI/bge-reranker-v2-m3"


def get_embedding_model(model_name: str | None = None) -> SentenceTransformer:
    """Load the SentenceTransformer embedding model."""
    resolved_name = model_name or os.getenv("EMBEDDING_MODEL_NAME", DEFAULT_EMBEDDING_MODEL)
    return SentenceTransformer(resolved_name)


def get_cross_encoder(
    model_name: str | None = None,
    max_length: int = 512,
) -> CrossEncoder:
    """Load the CrossEncoder reranking model."""
    resolved_name = model_name or os.getenv("RERANKER_MODEL_NAME", DEFAULT_RERANKER_MODEL)
    return CrossEncoder(resolved_name, max_length=max_length)
