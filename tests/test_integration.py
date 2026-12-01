
import json

from contextlib import closing
from pathlib import Path

import pytest

from langchain_core.messages import AIMessage

from langchain_core.language_models.fake_chat_models import (
    FakeMessagesListChatModel
)

from streamlit.testing.v1 import AppTest

import database
import audit
import hitl_agent

from dashboard_data import get_customer_workspace

from agent_service import (
    submit_request,
    submit_review,
    get_session_state
)


APP_PATH = (
    Path(__file__).resolve().parents[1] / "app.py"
)


# ============================================
# 1. FAKE TOOL-CALLING MODEL
# ============================================

class ToolCallingFakeModel(
    FakeMessagesListChatModel
):

    def bind_tools(self, tools, **kwargs):

        return self


def tool_request(name, args, call_id):

    return AIMessage(
        content="",

        tool_calls=[
            {
                "name": name,
                "args": args,
                "id": call_id,
                "type": "tool_call"
            }
        ]
    )


# ============================================
# 2. ISOLATED TEST ENVIRONMENT
# ============================================

@pytest.fixture
def environment(tmp_path, monkeypatch):

    monkeypatch.setattr(
        database,
        "DATABASE_PATH",
        tmp_path / "business.db"
    )

    monkeypatch.setattr(
        hitl_agent,
        "HITL_CHECKPOINT_PATH",
        tmp_path / "checkpoints.db"
    )

    monkeypatch.setattr(
        audit,
        "AUDIT_PATH",
        tmp_path / "audit.jsonl"
    )

    database.initialize_database()

    def configure_model(responses):

        model = ToolCallingFakeModel(
            responses=responses
        )

        monkeypatch.setattr(
            hitl_agent,
            "get_llm",
            lambda: model
        )

        return model

    return configure_model


def ticket_count():

    with closing(
        database.get_connection()
    ) as conn:

        return conn.execute(
            "SELECT COUNT(*) FROM support_tickets"
        ).fetchone()[0]


def ticket_model(environment):

    return environment([
        tool_request(
            "create_support_ticket",

            {
                "order_id": "ORD-1001",
                "issue": "Damaged laptop screen"
            },

            "call_ticket_001"
        ),

        AIMessage(
            content="The review has been processed."
        )
    ])


# ============================================
# 3. DASHBOARD DATA TEST
# ============================================

def test_dashboard_customer_isolation(environment):

    first = get_customer_workspace("C-001")

    second = get_customer_workspace("C-002")

    assert {
        row["order_id"]
        for row in first["orders"]
    } == {
        "ORD-1001",
        "ORD-1004"
    }

    assert {
        row["order_id"]
        for row in second["orders"]
    } == {
        "ORD-1002",
        "ORD-1005"
    }

    assert first["metrics"]["total_orders"] == 2

    assert second["metrics"]["total_orders"] == 2


# ============================================
# 4. SERVICE STREAMING TEST
# ============================================

def test_service_streaming(environment):

    environment([

        tool_request(
            "track_shipment",
            {"order_id": "ORD-1001"},
            "call_tracking_001"
        ),

        AIMessage(
            content="Your order has been delivered."
        )
    ])

    updates = []

    state = submit_request(
        "C-001",
        "stream-test",
        "Track order ORD-1001.",
        on_update=updates.append
    )

    assert state["pending_review"] is None

    assert not state["unfinished"]

    assert state["total_tool_calls"] == 1

    assert state["activity"][0]["tool"] == (
        "track_shipment"
    )

    observation = json.loads(
        state["activity"][0]["result"]
    )

    assert observation["status"] == "delivered"

    assert any(
        "track_shipment" in update
        for update in updates
    )


# ============================================
# 5. APPROVAL AND DUPLICATE REVIEW TEST
# ============================================

def test_service_approval_and_replay(environment):

    ticket_model(environment)

    before = ticket_count()

    state = submit_request(
        "C-001",
        "approval-test",
        "Create a ticket for my damaged laptop."
    )

    assert state["pending_review"] is not None

    assert ticket_count() == before

    review_id = state["review_id"]

    assert review_id is not None

    result = submit_review(
        "C-001",
        "approval-test",
        review_id,
        [{"type": "approve"}]
    )

    assert result["pending_review"] is None

    assert ticket_count() == before + 1

    # Replaying the same review must fail.

    with pytest.raises(RuntimeError):

        submit_review(
            "C-001",
            "approval-test",
            review_id,
            [{"type": "approve"}]
        )

    assert ticket_count() == before + 1


