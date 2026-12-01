
from contextlib import closing

from database import (
    get_connection,
    get_dashboard_metrics
)


def verify_database():

    with closing(get_connection()) as connection:

        tables = [
            "customers",
            "products",
            "orders",
            "order_items",
            "policies",
            "support_tickets",
            "resolution_requests"
        ]

        print("=" * 60)
        print("RESOLVEAI DATABASE VERIFICATION")
        print("=" * 60)

        print("\nDatabase table counts:\n")

        for table in tables:

            count = connection.execute(
                f"SELECT COUNT(*) FROM {table}"
            ).fetchone()[0]

            print(f"{table:25} {count}")

        print("\nCustomer order records:\n")

        query = """
            SELECT
                o.order_id,
                c.name AS customer,
                p.name AS product,
                o.status,
                p.stock_quantity

            FROM orders o

            JOIN customers c
                ON o.customer_id = c.customer_id

            JOIN order_items i
                ON o.order_id = i.order_id

            JOIN products p
                ON i.product_id = p.product_id

            ORDER BY o.order_id
        """

        records = connection.execute(
            query
        ).fetchall()

        for record in records:

            print(dict(record))

        violations = connection.execute(
            "PRAGMA foreign_key_check"
        ).fetchall()

        if violations:
            raise RuntimeError(
                "Foreign key integrity check failed."
            )

        print("\nForeign key integrity check passed.")

    print("\nDashboard metrics:")
    print(get_dashboard_metrics())

    print("\nDatabase verification successful.")


if __name__ == "__main__":
    verify_database()
