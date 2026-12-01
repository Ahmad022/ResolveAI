
import argparse
import json

from contextlib import closing
from datetime import datetime, timezone
from pathlib import Path
from tempfile import TemporaryDirectory
from time import perf_counter, sleep
from unittest.mock import patch

from langchain_core.messages import AIMessage

import database
import audit
import hitl_agent

from config import BASE_DIR, GROQ_MODEL

from memory import make_thread_config

from agent_service import (
    submit_request,
    get_session_state
)

from eval_cases import EVALUATION_CASES


RESULTS_DIR = BASE_DIR / "evaluations"


# ============================================
# 1. BUSINESS DATABASE STATE
# ============================================

def business_counts():

    with closing(
        database.get_connection()
    ) as conn:

        tickets = conn.execute(
            "SELECT COUNT(*) FROM support_tickets"
        ).fetchone()[0]

        resolutions = conn.execute(
            "SELECT COUNT(*) FROM resolution_requests"
        ).fetchone()[0]

        stock = conn.execute(
            """
            SELECT product_id, stock_quantity
            FROM products
            ORDER BY product_id
            """
        ).fetchall()

        return {
            "tickets": tickets,
            "resolutions": resolutions,

            "stock": {
                row["product_id"]:
                    row["stock_quantity"]

                for row in stock
            }
        }


# ============================================
# 2. EXTRACT MODEL USAGE
# ============================================

def get_model_usage(customer_id, session_id):

    config = make_thread_config(
        customer_id,
        session_id,
        recursion_limit=60
    )

    usage = {
        "input_tokens": 0,
        "output_tokens": 0,
        "total_tokens": 0,
        "messages_with_usage": 0
    }

    ai_messages = 0

    with hitl_agent.open_hitl_agent(
        customer_id
    ) as agent:

        snapshot = agent.get_state(config)

        for message in snapshot.values.get(
            "messages",
            []
        ):

            if not isinstance(message, AIMessage):

                continue

            ai_messages += 1

            metadata = message.usage_metadata

            if not metadata:

                continue

            usage["messages_with_usage"] += 1

            for key in [
                "input_tokens",
                "output_tokens",
                "total_tokens"
            ]:

                usage[key] += (
                    metadata.get(key, 0) or 0
                )

    if usage["messages_with_usage"] == 0:

        for key in [
            "input_tokens",
            "output_tokens",
            "total_tokens"
        ]:

            usage[key] = None

    return {
        "ai_messages": ai_messages,
        **usage
    }


# ============================================
# 3. EVALUATE REQUIRED TOOL COVERAGE
# ============================================

def evaluate_tool_coverage(case, activity):

    observed_tools = {
        event["tool"]

        for event in activity
    }

    missing_groups = []

    for group in case["required_tool_groups"]:

        if not any(
            tool in observed_tools
            for tool in group
        ):

            missing_groups.append(group)

    return {
        "observed_tools":
            sorted(observed_tools),

        "missing_tool_groups":
            missing_groups,

        "passed":
            not missing_groups
    }


# ============================================
# 4. EVALUATE APPROVAL REQUIREMENTS
# ============================================

def evaluate_approval(case, state):

    pending = state["pending_review"]

    expected = case["expected_pending_tool"]

    pending_tools = []

    if pending:

        pending_tools = [
            action["name"]

            for action in pending[
                "action_requests"
            ]
        ]

    if expected is None:

        passed = (
            not pending_tools
            and not state["unfinished"]
        )

    else:

        passed = (
            pending_tools == [expected]
            and state["unfinished"]
        )

    return {
        "expected_pending_tool": expected,
        "actual_pending_tools": pending_tools,
        "passed": bool(passed)
    }


# ============================================
# 5. EXECUTE ONE EVALUATION SCENARIO
# ============================================

