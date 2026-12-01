
import re

from pathlib import Path
from contextlib import contextmanager

from config import CHECKPOINT_PATH

from langgraph.checkpoint.sqlite import SqliteSaver

from agent import build_agent


DEMO_CUSTOMERS = {
    "C-001",
    "C-002",
    "C-003"
}


def make_thread_config(
    customer_id: str,
    session_id: str,
    recursion_limit: int = 20
):

    if customer_id not in DEMO_CUSTOMERS:

        raise ValueError(
            "Invalid demo customer."
        )

    if not re.fullmatch(
        r"[A-Za-z0-9_-]{1,64}",
        session_id
    ):

        raise ValueError(
            "Invalid session identifier."
        )

    if recursion_limit < 1:

        raise ValueError(
            "Invalid recursion limit."
        )

    thread_id = (
        f"{customer_id}:{session_id}"
    )

    return {
        "configurable": {
            "thread_id": thread_id
        },
        "recursion_limit": recursion_limit
    }


@contextmanager
def open_checkpointer(
    path=None
):

    db_path = Path(
        path if path is not None
        else CHECKPOINT_PATH
    )

    db_path.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    with SqliteSaver.from_conn_string(
        str(db_path)
    ) as checkpointer:

        yield checkpointer


@contextmanager
def open_memory_agent(
    customer_id: str
):

    if customer_id not in DEMO_CUSTOMERS:

        raise ValueError(
            "Invalid demo customer."
        )

    with open_checkpointer() as memory:

        agent = build_agent(
            customer_id=customer_id,
            checkpointer=memory
        )

        yield agent
