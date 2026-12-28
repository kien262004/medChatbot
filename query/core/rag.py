"""Qdrant vector database client factory."""

from qdrant_client import QdrantClient

from ..config import get_env, load_env

load_env()


def get_rag_client() -> QdrantClient:
    """Initialize and return a QdrantClient configured from environment variables."""
    qdrant_url = get_env("QDRANT_URL", required=True)
    qdrant_api_key = get_env("QDRANT_API_KEY", required=True)
    return QdrantClient(url=qdrant_url, api_key=qdrant_api_key)