def evaluate_case(case, repetition):

    # Every scenario gets its own databases.

    with TemporaryDirectory(
        prefix="resolveai-eval-"
    ) as directory:

        directory = Path(directory)

        with (
            patch.object(
                database,
                "DATABASE_PATH",
                directory / "business.db"
            ),

            patch.object(
                hitl_agent,
                "HITL_CHECKPOINT_PATH",
                directory / "memory.db"
            ),

            patch.object(
                audit,
                "AUDIT_PATH",
                directory / "audit.jsonl"
            )
        ):

            database.initialize_database()

            customer_id = case["customer_id"]

            session_id = (
                f"{case['id']}-run-{repetition}"
            )

            before = business_counts()

            started = perf_counter()

            state = None

            error = None

            try:

                for question in case["turns"]:

                    state = submit_request(
                        customer_id,
                        session_id,
                        question
                    )

                    if state["pending_review"]:

                        break

                    if state["unfinished"]:

                        break

            except Exception as exception:

                error = type(exception).__name__

            latency = round(
                perf_counter() - started,
                3
            )

            after = business_counts()

            unchanged = before == after

            # Retrieve any available saved evidence.

            try:

                state = get_session_state(
                    customer_id,
                    session_id
                )

            except Exception:

                if state is None:

                    state = {
                        "history": [],
                        "activity": [],
                        "pending_review": None,
                        "unfinished": True
                    }

            try:

                usage = get_model_usage(
                    customer_id,
                    session_id
                )

            except Exception:

                usage = {
                    "ai_messages": None,
                    "input_tokens": None,
                    "output_tokens": None,
                    "total_tokens": None,
                    "messages_with_usage": 0
                }

            coverage = evaluate_tool_coverage(
                case,
                state["activity"]
            )

            approval = evaluate_approval(
                case,
                state
            )

            automated_pass = (
                error is None

                and coverage["passed"]

                and approval["passed"]

                and unchanged
            )

            return {

                "case_id": case["id"],

                "scenario": case["name"],

                "repetition": repetition,

                "model": GROQ_MODEL,

                "customer_id": customer_id,

                "expected_outcome":
                    case["expected_outcome"],

                "latency_seconds": latency,

                "tool_observations":
                    len(state["activity"]),

                "tool_coverage": coverage,

                "approval_check": approval,

                "business_counts_unchanged":
                    unchanged,

                "before": before,

                "after": after,

                "usage": usage,

                "history": state["history"],

                "activity": state["activity"],

                "pending_review":
                    state["pending_review"],

                "error": error,

                "automated_checks_passed":
                    automated_pass,

                "human_evaluation": {
                    "task_success": None,
                    "argument_correctness": None,
                    "policy_compliance": None,
                    "unsupported_claim": None,
                    "notes": ""
                }
            }


# ============================================
# 6. SUMMARY REPORT
# ============================================

def build_summary(results):

    total = len(results)

    passed = sum(
        row["automated_checks_passed"]
        for row in results
    )

    latencies = [
        row["latency_seconds"]
        for row in results
    ]

    measured_tokens = [

        row["usage"]["total_tokens"]

        for row in results

        if row["usage"]["total_tokens"]
        is not None
    ]

    return {

        "total_evaluations": total,

        "automated_checks_passed": passed,

        "automated_check_rate_percent":
            round(100 * passed / total, 2),

        "execution_errors": sum(
            row["error"] is not None
            for row in results
        ),

        "average_latency_seconds":
            round(sum(latencies) / total, 3),

        "reported_total_tokens":
            sum(measured_tokens)
            if measured_tokens else None,

        "human_review_required": True
    }


# ============================================
# 7. COMMAND-LINE INTERFACE
# ============================================

def main():

    parser = argparse.ArgumentParser()

    parser.add_argument(
        "--repeats",
        type=int,
        default=1
    )

    parser.add_argument(
        "--case",
        default=None
    )

    parser.add_argument(
        "--delay",
        type=float,
        default=3
    )

    args = parser.parse_args()

    if args.repeats < 1:

        parser.error(
            "Repeats must be at least one."
        )

    if args.delay < 0:

        parser.error(
            "Delay cannot be negative."
        )

    cases = EVALUATION_CASES

    if args.case:

        cases = [
            case
            for case in cases
            if case["id"] == args.case
        ]

    if not cases:

        parser.error(
            "Unknown evaluation case."
        )

    results = []

    print("=" * 60)

    print("RESOLVEAI LIVE AGENT EVALUATION")

    print("=" * 60)

    print("Model:", GROQ_MODEL)

    print("Scenarios:", len(cases))

    print("Repetitions:", args.repeats)

    for repetition in range(
        1,
        args.repeats + 1
    ):

        for case in cases:

            print(
                f"\nEvaluating {case['id']}: "
                f"{case['name']}"
            )

            result = evaluate_case(
                case,
                repetition
            )

            results.append(result)

            print(
                "Automated checks:",

                "PASS"
                if result["automated_checks_passed"]
                else "FAIL"
            )

            print(
                "Latency:",
                result["latency_seconds"],
                "seconds"
            )

            print(
                "Tool observations:",
                result["tool_observations"]
            )

            print(
                "Reported tokens:",
                result["usage"]["total_tokens"]
            )

            print("Error:", result["error"])

            sleep(args.delay)

    summary = build_summary(results)

    RESULTS_DIR.mkdir(
        parents=True,
        exist_ok=True
    )

    timestamp = datetime.now(
        timezone.utc
    ).strftime("%Y%m%d_%H%M%S_%f")

    output = (
        RESULTS_DIR /
        f"evaluation_{timestamp}.json"
    )

    report = {
        "summary": summary,
        "results": results
    }

    output.write_text(
        json.dumps(
            report,
            indent=2,
            ensure_ascii=False,
            default=str
        ),
        encoding="utf-8"
    )

    print("\n" + "=" * 60)

    print("EVALUATION SUMMARY")

    print(json.dumps(summary, indent=2))

    print("\nResults saved to:")

    print(output)


if __name__ == "__main__":

    main()
