"""Unified medChatbot orchestrator routing between medical RAG and store database pipelines."""

import logging
from dataclasses import dataclass, field
from typing import Any, List, Optional

from .medical_query_pipeline import MedicalQueryPipeline
from .router import Router
from .store import StorePipeline

logger = logging.getLogger(__name__)


@dataclass
class AgentResponse:
    """Unified response returned by MedChatbotPipeline."""

    answer: str
    route: str
    sources: List[str] = field(default_factory=list)
    confidence: float = 1.0
    is_image: bool = False
    image: Any = None
    sql: Optional[str] = None


class MedChatbotPipeline:
    """Top-level agent that routes queries to either medical RAG or store SQLite DB."""

    def __init__(
        self,
        max_retries: int = 3,
        enable_store: bool = True,
        db_path: Optional[str] = None,
    ):
        self.router = Router()
        self.medical_pipeline = MedicalQueryPipeline(max_retries=max_retries)
        self.enable_store = enable_store
        self.db_path = db_path
        self._store_pipeline: Optional[StorePipeline] = None

    @property
    def store_pipeline(self) -> StorePipeline:
        if self._store_pipeline is None:
            self._store_pipeline = StorePipeline(db_path=self.db_path)
        return self._store_pipeline

    def process_query(self, user_query: str) -> AgentResponse:
        """Route and process a user query end-to-end."""
        route_decision = self.router.route(user_query)
        logger.info(
            "Routed query to '%s' (%s)",
            route_decision.datasource,
            route_decision.reasoning,
        )

        if route_decision.datasource == "store_database" and self.enable_store:
            store_res = self.store_pipeline.query(user_query)
            return AgentResponse(
                answer=store_res["text"],
                route="store_database",
                sources=["Store SQLite Database"],
                confidence=1.0,
                is_image=store_res.get("is_image", False),
                image=store_res.get("image"),
                sql=store_res.get("sql"),
            )

        medical_res = self.medical_pipeline.process_query(user_query)
        return AgentResponse(
            answer=medical_res.answer,
            route="medical_knowledge",
            sources=medical_res.sources,
            confidence=medical_res.confidence,
        )
