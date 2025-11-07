import os
from dotenv import load_dotenv
from langchain_google_genai import ChatGoogleGenerativeAI
# from langchain_community.memory import ConversationSummaryBufferMemory


load_dotenv()

def get_llm(temperature: float = 0.3):
    return ChatGoogleGenerativeAI(
        model="gemini-2.5-flash",
        temperature=temperature,
        google_api_key=os.getenv("GOOGLE_API_KEY"),
    )

def get_memory():
    # llm = get_llm()
    # memory = ConversationSummaryBufferMemory(
    #     llm=llm,
    #     max_token_limit=1000,  # hoặc giới hạn theo token
    #     memory_key="chat_history",
    #     return_messages=True
    # )
    # return memory
    pass

if __name__ == "__main__":
    # Test the LLM setup
    llm = get_llm()
    response = llm.invoke("Xin chào, bạn có hoạt động không?")
    print(response)
