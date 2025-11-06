from qdrant_client import models
from qdrant_client.http.models import ScoredPoint
from ..core import get_rag_client

class MedicalRAG:
    def __init__(self, cfg):
        self.rag_client = get_rag_client()
        self.collection_name = cfg.RAG_COLLECTION_NAME
        self.model_name = cfg.RAG_EMBEDDING_MODEL_NAME
        self.limit = cfg.RAG_LIMIT_RESULTS
        
    def query(self, query: str) -> list[ScoredPoint]:
        results = self.rag_client.query_points(
            collection_name=self.collection_name,
            query=models.Document(text=query, model=self.model_name),
            limit=self.limit,
        )
        return results