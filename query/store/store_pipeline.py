from query.core import get_llm
from pydantic import BaseModel
from typing import Optional
import io
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent.parent
DB_PATH = BASE_DIR / 'sqlite-db' / "database" / "drug-warehouse.db"

import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import cv2

from langchain_core.prompts import ChatPromptTemplate
from langchain_community.utilities import SQLDatabase
from langchain_core.tools import tool
from sqlalchemy import text
from ..prompt_templates import SYSTEM_STORE_PLAN_PROMPT, SYSTEM_STORE_ANSWER_PROMPT, USER_STORE_ANSWER_PROMPT
from ..core import AnswerQuery, QueryPlan


@tool
def plot_chart(payload: dict):
    """
    Vẽ biểu đồ từ dữ liệu SQL.

    payload:
      chart_type: line | bar | pie
      data: list[dict]
      x: cột trục x
      y: cột trục y
      title: tiêu đề (optional)
    """
    df = pd.DataFrame(payload["data"])
    plt.figure(figsize=(8, 5))

    if payload["chart_type"] == "line":
        plt.plot(df[payload["x"]], df[payload["y"]])
    elif payload["chart_type"] == "bar":
        plt.bar(df[payload["x"]], df[payload["y"]])
    elif payload["chart_type"] == "pie":
        plt.pie(
            df[payload["y"]],
            labels=df[payload["x"]],
            autopct="%1.1f%%"
        )

    plt.title(payload.get("title", "Biểu đồ"))
    plt.tight_layout()

    buf = io.BytesIO()
    plt.savefig(buf, format="png")
    plt.close()

    return cv2.imdecode(
        np.frombuffer(buf.getvalue(), np.uint8),
        cv2.IMREAD_COLOR
    )
    
def dataframe_to_markdown(
    df: pd.DataFrame,
    max_rows: int = 50
) -> str:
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
    def __init__(self, db_path = f"sqlite:///{DB_PATH}"):
        llm = get_llm("openai-oss")
        print(db_path)
        plan_llm = llm.with_structured_output(QueryPlan)
        answer_llm = llm.with_structured_output(AnswerQuery)
        self.db = SQLDatabase.from_uri(db_path)
        self._get_prompt()
        self.plan_chain = self.plan_prompt | plan_llm 
        self.answer_chain = self.answer_prompt | answer_llm
    
    def _get_prompt(self):
        self.plan_prompt = ChatPromptTemplate.from_template(SYSTEM_STORE_PLAN_PROMPT)
        self.answer_prompt = ChatPromptTemplate.from_messages([
            ("system", SYSTEM_STORE_ANSWER_PROMPT),
            ("human", USER_STORE_ANSWER_PROMPT),
        ])

    def query(self, query):
        plan: QueryPlan = self.plan_chain.invoke({
            "question": query,
            "schema": self.db.get_table_info()
        })
          
        with self.db._engine.connect() as conn:
            result = conn.execute(text(plan.sql))
            df = pd.DataFrame(result.fetchall(), columns=result.keys())
        
        if not plan.need_chart:
            df_string = dataframe_to_markdown(df)
            res_ans = self.answer_chain.invoke({
                'context' : df_string,
                'query' : query
            })
            return {
                'text': res_ans.answer,
                'is_image': False,
                'image': None
            }

        # 4. Có biểu đồ → vẽ
        image = plot_chart.invoke({
            "payload": {
                "chart_type": plan.chart_type,
                "data": df.to_dict("records"),
                "x": plan.x or df.columns[0],
                "y": plan.y or df.columns[1],
                "title": plan.title
            }
        })
        return {
            'text': "Hình ảnh kết quả",
            'is_image': True,
            'image': image
        }