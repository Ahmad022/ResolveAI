
import pytest

from langchain_core.messages import (
    HumanMessage,
    AIMessage
)

from langgraph.graph import (
    StateGraph,
    MessagesState,
    START,
    END
)

from langgraph.checkpoint.memory import (
    InMemorySaver
)

from memory import (
    make_thread_config,
    open_checkpointer
)


def build_test_graph(checkpointer):

    def respond(state: MessagesState):

        human_count = sum(
            isinstance(message, HumanMessage)
            for message in state["messages"]
        )

        return {
            "messages": [
                AIMessage(
                    content=f"Turn {human_count}"
                )
            ]
        }

    graph = StateGraph(MessagesState)

    graph.add_node("respond", respond)

    graph.add_edge(START, "respond")

    graph.add_edge("respond", END)

    return graph.compile(
        checkpointer=checkpointer
    )


def send(graph, config, text):

    return graph.invoke(
        {
            "messages": [
                HumanMessage(content=text)
            ]
        },
        config=config
    )


def test_thread_configuration():

    config = make_thread_config(
        "C-001",
        "session-1"
    )

    assert (
        config["configurable"]["thread_id"]
        == "C-001:session-1"
    )


def test_invalid_customer():

    with pytest.raises(ValueError):

        make_thread_config(
            "UNKNOWN",
            "session-1"
        )


def test_invalid_session():

    with pytest.raises(ValueError):

        make_thread_config(
            "C-001",
            "../invalid"
        )


def test_in_memory_history():

    graph = build_test_graph(
        InMemorySaver()
    )

    config = make_thread_config(
        "C-001",
        "test"
    )

    first = send(
        graph,
        config,
        "First message"
    )

    second = send(
        graph,
        config,
        "Second message"
    )

    assert len(first["messages"]) == 2

    assert len(second["messages"]) == 4

    assert (
        second["messages"][-1].content
        == "Turn 2"
    )


def test_sqlite_persistence(tmp_path):

    db_path = tmp_path / "memory.db"

    config = make_thread_config(
        "C-001",
        "persistent"
    )

    # Open first connection
    with open_checkpointer(db_path) as memory:

        graph = build_test_graph(memory)

        send(
            graph,
            config,
            "Remember this message"
        )

    # First connection has now closed
    assert db_path.exists()

    # Open a completely new connection
    with open_checkpointer(db_path) as memory:

        graph = build_test_graph(memory)

        snapshot = graph.get_state(config)

        messages = snapshot.values["messages"]

        assert (
            messages[0].content
            == "Remember this message"
        )

        result = send(
            graph,
            config,
            "Second message"
        )

        assert len(result["messages"]) == 4


def test_customer_isolation(tmp_path):

    db_path = tmp_path / "memory.db"

    customer_one = make_thread_config(
        "C-001",
        "shared-name"
    )

    customer_two = make_thread_config(
        "C-002",
        "shared-name"
    )

    with open_checkpointer(db_path) as memory:

        graph = build_test_graph(memory)

        send(
            graph,
            customer_one,
            "Customer one's conversation"
        )

        snapshot = graph.get_state(
            customer_two
        )

        assert not snapshot.values.get(
            "messages",
            []
        )


def test_session_isolation(tmp_path):

    db_path = tmp_path / "memory.db"

    session_one = make_thread_config(
        "C-001",
        "session-one"
    )

    session_two = make_thread_config(
        "C-001",
        "session-two"
    )

    with open_checkpointer(db_path) as memory:

        graph = build_test_graph(memory)

        send(
            graph,
            session_one,
            "First conversation"
        )

        result = send(
            graph,
            session_two,
            "Second conversation"
        )

        assert len(result["messages"]) == 2

        assert (
            result["messages"][-1].content
            == "Turn 1"
        )


def test_checkpoint_history(tmp_path):

    db_path = tmp_path / "memory.db"

    config = make_thread_config(
        "C-001",
        "history"
    )

    with open_checkpointer(db_path) as memory:

        graph = build_test_graph(memory)

        send(
            graph,
            config,
            "First message"
        )

        history = list(
            graph.get_state_history(config)
        )

        assert len(history) > 1

        latest = graph.get_state(config)

        assert not latest.next

        assert len(
            latest.values["messages"]
        ) == 2
