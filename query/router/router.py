from typing import Literal
from pydantic import BaseModel, Field
from langchain_core.prompts import ChatPromptTemplate
from ..core import get_llm
from ..prompt_templates import ROUTER_SYSTEM_PROMPT, ROUTER_HUMAN_PROMPT

import logging

logger = logging.getLogger(__name__)

class RouteQuery(BaseModel):
    """Route a user query to the appropriate data source."""

    datasource: Literal["medical_knowledge", "store_database"] = Field(
        ...,
        description="Route to store_database for sales-related queries or medical_knowledge for medical queries",
    )
    reasoning: str = Field(..., description="Brief for the decision")


class Router:
    def __init__(self):
        self.llm = get_llm()
        self.structured_llm = self.llm.with_structured_output(RouteQuery)
        self.prompt = self._create_prompt()
        self.router_chain = self.prompt | self.structured_llm

    def _create_prompt(self):

        return ChatPromptTemplate.from_messages(
            [
                ("system", ROUTER_SYSTEM_PROMPT),
                ("human", ROUTER_HUMAN_PROMPT),
            ]
        )

    def route(self, question: str) -> RouteQuery:
        try:
            result = self.router_chain.invoke({"question": question})
            logger.info(f"Routed question to: {result.datasource} - {result.reasoning}")
            return result
        except Exception as e:
            logger.error(f"Error in routing: {e}")
            # Default to medical knowledge if routing fails
            return RouteQuery(
                datasource="medical_knowledge",
                reasoning="Fallback due to routing error",
            )
