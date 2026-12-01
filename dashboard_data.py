
from contextlib import closing

from database import get_connection

from memory import DEMO_CUSTOMERS


def get_customer_workspace(customer_id: str):

    if customer_id not in DEMO_CUSTOMERS:

        raise ValueError(
            "Invalid demo customer."
        )

    with closing(get_connection()) as conn:

        # Customer information

        customer = conn.execute(
            """
            SELECT customer_id, name, email
            FROM customers
            WHERE customer_id = ?
            """,
            (customer_id,)
        ).fetchone()

        if customer is None:

            raise ValueError(
                "Customer not found."
            )


        # Customer orders

        orders = conn.execute(
            """
            SELECT
                o.order_id,
                o.order_date,
                o.status,
                o.delivery_date,
                o.tracking_number,

                COALESCE(
                    SUM(
                        i.quantity *
                        i.unit_price_pkr
                    ),
                    0
                ) AS total_pkr

            FROM orders o

            LEFT JOIN order_items i
                ON o.order_id = i.order_id

            WHERE o.customer_id = ?

            GROUP BY o.order_id

            ORDER BY o.order_date DESC
            """,

            (customer_id,)

        ).fetchall()


        # Customer order items

        items = conn.execute(
            """
            SELECT
                o.order_id,
                p.product_id,
                p.name AS product,
                i.quantity,
                i.unit_price_pkr

            FROM orders o

            JOIN order_items i
                ON o.order_id = i.order_id

            JOIN products p
                ON i.product_id = p.product_id

            WHERE o.customer_id = ?

            ORDER BY o.order_id
            """,

            (customer_id,)

        ).fetchall()


        # Support tickets

        tickets = conn.execute(
            """
            SELECT
                t.ticket_id,
                t.order_id,
                t.issue,
                t.status,
                t.created_at

            FROM support_tickets t

            JOIN orders o
                ON t.order_id = o.order_id

            WHERE o.customer_id = ?

            ORDER BY t.created_at DESC
            """,

            (customer_id,)

        ).fetchall()


        # Resolution requests

        resolutions = conn.execute(
            """
            SELECT
                r.request_id,
                r.order_id,
                p.name AS product,
                r.action,
                r.reason,
                r.status,
                r.created_at

            FROM resolution_requests r

            JOIN orders o
                ON r.order_id = o.order_id

            JOIN products p
                ON r.product_id = p.product_id

            WHERE o.customer_id = ?

            ORDER BY r.created_at DESC
            """,

            (customer_id,)

        ).fetchall()


        orders = [
            dict(row) for row in orders
        ]

        items = [
            dict(row) for row in items
        ]

        tickets = [
            dict(row) for row in tickets
        ]

        resolutions = [
            dict(row) for row in resolutions
        ]


        return {

            "customer": dict(customer),

            "orders": orders,

            "items": items,

            "tickets": tickets,

            "resolutions": resolutions,

            "metrics": {

                "total_orders":
                    len(orders),

                "open_tickets":
                    sum(
                        row["status"] == "open"
                        for row in tickets
                    ),

                "resolved_tickets":
                    sum(
                        row["status"] == "resolved"
                        for row in tickets
                    ),

                "pending_resolutions":
                    sum(
                        row["status"] == "pending"
                        for row in resolutions
                    )
            }
        }
