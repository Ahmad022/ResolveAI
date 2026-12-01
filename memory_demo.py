
from langgraph.checkpoint.memory import InMemorySaver

from agent import build_agent
from agent_context import AgentContext
from database import initialize_database


def main():

    initialize_database()

    # Create an in-memory checkpointer
    memory = InMemorySaver()

    # Create a memory-enabled agent
    agent = build_agent(
        customer_id="C-001",
        checkpointer=memory
    )

    # Define conversation configuration
    config = {
        "configurable": {
            "thread_id": "C-001:memory-demo"
        },
        "recursion_limit": 20
    }

    context = AgentContext(
        response_style="balanced"
    )

    questions = [
        (
            "My laptop from order ORD-1001 "
            "arrived damaged. Check whether "
            "I qualify for a replacement."
        ),
        "How much refund can I get instead?",
        "What was my original order ID?"
    ]

    for index, question in enumerate(
        questions,
        start=1
    ):

        print("\n" + "=" * 60)
        print(f"CONVERSATION TURN {index}")
        print("=" * 60)

        print("\nCustomer:")
        print(question)

        result = agent.invoke(
            {
                "messages": [
                    {
                        "role": "user",
                        "content": question
                    }
                ]
            },
            config=config,
            context=context
        )

        print("\nResolveAI:")
        print(result["messages"][-1].content)

        print(
            "\nTotal messages in state:",
            len(result["messages"])
        )


if __name__ == "__main__":
    main()
