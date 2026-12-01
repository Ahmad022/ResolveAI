
import argparse

from pprint import pprint

from langchain_core.messages import (
    HumanMessage,
    AIMessage
)

from agent_context import AgentContext

from database import initialize_database

from hitl_agent import (
    open_hitl_agent,
    get_pending_review,
    resume_review
)

from memory import make_thread_config


def collect_decisions(pending):

    actions = pending["action_requests"]

    decisions = []

    print("\n" + "=" * 60)
    print("HUMAN APPROVAL REQUIRED")
    print("=" * 60)

    for index, action in enumerate(
        actions,
        start=1
    ):

        print(f"\nProposed action {index}")

        print("Tool:", action["name"])

        print("\nArguments:")
        pprint(action["args"])

        print("\nDescription:")
        print(action.get("description", ""))

        while True:

            choice = input(
                "\nReviewer decision "
                "[a=approve, r=reject, "
                "q=save and exit]: "
            ).strip().lower()

            if choice == "q":
                return None

            if choice == "a":

                decisions.append({
                    "type": "approve"
                })

                break

            if choice == "r":

                decisions.append({
                    "type": "reject",

                    "message": (
                        "The reviewer rejected "
                        "this action. Do not retry "
                        "it during this turn."
                    )
                })

                break

            print("Please enter a, r or q.")

    return decisions


def show_final_answer(messages):

    if not messages:
        return

    last = messages[-1]

    if (
        isinstance(last, AIMessage)
        and not last.tool_calls
        and not last.invalid_tool_calls
        and last.content
    ):

        print("\nResolveAI:")
        print(last.content)


def main():

    parser = argparse.ArgumentParser()

    parser.add_argument(
        "--customer",
        default="C-001"
    )

    parser.add_argument(
        "--session",
        default="approval-demo"
    )

    args = parser.parse_args()

    initialize_database()

    config = make_thread_config(
        customer_id=args.customer,
        session_id=args.session
    )

    context = AgentContext(
        response_style="balanced"
    )

    print("=" * 60)
    print("RESOLVEAI - SUPERVISED AGENT")
    print("=" * 60)

    print("Customer:", args.customer)

    print(
        "Thread:",
        config["configurable"]["thread_id"]
    )

    print(
        "\nType /exit to close the application."
    )

    with open_hitl_agent(
        args.customer
    ) as agent:

        while True:

            try:

                # Check for pending approval before
                # accepting a new customer message.

                pending = get_pending_review(
                    agent,
                    config
                )

                if pending is not None:

                    decisions = collect_decisions(
                        pending
                    )

                    if decisions is None:

                        print(
                            "Pending approval saved."
                        )

                        break

                    result = resume_review(
                        agent=agent,
                        config=config,
                        decisions=decisions,
                        context=context
                    )

                else:

                    snapshot = agent.get_state(
                        config
                    )

                    if snapshot.next:

                        print(
                            "Unfinished execution "
                            "without a review request. "
                            "Inspect the saved state "
                            "before continuing."
                        )

                        break

                    question = input(
                        "\nCustomer: "
                    ).strip()

                    if question == "/exit":

                        print("Session saved.")

                        break

                    if not question:
                        continue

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

                # Only show the final answer when
                # the agent is not awaiting review.

                if get_pending_review(
                    agent,
                    config
                ) is None:

                    show_final_answer(
                        result.get("messages", [])
                    )

            except Exception as error:

                print(
                    "\nExecution error:",
                    type(error).__name__
                )

                print(str(error))

                print(
                    "Stopping. Inspect the saved "
                    "state and database before retrying."
                )

                break


if __name__ == "__main__":
    main()
