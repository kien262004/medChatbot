"""Public exports for the query package (lazy-loaded to avoid heavy import overhead)."""

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from .agent import AgentResponse, MedChatbotPipeline
    from .medical_query_pipeline import MedicalQueryPipeline
    from .router import Router
    from .store import StorePipeline

__all__ = [
    "AgentResponse",
    "MedChatbotPipeline",
    "MedicalQueryPipeline",
    "Router",
    "StorePipeline",
]

_LAZY_IMPORTS = {
    "AgentResponse": (".agent", "AgentResponse"),
    "MedChatbotPipeline": (".agent", "MedChatbotPipeline"),
    "MedicalQueryPipeline": (".medical_query_pipeline", "MedicalQueryPipeline"),
    "Router": (".router", "Router"),
    "StorePipeline": (".store", "StorePipeline"),
}


def __getattr__(name: str):
    if name in _LAZY_IMPORTS:
        module_path, attr_name = _LAZY_IMPORTS[name]
        from importlib import import_module

        module = import_module(module_path, __name__)
        return getattr(module, attr_name)
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
