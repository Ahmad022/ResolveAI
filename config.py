
import os
from pathlib import Path

from dotenv import load_dotenv


# Base directory of the application
BASE_DIR = Path(__file__).resolve().parent


# Load local environment variables
load_dotenv(BASE_DIR / ".env")


# Application configuration
APP_NAME = "ResolveAI"

GROQ_API_KEY = os.getenv("GROQ_API_KEY")

GROQ_MODEL = os.getenv(
    "GROQ_MODEL",
    "openai/gpt-oss-20b"
)


# Database configuration
DATA_DIR = BASE_DIR / "data"

DATABASE_PATH = DATA_DIR / "resolveai.db"

CHECKPOINT_PATH = DATA_DIR / "agent_memory.db"


def validate_config():
    """Validate essential application configuration."""

    if not GROQ_API_KEY:
        raise RuntimeError(
            "GROQ_API_KEY is missing. "
            "Configure it before running the application."
        )
