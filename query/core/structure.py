from typing import Literal
from pydantic import BaseModel, Field

class RouteQuery(BaseModel):
    """Route a user query to the appropriate data source."""

    datasource: Literal["medical_knowledge", "store_database"] = Field(
        ...,
        description="Route to store_database for sales-related queries or medical_knowledge for medical queries",
    )
    reasoning: str = Field(..., description="Brief for the decision")

class AnswerQuery(BaseModel):
    """Answer a user query with context."""

    answer: str = Field(..., description="The answer to the user's query based on the provided context")
    source: str = Field(..., description="The source of the information used to answer the query")

class RephraseQuery(BaseModel):
    """Rephrase a user query for better retrieval."""

    rephrased_question: str = Field(..., description="The rephrased version of the user's query")

class SummarizeQuery(BaseModel):
    """Summarize a long text into a concise summary."""

    summary: str = Field(..., description="A concise summary of the provided text")

class SplitQuery(BaseModel):
    """Split a user query into multiple sub-queries."""

    queries: list[str] = Field(..., description="List of K sub-queries split from the original query")
    reasoning: str = Field(..., description="Brief explanation of why the query was split this way")

class EvalAnswer(BaseModel):
    """Evaluate the quality of an answer."""

    is_satisfactory: bool = Field(..., description="Whether the answer is satisfactory (True) or needs improvement (False)")
    score: float = Field(..., description="Quality score from 0.0 to 1.0")
    reasoning: str = Field(..., description="Explanation of the evaluation")
    should_retry: bool = Field(..., description="Whether to retry generating the answer (True) or proceed to web search (False)")

class SummaryAnswer(BaseModel):
    """Summarize multiple answers into a single comprehensive answer."""

    summary: str = Field(..., description="The summarized and consolidated answer from multiple sources")
    sources: list[str] = Field(..., description="List of sources used in the summary")

class FinalAnswer(BaseModel):
    """Final answer to return to the user."""

    answer: str = Field(..., description="The final answer to the user's query")
    sources: list[str] = Field(..., description="List of sources used")
    confidence: float = Field(..., description="Confidence score from 0.0 to 1.0")