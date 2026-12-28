"""Store database SQL query and visualization pipeline."""

import io
import logging
from pathlib import Path
from typing import Any, Dict, Optional

import cv2
import matplotlib
import numpy as np
import pandas as pd
from langchain_community.utilities import SQLDatabase
from langchain_core.prompts import ChatPromptTemplate
from sqlalchemy import text

from ..config import DEFAULT_DB_PATH
from ..core import AnswerQuery, QueryPlan, get_llm
from ..prompt_templates import (
    SYSTEM_STORE_ANSWER_PROMPT,
    SYSTEM_STORE_PLAN_PROMPT,
    USER_STORE_ANSWER_PROMPT,
)

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

logger = logging.getLogger(__name__)


def _validate_readonly_sql(sql: str) -> None:
    """Ensure generated SQL is a read-only SELECT/WITH statement."""
    normalized = sql.strip().lstrip("(").upper()
    if not (normalized.startswith("SELECT") or normalized.startswith("WITH")):
        raise ValueError(f"Chỉ cho phép truy vấn SELECT/WITH, nhận được: {sql}")


def plot_chart(payload: Dict[str, Any]) -> np.ndarray:
    """Render a line, bar, or pie chart from tabular records into a BGR image array."""
    df = pd.DataFrame(payload["data"])
    chart_type = payload.get("chart_type", "bar")
    x_col = payload["x"]
    y_col = payload["y"]

    plt.figure(figsize=(8, 5))
    if chart_type == "line":
        plt.plot(df[x_col], df[y_col])
    elif chart_type == "pie":
        plt.pie(df[y_col], labels=df[x_col], autopct="%1.1f%%")
    else:
        plt.bar(df[x_col], df[y_col])

    plt.title(payload.get("title") or "Biểu đồ")
    plt.tight_layout()

    buf = io.BytesIO()
    plt.savefig(buf, format="png")
    plt.close()

    return cv2.imdecode(np.frombuffer(buf.getvalue(), np.uint8), cv2.IMREAD_COLOR)


def dataframe_to_markdown(df: pd.DataFrame, max_rows: int = 50) -> str:
    """Format a pandas DataFrame as a Markdown table with a row cap."""
    if df.empty:
        return "Không có dữ liệu phù hợp."

    if len(df) <= max_rows:
        return df.to_markdown(index=False)

    return (
        f"Dữ liệu có {len(df)} dòng.\n\n"
        f"{max_rows} dòng đầu:\n"
        f"{df.head(max_rows).to_markdown(index=False)}"
    )


class StorePipeline:
    """Natural-language to SQLite query & chart generation pipeline."""

    def __init__(
        self,
        db_path: Optional[str | Path] = None,
        model_type: str = "openai-oss",
    ):
        resolved_uri = (
            f"sqlite:///{DEFAULT_DB_PATH}"
            if db_path is None
            else (str(db_path) if str(db_path).startswith("sqlite:///") else f"sqlite:///{db_path}")
        )
        logger.info("Connecting StorePipeline to %s", resolved_uri)

        llm = get_llm(model_type)
        self.db = SQLDatabase.from_uri(resolved_uri)
        self.plan_prompt = ChatPromptTemplate.from_template(SYSTEM_STORE_PLAN_PROMPT)
        self.answer_prompt = ChatPromptTemplate.from_messages([
            ("system", SYSTEM_STORE_ANSWER_PROMPT),
            ("human", USER_STORE_ANSWER_PROMPT),
        ])
        self.plan_chain = self.plan_prompt | llm.with_structured_output(QueryPlan)
        self.answer_chain = self.answer_prompt | llm.with_structured_output(AnswerQuery)

    def query(self, question: str) -> Dict[str, Any]:
        plan: QueryPlan = self.plan_chain.invoke({
            "question": question,
            "schema": self.db.get_table_info(),
        })
        _validate_readonly_sql(plan.sql)

        with self.db._engine.connect() as conn:
            result = conn.execute(text(plan.sql))
            df = pd.DataFrame(result.fetchall(), columns=list(result.keys()))

        if not plan.need_chart or df.empty or len(df.columns) < 2:
            df_string = dataframe_to_markdown(df)
            res_ans = self.answer_chain.invoke({
                "context": df_string,
                "query": question,
            })
            return {
                "text": res_ans.answer,
                "is_image": False,
                "image": None,
                "sql": plan.sql,
            }

        image = plot_chart({
            "chart_type": plan.chart_type or "bar",
            "data": df.to_dict("records"),
            "x": plan.x or df.columns[0],
            "y": plan.y or df.columns[1],
            "title": plan.title,
        })
        return {
            "text": plan.title or "Biểu đồ thống kê kết quả",
            "is_image": True,
            "image": image,
            "sql": plan.sql,
        }