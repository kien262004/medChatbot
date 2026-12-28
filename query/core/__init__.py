"""Core schemas and lazy-loaded factories for LLM, embeddings, and Qdrant."""

from typing import TYPE_CHECKING

from .structure import (
    AnswerCorrectnessEval,
    AnswerQuery,
    ContextRelevanceEval,
    EvalAnswer,
    FaithfulnessEval,
    FinalAnswer,
    LLMEvalResult,
    QueryPlan,
    RephraseQuery,
    RouteQuery,
    SplitQuery,
    SplitQueryEval,
    SummarizeQuery,
    SummaryAnswer,
)

if TYPE_CHECKING:
    from .embedding import get_cross_encoder, get_embedding_model
    from .llm import HistoryManager, get_llm
    from .rag import get_rag_client

__all__ = [
    "get_llm",
    "HistoryManager",
    "get_rag_client",
    "get_embedding_model",
    "get_cross_encoder",
    "RouteQuery",
    "AnswerQuery",
    "RephraseQuery",
    "SummarizeQuery",
    "SplitQuery",
    "EvalAnswer",
    "SummaryAnswer",
    "FinalAnswer",
    "FaithfulnessEval",
    "ContextRelevanceEval",
    "AnswerCorrectnessEval",
    "LLMEvalResult",
    "SplitQueryEval",
    "QueryPlan",
]

_LAZY_IMPORTS = {
    "get_llm": (".llm", "get_llm"),
    "HistoryManager": (".llm", "HistoryManager"),
    "get_rag_client": (".rag", "get_rag_client"),
    "get_embedding_model": (".embedding", "get_embedding_model"),
    "get_cross_encoder": (".embedding", "get_cross_encoder"),
}


def __getattr__(name: str):
    if name in _LAZY_IMPORTS:
        module_path, attr_name = _LAZY_IMPORTS[name]
        from importlib import import_module

        module = import_module(module_path, __name__)
        return getattr(module, attr_name)
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")