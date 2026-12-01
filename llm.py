
from langchain_groq import ChatGroq

from config import (
    GROQ_API_KEY,
    GROQ_MODEL,
    validate_config
)


def get_llm():
    """Create and return the application's chat model."""

    validate_config()

    model = ChatGroq(
        model=GROQ_MODEL,
        api_key=GROQ_API_KEY,
        temperature=0,
        timeout=30,
        max_retries=2
    )

    return model
