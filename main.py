from langchain_community.utilities import SQLDatabase
from langchain_experimental.sql import SQLDatabaseChain

db = SQLDatabase.from_uri(
    "mysql+mysqlconnector://root:123456@localhost:3306/datait3170"
)

from langchain.tools import tool
import matplotlib.pyplot as plt
import pandas as pd
import io
import numpy as np
import cv2
import json
import ast

@tool
def plot_chart_cv2(json_payload: str):
    """
    Vẽ biểu đồ bằng matplotlib → trả ảnh numpy (HIỂN THỊ BẰNG CV2).
    Input: json string dạng:
    {
        "data": [...],
        "x": "column_x",
        "y": "column_y",
        "title": "optional"
    }
    """
    try:
        print(json_payload)
        payload = json.loads(json_payload)
        # payload = ast.literal_eval(json_payload)
        print(payload)
        data = payload["data"]
        x = payload["x"]
        y = payload["y"]
        title = payload.get("title", "Biểu đồ")

        df = pd.DataFrame(data)

        plt.figure(figsize=(8,5))
        plt.plot(df[x], df[y])
        plt.title(title)
        plt.xlabel(x)
        plt.ylabel(y)

        buffer = io.BytesIO()
        plt.savefig(buffer, format="png")
        plt.close()
        buffer.seek(0)

        arr = np.frombuffer(buffer.getvalue(), dtype=np.uint8)
        img = cv2.imdecode(arr, cv2.IMREAD_COLOR)
        return img
    except Exception as e:
        print("INVALID JSON:", e)
        print("RAW:", json_payload)


from langchain.tools import Tool

plot_tool = Tool(
    name="plot_chart_cv2",
    func=plot_chart_cv2,
    description="Vẽ biểu đồ và trả về ảnh để hiển thị bằng OpenCV"
)


from langchain.agents import initialize_agent
from langchain_community.agent_toolkits.sql.base import create_sql_agent
from langchain.agents.agent_types import AgentType
from query.core import get_llm

llm = get_llm()

sql_agent = create_sql_agent(
    llm=llm,
    db=db,
    agent_type=AgentType.OPENAI_FUNCTIONS,
    verbose=True
)

agent = initialize_agent(
    tools=sql_agent.tools + [plot_tool],
    llm=llm,
    agent_type=AgentType.OPENAI_FUNCTIONS,
    verbose=True
)

response = agent.run("Vẽ Thống kê số lượt của từng khách sử dụng phòng khám")
print(response)

# import ast

# dict_str = '{"chart_type\": "bar", "title": "Thống kê số lượt sử dụng phòng khám của từng khách", "x_label": "Tên khách hàng", "y_label": "Số lượt khám", "data": [{"label": "Nguyễn Văn A", "value": 10}, {"label": "Trần Thị B", "value": 4}, {"label": "Lê Văn C", "value": 2}, {"label": "Nguyễn Văn C", "value": 1}]}'
# payload = ast.literal_eval(dict_str)

# print(payload)