# ============================================
# 6. REJECTION TEST
# ============================================

def test_service_rejection(environment):

    ticket_model(environment)

    before = ticket_count()

    state = submit_request(
        "C-001",
        "rejection-test",
        "Create a support ticket."
    )

    result = submit_review(
        "C-001",
        "rejection-test",
        state["review_id"],
        [{"type": "reject"}]
    )

    assert result["pending_review"] is None

    assert ticket_count() == before


# ============================================
# 7. STALE APPROVAL TEST
# ============================================

def test_service_stale_review(environment):

    ticket_model(environment)

    before = ticket_count()

    submit_request(
        "C-001",
        "stale-review",
        "Create a support ticket."
    )

    with pytest.raises(
        ValueError,
        match="Stale or mismatched"
    ):

        submit_review(
            "C-001",
            "stale-review",
            "invalid-review-id",
            [{"type": "approve"}]
        )

    state = get_session_state(
        "C-001",
        "stale-review"
    )

    assert state["pending_review"] is not None

    assert ticket_count() == before


# ============================================
# 8. BLOCK INPUT DURING APPROVAL
# ============================================

def test_service_blocks_pending_input(environment):

    ticket_model(environment)

    submit_request(
        "C-001",
        "pending-test",
        "Create a support ticket."
    )

    with pytest.raises(
        RuntimeError,
        match="Resolve the pending approval"
    ):

        submit_request(
            "C-001",
            "pending-test",
            "Create another ticket."
        )


# ============================================
# 9. SESSION PERSISTENCE AND ISOLATION
# ============================================

def test_service_session_persistence(environment):

    environment([
        AIMessage(
            content="Conversation recorded."
        )
    ])

    submit_request(
        "C-001",
        "persistent-test",
        "Remember my laptop order ORD-1001."
    )

    # A new service call opens a new connection.

    restored = get_session_state(
        "C-001",
        "persistent-test"
    )

    assert len(restored["history"]) == 2

    assert "ORD-1001" in (
        restored["history"][0]["content"]
    )

    different_customer = get_session_state(
        "C-002",
        "persistent-test"
    )

    different_session = get_session_state(
        "C-001",
        "another-session"
    )

    assert different_customer["history"] == []

    assert different_session["history"] == []


# ============================================
# 10. STREAMLIT APPLICATION STARTUP
# ============================================

def test_streamlit_startup(environment):

    environment([
        AIMessage(content="Ready.")
    ])

    app = AppTest.from_file(
        APP_PATH,
        default_timeout=30
    ).run()

    assert not app.exception

    assert not app.error

    assert len(app.tabs) == 4

    metrics = {
        metric.label: metric.value
        for metric in app.metric
    }

    assert metrics["Total orders"] == "2"

    assert metrics["Pending resolutions"] == "0"


# ============================================
# 11. STREAMLIT CHAT INTERACTION
# ============================================

def test_streamlit_chat(environment):

    environment([
        AIMessage(
            content="Welcome to ResolveAI."
        )
    ])

    app = AppTest.from_file(
        APP_PATH,
        default_timeout=30
    ).run()

    app.chat_input[0].set_value(
        "Hello ResolveAI."
    ).run()

    assert not app.exception

    assert not app.error

    state = get_session_state(
        "C-001",
        "main"
    )

    assert state["history"][-1]["content"] == (
        "Welcome to ResolveAI."
    )


# ============================================
# 12. STREAMLIT APPROVAL INTERACTION
# ============================================

def test_streamlit_approval(environment):

    ticket_model(environment)

    before = ticket_count()

    app = AppTest.from_file(
        APP_PATH,
        default_timeout=30
    ).run()

    app.chat_input[0].set_value(
        "Create a ticket for my damaged laptop."
    ).run()

    assert not app.exception

    assert not app.error

    assert ticket_count() == before

    state = get_session_state(
        "C-001",
        "main"
    )

    assert state["pending_review"] is not None

    app.radio[0].set_value("Approve")

    submit_button = next(
        button
        for button in app.button
        if button.label == "Submit review"
    )

    submit_button.click().run()

    assert not app.exception

    assert not app.error

    assert ticket_count() == before + 1

    final_state = get_session_state(
        "C-001",
        "main"
    )

    assert final_state["pending_review"] is None
