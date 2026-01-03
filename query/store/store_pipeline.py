from query.core import get_llm
from pydantic import BaseModel
from typing import Optional
import io
import logging
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent.parent
DB_DIR = BASE_DIR / 'sqlite-db' / "database"
DB_PATH = DB_DIR / "drug-warehouse.db"

# Tạo thư mục database nếu chưa tồn tại
DB_DIR.mkdir(parents=True, exist_ok=True)

import pandas as pd
import numpy as np
import matplotlib.pyplot as plt

# Optional import for cv2, fallback to PIL if not available
try:
    import cv2
    HAS_CV2 = True
except ImportError:
    HAS_CV2 = False
    try:
        from PIL import Image
        HAS_PIL = True
    except ImportError:
        HAS_PIL = False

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

    # Decode image from buffer
    buf.seek(0)
    if HAS_CV2:
        # Use OpenCV if available
        return cv2.imdecode(
            np.frombuffer(buf.getvalue(), np.uint8),
            cv2.IMREAD_COLOR
        )
    elif HAS_PIL:
        # Use PIL as fallback
        img = Image.open(buf)
        return np.array(img)
    else:
        # Return raw bytes if neither is available
        return buf.getvalue()
    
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
    def __init__(self, db_path = None):
        if db_path is None:
            db_path = f"sqlite:///{DB_PATH}"
        
        llm = get_llm("openai-oss")
        plan_llm = llm.with_structured_output(QueryPlan)
        answer_llm = llm.with_structured_output(AnswerQuery)
        
        # Kiểm tra và tạo database nếu chưa tồn tại
        logger = logging.getLogger(__name__)
        if not DB_PATH.exists():
            logger.warning(f"Database chưa tồn tại tại: {DB_PATH}")
            logger.warning("Đang tạo database trống. Vui lòng chạy script tạo schema:")
            logger.warning("  cd sqlite-db/src && python main.py")
            # Tạo database trống
            import sqlite3
            conn = sqlite3.connect(str(DB_PATH))
            conn.close()
            logger.info(f"Đã tạo database trống tại: {DB_PATH}")
        
        try:
            self.db = SQLDatabase.from_uri(db_path)
        except Exception as e:
            logger.error(f"Không thể kết nối database: {e}")
            logger.error(f"Đường dẫn database: {db_path}")
            raise
        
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