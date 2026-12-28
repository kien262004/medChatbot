"""Medical RAG + rephrase + web-search fallback pipeline."""

import logging
from langchain_core.prompts import ChatPromptTemplate

from ..core import AnswerQuery, RephraseQuery, get_embedding_model, get_llm
from ..prompt_templates import (
    MEDICAL_ANSWER_PROMPT,
    MEDICAL_REPHRASE_PROMPT,
    MEDICAL_SYSTEM_PROMPT,
)
from .medical_rag import MedicalRAG
from .medical_search import MedicalSearch

logger = logging.getLogger(__name__)


class MedicalPipeline:
    """Single-query medical RAG pipeline with rephrasing and web search fallback."""

    def __init__(self, similarity_threshold: float = 0.55):
        self.llm = get_llm()
        self.similarity_threshold = similarity_threshold
        self.embedder = get_embedding_model()
        self.medical_rag = MedicalRAG(embedder=self.embedder)
        self.medical_search = MedicalSearch(max_results=3)
        self._init_prompt()
        self._init_chains()

    def _init_prompt(self) -> None:
        self.rephrase_prompt = ChatPromptTemplate.from_messages([
            ("system", MEDICAL_SYSTEM_PROMPT),
            ("human", MEDICAL_REPHRASE_PROMPT),
        ])
        self.answer_prompt = ChatPromptTemplate.from_messages([
            ("system", MEDICAL_SYSTEM_PROMPT),
            ("human", MEDICAL_ANSWER_PROMPT),
        ])

    def _init_chains(self) -> None:
        self.structured_llm_answer = self.llm.with_structured_output(AnswerQuery)
        self.structured_llm_rephrase = self.llm.with_structured_output(RephraseQuery)
        self.rephrase_chain = self.rephrase_prompt | self.structured_llm_rephrase
        self.answer_chain = self.answer_prompt | self.structured_llm_answer

    def process_medical_answer(self, query: str, context: str = "") -> AnswerQuery:
        return self.answer_chain.invoke({"query": query, "context": context})

    def process_medical_rephrase(self, query: str) -> str:
        results = self.rephrase_chain.invoke({"query": query})
        return results.rephrased_question

    def query(self, user_query: str, max_attempts: int = 3) -> AnswerQuery:
        query = user_query
        for attempt in range(1, max_attempts + 1):
            results = self.medical_rag.query(query)
            thresholded_results = [
                res.payload.get("text", "")
                for res in results
                if res.score >= self.similarity_threshold
            ]
            if thresholded_results:
                context = "\n\n".join(thresholded_results)
                return self.process_medical_answer(query, context=context)

            rephrased = self.process_medical_rephrase(query)
            logger.debug("Attempt %d rephrased query: %s", attempt, rephrased)
            query = rephrased

        return self.medical_search.answer(user_query)