
import json

import pytest

from langchain_core.messages import (
    HumanMessage,
    AIMessage
)

import audit

from guardrails import (
    validate_customer_input,
    count_current_turn_model_calls,
    get_budget_violation,
    MAX_INPUT_CHARACTERS,
    MAX_MODEL_CALLS_PER_TURN,
    MAX_HISTORY_MESSAGES
)

from agent_service import (
    make_review_id,
    validate_review_decisions
)


def test_valid_customer_input():

    assert validate_customer_input(
        "  Track my order.  "
    ) == "Track my order."


def test_empty_customer_input():

    with pytest.raises(ValueError):

        validate_customer_input("   ")


def test_oversized_customer_input():

    with pytest.raises(ValueError):

        validate_customer_input(
            "A" * (MAX_INPUT_CHARACTERS + 1)
        )


def test_current_turn_model_count():

    messages = [
        HumanMessage(content="First request"),
        AIMessage(content="First response"),

        HumanMessage(content="Second request"),

        AIMessage(content="Second response")
    ]

    assert (
        count_current_turn_model_calls(messages)
        == 1
    )


def test_model_execution_budget():

    messages = [
        HumanMessage(
            content="Investigate my request."
        )
    ]

    messages.extend(

        AIMessage(content="Model decision")

        for _ in range(
            MAX_MODEL_CALLS_PER_TURN
        )
    )

    assert get_budget_violation(
        messages
    ) is not None


def test_history_budget():

    messages = [

        HumanMessage(content="Previous message")

        for _ in range(MAX_HISTORY_MESSAGES)
    ]

    assert get_budget_violation(
        messages
    ) is not None


def test_review_identifier_changes():

    actions = [
        {
            "name": "create_support_ticket",

            "args": {
                "order_id": "ORD-1001",
                "issue": "Damaged laptop"
            }
        }
    ]

    first = make_review_id(
        "C-001:test",
        "checkpoint-1",
        actions
    )

    repeated = make_review_id(
        "C-001:test",
        "checkpoint-1",
        actions
    )

    different_checkpoint = make_review_id(
        "C-001:test",
        "checkpoint-2",
        actions
    )

    different_customer = make_review_id(
        "C-002:test",
        "checkpoint-1",
        actions
    )

    assert first == repeated

    assert first != different_checkpoint

    assert first != different_customer


def test_invalid_review_decisions():

    actions = [
        {"name": "create_support_ticket"}
    ]

    with pytest.raises(ValueError):

        validate_review_decisions(
            actions,
            [{"type": "edit"}]
        )

    with pytest.raises(ValueError):

        validate_review_decisions(
            actions,
            []
        )


def test_valid_review_decisions():

    actions = [
        {"name": "create_support_ticket"}
    ]

    decisions = validate_review_decisions(
        actions,
        [{"type": "approve"}]
    )

    assert decisions == [
        {"type": "approve"}
    ]

    rejected = validate_review_decisions(
        actions,
        [{"type": "reject"}]
    )

    assert rejected[0]["type"] == "reject"


def test_structured_audit_logging(
    tmp_path,
    monkeypatch
):

    log_path = tmp_path / "audit.jsonl"

    monkeypatch.setattr(
        audit,
        "AUDIT_PATH",
        log_path
    )

    audit.record_event(
        "review_submitted",
        "C-001",
        "C-001:test",

        decision_types=["approve"]
    )

    record = json.loads(
        log_path.read_text(
            encoding="utf-8"
        )
    )

    assert (
        record["event"]
        == "review_submitted"
    )

    assert record["customer_id"] == "C-001"

    assert record["metadata"][
        "decision_types"
    ] == ["approve"]
