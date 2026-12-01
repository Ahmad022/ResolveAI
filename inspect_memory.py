
import argparse

from memory import (
    make_thread_config,
    open_memory_agent
)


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
        args.customer,
        args.session
    )

    with open_memory_agent(
        args.customer
    ) as agent:

        snapshot = agent.get_state(config)

        print("=" * 60)
        print("RESOLVEAI CHECKPOINT INSPECTION")
        print("=" * 60)

        print("\nState keys:")

        print(
            list(snapshot.values.keys())
        )

        print("\nCurrent checkpoint configuration:")

        print(snapshot.config)

        print("\nNext nodes:")

        print(snapshot.next)

        print("\nCurrent message state:")

        for index, message in enumerate(
            snapshot.values.get("messages", []),
            start=1
        ):

            print(
                f"\n{index}.",
                type(message).__name__
            )

            message.pretty_print()

        print("\nCHECKPOINT HISTORY")

        for index, state in enumerate(
            agent.get_state_history(config),
            start=1
        ):

            checkpoint_id = (
                state.config
                .get("configurable", {})
                .get("checkpoint_id")
            )

            metadata = state.metadata or {}

            print(
                f"\nCheckpoint {index}"
            )

            print("ID:", checkpoint_id)

            print(
                "Created at:",
                state.created_at
            )

            print(
                "Step:",
                metadata.get("step")
            )

            print(
                "Next nodes:",
                state.next
            )

            print(
                "Messages:",
                len(
                    state.values.get(
                        "messages",
                        []
                    )
                )
            )


if __name__ == "__main__":
    main()
