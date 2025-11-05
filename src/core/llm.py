from langchain_google_vertexai import ChatVertexAI
import sys
from config.config import *

# def get_llm():
#     return ChatVertexAI(
#         model="gemini-2.5-flash",
#         project=VERTEXAI_PROJECT_ID,
#         location=VERTEXAI_LOCATION,
#         api_key=VERTEXAI_API_KEY,
#     )

# if __name__ == "__main__":
#     llm = get_llm()
#     response = llm.invoke("Xin chào, bạn có hoạt động không?")
#     print(response)
