
import json

from datetime import datetime, timezone

from threading import Lock

from config import BASE_DIR


AUDIT_PATH = (
    BASE_DIR / "logs" / "audit.jsonl"
)

_LOG_LOCK = Lock()


def record_event(
    event: str,
    customer_id: str,
    thread_id: str,
    **metadata
):

    record = {
        "timestamp": datetime.now(
            timezone.utc
        ).isoformat(),

        "event": event,

        "customer_id": customer_id,

        "thread_id": thread_id,

        "metadata": metadata
    }

    line = json.dumps(
        record,
        ensure_ascii=False
    )

    with _LOG_LOCK:

        AUDIT_PATH.parent.mkdir(
            parents=True,
            exist_ok=True
        )

        with AUDIT_PATH.open(
            "a",
            encoding="utf-8"
        ) as file:

            file.write(line + "\n")
