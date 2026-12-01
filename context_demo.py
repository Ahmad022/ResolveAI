
from agent import build_agent

from agent_context import AgentContext

from database import initialize_database

from prompts import PROMPT_VERSION


def main():

    initialize_database()

    agent = build_agent("C-001")

    question = (
        "My laptop from order ORD-1001 "
        "arrived damaged. Am I eligible "
        "for a replacement, and is "
        "replacement stock available?"
    )

    print("=" * 60)
    print("RESOLVEAI RUNTIME CONTEXT DEMO")
    print("=" * 60)

    print("Prompt version:", PROMPT_VERSION)

    for style in [
        "concise",
        "balanced",
        "detailed"
    ]:

        print("\n" + "-" * 60)

        print("Response style:", style)

        result = agent.invoke(
            {
                "messages": [
                    {
                        "role": "user",
                        "content": question
                    }
                ]
            },

            config={
                "recursion_limit": 20
            },

            context=AgentContext(
                response_style=style
            )
        )

        answer = result["messages"][-1].content

        print("\nAgent response:")
        print(answer)


if __name__ == "__main__":
    main()
