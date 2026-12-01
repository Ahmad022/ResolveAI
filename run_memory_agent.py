
import argparse

from time import perf_counter

from langchain_core.messages import (
    HumanMessage,
    AIMessage,
    ToolMessage
)

from memory import (
    make_thread_config,
    open_memory_agent
)

from agent_context import AgentContext

from database import initialize_database


def show_history(messages):

    print("\nCONVERSATION HISTORY")

    for message in messages:

        if isinstance(message, HumanMessage):

            print("\nCustomer:")
            print(message.content)

        elif (
            isinstance(message, AIMessage)
            and not message.tool_calls
            and not message.invalid_tool_calls
            and message.content
        ):

            print("\nResolveAI:")
            print(message.content)


def main():

    parser = argparse.ArgumentParser()

    parser.add_argument(
        "--customer",
        default="C-001"
    )

    parser.add_argument(
        "--session",
        default="laptop-demo"
    )

    args = parser.parse_args()

    config = make_thread_config(
        customer_id=args.customer,
        session_id=args.session
    )

    initialize_database()

    context = AgentContext(
        response_style="balanced"
    )

    print("=" * 60)
    print("RESOLVEAI - PERSISTENT MEMORY AGENT")
    print("=" * 60)

    print("Customer:", args.customer)

    print(
        "Thread:",
        config["configurable"]["thread_id"]
    )

    print("\nCommands:")
    print("/history - Show previous conversation")
    print("/checkpoints - Count saved checkpoints")
    print("/exit - Close application")


    with open_memory_agent(
        args.customer
    ) as agent:

        snapshot = agent.get_state(config)

        messages = snapshot.values.get(
            "messages",
            []
        )

        print(
            "\nRestored messages:",
            len(messages)
        )

        if snapshot.next:

            print(
                "This thread has unfinished execution. "
                "Use a new session for now."
            )

            return


        while True:

            question = input(
                "\nCustomer: "
            ).strip()

            if question == "/exit":

                print("Conversation saved.")
                break

            if question == "/history":

                snapshot = agent.get_state(config)

                show_history(
                    snapshot.values.get(
                        "messages",
                        []
                    )
                )

                continue

            if question == "/checkpoints":

                count = sum(
                    1 for _ in
                    agent.get_state_history(config)
                )

                print("Saved checkpoints:", count)

                continue

            if not question:
                continue

            start = perf_counter()

            try:

                result = agent.invoke(
                    {
                        "messages": [
                            HumanMessage(
                                content=question
                            )
                        ]
                    },

                    config=config,

                    context=context
                )

            except Exception as error:

                print(
                    "Execution failed:",
                    type(error).__name__
                )

                print(
                    "Stopping to avoid adding messages "
                    "to an unfinished execution."
                )

                break

            messages = result["messages"]

            # Extract only the current conversation turn
            current_turn = []

            for message in reversed(messages):

                if isinstance(
                    message,
                    HumanMessage
                ):
                    break

                current_turn.append(message)

            current_turn.reverse()

            print("\nAGENT ACTIVITY")

            for message in current_turn:

                if isinstance(message, ToolMessage):

                    print(
                        "Executed tool:",
                        message.name
                    )

            last = messages[-1]

            print("\nResolveAI:")

            if (
                isinstance(last, AIMessage)
                and not last.tool_calls
                and not last.invalid_tool_calls
                and last.content
            ):

                print(last.content)

            else:

                print(
                    "No complete final answer returned."
                )

                break

            print("\nExecution statistics:")

            print(
                "Total stored messages:",
                len(messages)
            )

            print(
                "Current turn tool calls:",
                sum(
                    isinstance(m, ToolMessage)
                    for m in current_turn
                )
            )

            print(
                "Latency:",
                round(perf_counter() - start, 3),
                "seconds"
            )


if __name__ == "__main__":
    main()
