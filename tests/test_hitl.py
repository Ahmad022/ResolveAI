
from contextlib import closing

import pytest

from langchain_core.messages import AIMessage

from langchain_core.language_models.fake_chat_models import (
    FakeMessagesListChatModel
)

from langgraph.checkpoint.memory import (
    InMemorySaver
)

import database

from agent_context import AgentContext

from hitl_agent import (
    build_hitl_agent,
    get_pending_review,
    resume_review
)

from memory import (
    make_thread_config,
    open_checkpointer
)


# Fake model that supports tool binding

class ToolCallingFakeModel(
    FakeMessagesListChatModel
):

    def bind_tools(
        self,
        tools,
        **kwargs
    ):

        return self


@pytest.fixture(autouse=True)
def isolated_database(
    tmp_path,
    monkeypatch
):

    monkeypatch.setattr(
        database,
        "DATABASE_PATH",
        tmp_path / "test_hitl.db"
    )

    database.initialize_database()


def resolution_count():

    with closing(
        database.get_connection()
    ) as conn:

        return conn.execute(
            """
            SELECT COUNT(*)
            FROM resolution_requests
            """
        ).fetchone()[0]


def ticket_count():

    with closing(
        database.get_connection()
    ) as conn:

        return conn.execute(
            """
            SELECT COUNT(*)
            FROM support_tickets
            """
        ).fetchone()[0]


def resolution_model():

    return ToolCallingFakeModel(

        responses=[

            AIMessage(
                content="",

                tool_calls=[
                    {
                        "name":
                            "create_resolution_request",

                        "args": {
                            "order_id": "ORD-1001",
                            "product_id": "P-101",
                            "reason": "damaged",
                            "action": "replacement"
                        },

                        "id": "call_resolution_001",

                        "type": "tool_call"
                    }
                ]
            ),

            AIMessage(
                content="Investigation finished."
            )
        ]
    )


def start_request(agent, config):

    return agent.invoke(
        {
            "messages": [
                {
                    "role": "user",

                    "content": (
                        "Register a replacement "
                        "request for ORD-1001."
                    )
                }
            ]
        },

        config=config,

        context=AgentContext()
    )


def test_interrupt_before_write():

    agent = build_hitl_agent(
        "C-001",
        checkpointer=InMemorySaver(),
        model=resolution_model()
    )

    config = make_thread_config(
        "C-001",
        "interrupt-test"
    )

    start_request(agent, config)

    pending = get_pending_review(
        agent,
        config
    )

    assert pending is not None

    assert (
        pending["action_requests"][0]["name"]
        == "create_resolution_request"
    )

    assert resolution_count() == 0


def test_approved_write():

    agent = build_hitl_agent(
        "C-001",
        checkpointer=InMemorySaver(),
        model=resolution_model()
    )

    config = make_thread_config(
        "C-001",
        "approve-test"
    )

    start_request(agent, config)

    assert resolution_count() == 0

    resume_review(
        agent,
        config,
        [{"type": "approve"}],
        AgentContext()
    )

    assert resolution_count() == 1

    assert get_pending_review(
        agent,
        config
    ) is None

    with closing(
        database.get_connection()
    ) as conn:

        status = conn.execute(
            """
            SELECT status
            FROM resolution_requests
            """
        ).fetchone()[0]

        assert status == "pending"


def test_rejected_write():

    agent = build_hitl_agent(
        "C-001",
        checkpointer=InMemorySaver(),
        model=resolution_model()
    )

    config = make_thread_config(
        "C-001",
        "reject-test"
    )

    start_request(agent, config)

    resume_review(
        agent,
        config,

        [
            {
                "type": "reject",
                "message": "Do not execute."
            }
        ],

        AgentContext()
    )

    assert resolution_count() == 0

    assert get_pending_review(
        agent,
        config
    ) is None


def test_invalid_review_decision():

    agent = build_hitl_agent(
        "C-001",
        checkpointer=InMemorySaver(),
        model=resolution_model()
    )

    config = make_thread_config(
        "C-001",
        "invalid-test"
    )

    start_request(agent, config)

    with pytest.raises(ValueError):

        resume_review(
            agent,
            config,
            [{"type": "edit"}],
            AgentContext()
        )

    assert resolution_count() == 0

    assert get_pending_review(
        agent,
        config
    ) is not None


def test_read_tool_without_approval():

    model = ToolCallingFakeModel(

        responses=[

            AIMessage(
                content="",

                tool_calls=[
                    {
                        "name": "check_inventory",

                        "args": {
                            "product_id": "P-101"
                        },

                        "id": "call_read_001",

                        "type": "tool_call"
                    }
                ]
            ),

            AIMessage(
                content="Inventory checked."
            )
        ]
    )

    agent = build_hitl_agent(
        "C-001",
        checkpointer=InMemorySaver(),
        model=model
    )

    config = make_thread_config(
        "C-001",
        "read-test"
    )

    result = agent.invoke(
        {
            "messages": [
                {
                    "role": "user",
                    "content": "Check laptop stock."
                }
            ]
        },

        config=config,

        context=AgentContext()
    )

    assert get_pending_review(
        agent,
        config
    ) is None

    assert (
        result["messages"][-1].content
        == "Inventory checked."
    )

    assert resolution_count() == 0

    assert ticket_count() == 2


def test_approval_after_reopening(tmp_path):

    db_path = tmp_path / "approval_memory.db"

    config = make_thread_config(
        "C-001",
        "restart-test"
    )

    # First graph execution

    with open_checkpointer(db_path) as memory:

        agent = build_hitl_agent(
            "C-001",
            checkpointer=memory,
            model=resolution_model()
        )

        start_request(agent, config)

        assert get_pending_review(
            agent,
            config
        ) is not None

        assert resolution_count() == 0

    # Connection has closed.
    # Reconstruct agent with saved checkpoints.

    with open_checkpointer(db_path) as memory:

        model = ToolCallingFakeModel(
            responses=[
                AIMessage(
                    content="Request processed."
                )
            ]
        )

        agent = build_hitl_agent(
            "C-001",
            checkpointer=memory,
            model=model
        )

        assert get_pending_review(
            agent,
            config
        ) is not None

        resume_review(
            agent,
            config,
            [{"type": "approve"}],
            AgentContext()
        )

        assert resolution_count() == 1


def test_approval_cannot_bypass_ownership():

    # The proposed order belongs to C-001.
    # This agent belongs to C-002.

    agent = build_hitl_agent(
        "C-002",
        checkpointer=InMemorySaver(),
        model=resolution_model()
    )

    config = make_thread_config(
        "C-002",
        "ownership-test"
    )

    start_request(agent, config)

    resume_review(
        agent,
        config,
        [{"type": "approve"}],
        AgentContext()
    )

    assert resolution_count() == 0
