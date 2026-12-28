"""RAG retrieval implementations for medical knowledge stored in Qdrant."""

import logging
from typing import List, Optional

from ..config import get_env, load_env
from ..core import get_rag_client

logger = logging.getLogger(__name__)
load_env()


class BaseMedicalRAG:
    """Base dense retriever backed by Qdrant."""

    def __init__(self, embedder, collection_name: Optional[str] = None):
        self.rag_client = get_rag_client()
        self.collection_name = collection_name or get_env("COLLECTION_NAME", required=True)
        self.embedder = embedder

    def retrieve(self, query: str, limit: int = 5):
        """Encode query and retrieve top-k dense hits from Qdrant."""
        query_embedding = self.embedder.encode([query], convert_to_numpy=True).tolist()[0]
        return self.rag_client.search(
            collection_name=self.collection_name,
            query_vector=query_embedding,
            limit=limit,
        )


class MedicalNativeRAG(BaseMedicalRAG):
    """Standard single-stage dense retrieval."""

    def query(self, query: str, limit: int = 5):
        return self.retrieve(query, limit=limit)


class MedicalRerankRAG(BaseMedicalRAG):
    """Two-stage retrieval: dense retrieval followed by CrossEncoder reranking."""

    def __init__(
        self,
        embedder,
        reranker,
        collection_name: Optional[str] = None,
        dense_weight: float = 0.2,
    ):
        super().__init__(embedder=embedder, collection_name=collection_name)
        self.reranker = reranker
        self.dense_weight = dense_weight

    def rerank(self, query: str, hits: List, top_k: int = 5):
        if not hits:
            return []

        pairs = [(query, h.payload.get("text", "")) for h in hits]
        scores = self.reranker.predict(pairs)

        scored_hits = [
            (hit, float(score) + self.dense_weight * float(hit.score))
            for hit, score in zip(hits, scores)
        ]
        scored_hits.sort(key=lambda item: item[1], reverse=True)
        return [hit for hit, _ in scored_hits[:top_k]]

    def query(self, query: str, limit1: int = 20, limit2: int = 5):
        hits = self.retrieve(query, limit=limit1)
        if not hits:
            return []
        return self.rerank(query, hits, top_k=limit2)


class MedicalRerankUpdateRAG(MedicalRerankRAG):
    """Query decomposition/rephrasing + multi-query dense retrieval + CrossEncoder reranking."""

    def __init__(
        self,
        embedder,
        reranker,
        chain,
        collection_name: Optional[str] = None,
        dense_weight: float = 0.2,
    ):
        super().__init__(
            embedder=embedder,
            reranker=reranker,
            collection_name=collection_name,
            dense_weight=dense_weight,
        )
        self.chain = chain

    def query(
        self,
        query: str,
        limit1: int = 20,
        limit2: int = 5,
        enable_logging: bool = False,
    ):
        res = self.chain.invoke({"query": query})
        queries = res.queries

        seen_ids = set()
        hits = []
        for sub_query in queries:
            sub_hits = self.retrieve(sub_query, limit=limit1)
            new_hits = [h for h in sub_hits if h.id not in seen_ids]
            seen_ids.update(h.id for h in new_hits)
            hits.extend(new_hits)

        if enable_logging and hits:
            texts = "\n".join(h.payload.get("text", "") for h in hits)
            logger.info("[RAG] Retrieved %d unique hits:\n%s", len(hits), texts)

        if not hits:
            return []

        return self.rerank(query, hits, top_k=limit2)


# Backward-compatible alias for MedicalPipeline
MedicalRAG = MedicalNativeRAG