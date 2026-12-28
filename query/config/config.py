"""Centralized configuration and environment loading for medChatbot."""

from pathlib import Path
import os
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent.parent
ENV_PATH = BASE_DIR / ".env"
DEFAULT_DB_PATH = BASE_DIR / "sqlite-db" / "database" / "drug-warehouse.db"


def load_env() -> None:
    """Load environment variables from the project root .env file if present."""
    if ENV_PATH.exists():
        load_dotenv(dotenv_path=ENV_PATH)
    else:
        load_dotenv()


load_env()


def get_env(key: str, default: str | None = None, required: bool = False) -> str | None:
    """Read an environment variable with optional requirement check."""
    value = os.getenv(key, default)
    if required and not value:
        raise ValueError(
            f"Biến môi trường '{key}' chưa được cấu hình. "
            f"Vui lòng tạo file .env từ .env.example tại {BASE_DIR}"
        )
    return value
