
from pprint import pprint

from agent import build_agent, run_agent
from database import initialize_database


def main():

    initialize_database()

    print("=" * 60)
    print("ResolveAI - LangChain Agent")
    print("=" * 60)

    print("\nAvailable demo customers:")

    print("C-001: Ali Demo")
    print("C-002: Sara Demo")
    print("C-003: Ahmed Demo")

    customer_id = input(
        "\nSelect customer ID: "
    ).strip().upper()

    if customer_id not in {
        "C-001",
        "C-002",
        "C-003"
    }:

        print("Invalid customer ID.")

        return

    agent = build_agent(customer_id)

    print("\nLangChain agent initialised.")

    while True:

        user_input = input(
            "\nCustomer request: "
        ).strip()

        if user_input.lower() in {
            "exit",
            "quit"
        }:

            print("Session ended.")

            break

        if not user_input:
            continue

        result = run_agent(
            agent=agent,
            user_input=user_input
        )

        print("\n" + "=" * 60)
        print("AGENT EXECUTION TRACE")
        print("=" * 60)

        for index, event in enumerate(
            result["trace"],
            start=1
        ):

            print(
                f"\nTool {index}:",
                event["tool"]
            )

            print("Arguments:")
            pprint(event["arguments"])

            print("Observation:")
            print(event["result"])

        print("\n" + "=" * 60)
        print("FINAL RESPONSE")
        print("=" * 60)

        print(result["answer"])

        print("\nEXECUTION SUMMARY")

        print(
            "Completed:",
            result["completed"]
        )

        print(
            "Model calls:",
            result["model_calls"]
        )

        print(
            "Tool calls:",
            len(result["trace"])
        )

        print(
            "Latency:",
            result["latency_seconds"],
            "seconds"
        )

        print("\nTOKEN USAGE")

        pprint(result["token_usage"])


if __name__ == "__main__":
    main()
