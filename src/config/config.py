from dotenv import load_dotenv
import os

# Xác định đường dẫn đến file .env ở thư mục gốc của dự án
dotenv_path = os.path.join(os.path.dirname(__file__), "../../.env")
load_dotenv(dotenv_path)

# Đọc biến môi trường
VERTEXAI_API_KEY = os.getenv("VERTEXAI_API_KEY")
VERTEXAI_PROJECT_ID = os.getenv("VERTEXAI_PROJECT_ID")
VERTEXAI_LOCATION = os.getenv("VERTEXAI_LOCATION")

# Gán biến môi trường cho các thư viện khác nếu có
if VERTEXAI_API_KEY:
    os.environ["VERTEXAI_API_KEY"] = VERTEXAI_API_KEY
if VERTEXAI_PROJECT_ID:
    os.environ["VERTEXAI_PROJECT_ID"] = VERTEXAI_PROJECT_ID
if VERTEXAI_LOCATION:
    os.environ["VERTEXAI_LOCATION"] = VERTEXAI_LOCATION

print("Loaded environment from:", dotenv_path)
