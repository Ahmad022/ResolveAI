
import sqlite3

from contextlib import closing

from config import (
    BASE_DIR,
    DATA_DIR,
    DATABASE_PATH
)


def get_connection():
    """Create a connection to the business database."""

    DATA_DIR.mkdir(
        parents=True,
        exist_ok=True
    )

    connection = sqlite3.connect(DATABASE_PATH)

    connection.row_factory = sqlite3.Row

    connection.execute("PRAGMA foreign_keys = ON")

    return connection


def initialize_database():
    """Create and populate the database once."""

    with closing(get_connection()) as connection:

        version = connection.execute(
            "PRAGMA user_version"
        ).fetchone()[0]

        if version == 1:
            return

        if version != 0:
            raise RuntimeError(
                f"Unsupported database version: {version}"
            )

        schema = (
            BASE_DIR / "schema.sql"
        ).read_text(encoding="utf-8")

        seed = (
            BASE_DIR / "seed.sql"
        ).read_text(encoding="utf-8")

        connection.executescript(
            "BEGIN IMMEDIATE;\n"
            + schema
            + "\n"
            + seed
            + "\nPRAGMA user_version = 1;\n"
            + "COMMIT;"
        )


def get_dashboard_metrics():
    """Retrieve application dashboard statistics."""

    with closing(get_connection()) as connection:

        query = """
            SELECT
                (
                    SELECT COUNT(*)
                    FROM orders
                ) AS total_orders,

                (
                    SELECT COUNT(*)
                    FROM support_tickets
                    WHERE status = 'resolved'
                ) AS resolved_cases,

                (
                    SELECT COUNT(*)
                    FROM support_tickets
                    WHERE status = 'open'
                ) AS pending_cases
        """

        result = connection.execute(
            query
        ).fetchone()

        return dict(result)


if __name__ == "__main__":

    initialize_database()

    print("Database ready:", DATABASE_PATH)

    metrics = get_dashboard_metrics()

    print(metrics)
