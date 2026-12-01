
from pprint import pprint

from manual_agent import ManualAgent
from database import initialize_database


def main():

    initialize_database()

    print("=" * 60)
    print("ResolveAI - Manual Agent")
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

        print("Invalid demo customer ID.")

        return


    agent = ManualAgent(
        customer_id=customer_id,
        max_iterations=8
    )


    while True:

        user_input = input(
            "\nCustomer request: "
        ).strip()

        if user_input.lower() in {
            "exit",
            "quit"
        }:

            print("ResolveAI session ended.")

            break

        if not user_input:
            continue


        result = agent.run(user_input)


        print("\n" + "=" * 60)
        print("FINAL RESPONSE")
        print("=" * 60)

        print(result["answer"])


        print("\nEXECUTION SUMMARY")

        print(
            "Model completed:",
            result["completed"]
        )

        print(
            "Iterations:",
            result["iterations"]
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
