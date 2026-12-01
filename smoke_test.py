
from langchain_core.messages import (
    SystemMessage,
    HumanMessage
)

from config import APP_NAME, GROQ_MODEL
from llm import get_llm


def main():

    print("=" * 50)
    print(f"{APP_NAME} - LLM Connectivity Test")
    print("=" * 50)

    print(f"Model: {GROQ_MODEL}")

    model = get_llm()

    messages = [
        SystemMessage(
            content=(
                "You are ResolveAI, a professional "
                "customer support assistant."
            )
        ),

        HumanMessage(
            content=(
                "Introduce yourself in two sentences "
                "and explain how you can help customers."
            )
        )
    ]

    response = model.invoke(messages)

    print("\nModel Response:")
    print(response.content)

    print("\nResponse Type:")
    print(type(response).__name__)

    print("\nToken Usage:")
    print(response.usage_metadata)

    print("\nLLM connectivity test successful.")


if __name__ == "__main__":
    main()
