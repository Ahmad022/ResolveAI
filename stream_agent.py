
from pprint import pprint

from langchain_core.messages import (
    AIMessage,
    ToolMessage
)

from langgraph.errors import GraphRecursionError

from agent import build_agent
from database import initialize_database


def main():

    initialize_database()

    agent = build_agent("C-001")

    user_input = (
        "My headphones from order ORD-1004 "
        "arrived damaged. Check replacement "
        "eligibility and availability. "
        "If replacement is unavailable, "
        "investigate a refund."
    )

    print("=" * 60)
    print("RESOLVEAI - LIVE AGENT EXECUTION")
    print("=" * 60)

    print("\nCustomer request:")
    print(user_input)

    try:

        for update in agent.stream(
            {
                "messages": [
                    {
                        "role": "user",
                        "content": user_input
                    }
                ]
            },

            config={
                "recursion_limit": 20
            },

            stream_mode="updates"
        ):

            for node_name, data in update.items():

                print("\n" + "-" * 50)

                print("Graph node:", node_name)

                if not isinstance(data, dict):
                    continue

                for message in data.get(
                    "messages",
                    []
                ):

                    if isinstance(
                        message,
                        AIMessage
                    ):

                        if message.tool_calls:

                            print("Requested tools:")

                            for call in message.tool_calls:

                                print(
                                    "Tool:",
                                    call["name"]
                                )

                                print("Arguments:")

                                pprint(call["args"])

                        elif message.content:

                            print("Model response:")

                            print(message.content)

                    elif isinstance(
                        message,
                        ToolMessage
                    ):

                        print(
                            "Executed tool:",
                            message.name
                        )

                        print("Observation:")

                        print(message.content)

    except GraphRecursionError:

        print(
            "Agent execution limit reached."
        )


if __name__ == "__main__":
    main()
