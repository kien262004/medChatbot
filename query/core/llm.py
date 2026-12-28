"""LLM factory and conversation history manager."""

import os
from langchain_core.prompts import ChatPromptTemplate
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_openai import ChatOpenAI

from ..config import get_env, load_env
from ..prompt_templates.base import SUMMARIZE_HISTORY_PROMPT, SUMMARIZE_SYSTEM_PROMPT
from .structure import SummarizeQuery

load_env()

CEREBRAS_API_BASE = "https://api.cerebras.ai/v1"

CEREBRAS_MODELS = {
    "openai-oss": "gpt-oss-120b",
    "llama3": "llama-3.3-70b",
    "qwen3": "qwen-3-32b",
}


def get_llm(type_model: str | None = None, temperature: float = 0.3):
    """Initialize a chat LLM client by model alias.

    Supported aliases: 'gemini', 'openai-oss', 'llama3', 'qwen3'.
    """
    model_key = type_model or os.getenv("DEFAULT_LLM_MODEL", "gemini")

    if model_key == "gemini":
        return ChatGoogleGenerativeAI(
            model="gemini-2.5-flash-lite",
            temperature=temperature,
            google_api_key=get_env("GOOGLE_API_KEY", required=True),
        )

    if model_key in CEREBRAS_MODELS:
        return ChatOpenAI(
            model=CEREBRAS_MODELS[model_key],
            openai_api_base=CEREBRAS_API_BASE,
            openai_api_key=get_env("CEREBRAS_API_KEY", required=True),
            temperature=temperature,
        )

    supported = ", ".join(["gemini", *CEREBRAS_MODELS.keys()])
    raise ValueError(f"Unsupported model type '{model_key}'. Choose from: {supported}")


class HistoryManager:
    """Manage per-user chat history with automatic LLM summarization."""

    def __init__(self, llm, max_length: int = 500):
        self.history: dict[str, list[dict[str, str]]] = {}
        self.llm = llm
        self.max_length = max_length
        self.prompt = ChatPromptTemplate.from_messages([
            ("system", SUMMARIZE_SYSTEM_PROMPT),
            ("user", SUMMARIZE_HISTORY_PROMPT),
        ])
        self.structured_llm = self.llm.with_structured_output(SummarizeQuery)
        self.history_chain = self.prompt | self.structured_llm

    def put_history(self, user_id: str, role: str, message: str) -> None:
        if user_id not in self.history:
            self.history[user_id] = []
        self.history[user_id].append({"role": role, "content": message})

        full_text = self._history_to_text(user_id)
        if len(full_text) > self.max_length:
            summary = self.summarize_history(user_id)
            self.history[user_id] = [
                {"role": "system", "content": f"Tóm tắt hội thoại: {summary}"}
            ]

    def _history_to_text(self, user_id: str) -> str:
        if user_id not in self.history:
            return ""
        return "\n".join(
            f"{entry['role']}: {entry['content']}" for entry in self.history[user_id]
        )

    def get_history(self, user_id: str) -> str:
        return self._history_to_text(user_id)

    def summarize_history(self, user_id: str) -> str:
        if user_id not in self.history or not self.history[user_id]:
            return "No history available."

        history_text = self.get_history(user_id)
        result = self.history_chain.invoke({"history": history_text})
        return result.summary
