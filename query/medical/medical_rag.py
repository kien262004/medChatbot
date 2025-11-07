from http import client
import numpy as np
from qdrant_client import models
from qdrant_client.http.models import ScoredPoint
from sentence_transformers import SentenceTransformer
from ..core import get_rag_client

class MedicalRAG:
    def __init__(self):
        self.rag_client = get_rag_client()
        self.collection_name = "longchau_drug_rag"
        # self.model_name = cfg.RAG_EMBEDDING_MODEL_NAME
        self.model = SentenceTransformer("AITeamVN/Vietnamese_Embedding_v2")
        self.limit = 5
        
    def query(self, query: str):
        embeddings = self.model.encode([query], convert_to_numpy=True).tolist()[0]
        hits = self.rag_client.search(
            collection_name=self.collection_name,
            query_vector=embeddings,
            limit=self.limit
        )
        return hits