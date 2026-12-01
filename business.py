
from contextlib import closing
from datetime import date
from uuid import uuid4

from database import get_connection


def _error(message):

    return {
        "ok": False,
        "error": message
    }


def _find_order(conn, customer_id, order_id):

    return conn.execute(
        """
        SELECT *
        FROM orders
        WHERE order_id = ?
        AND customer_id = ?
        """,
        (order_id, customer_id)
    ).fetchone()

def get_order_details(customer_id, order_id):

    with closing(get_connection()) as conn:

        order = _find_order(
            conn,
            customer_id,
            order_id
        )

        if order is None:
            return _error(
                "Order not found for this customer."
            )

        rows = conn.execute(
            """
            SELECT
                i.product_id,
                p.name,
                i.quantity,
                i.unit_price_pkr,
                i.quantity * i.unit_price_pkr
                    AS line_total_pkr

            FROM order_items i

            JOIN products p
                ON i.product_id = p.product_id

            WHERE i.order_id = ?

            ORDER BY i.product_id
            """,
            (order_id,)
        ).fetchall()

        items = [dict(row) for row in rows]

        return {
            "ok": True,
            "order": dict(order),
            "items": items,
            "total_pkr": sum(
                item["line_total_pkr"]
                for item in items
            )
        }

def track_shipment(customer_id, order_id):

    result = get_order_details(
        customer_id,
        order_id
    )

    if not result["ok"]:
        return result

    order = result["order"]

    return {
        "ok": True,
        "order_id": order_id,
        "status": order["status"],
        "tracking_number": order["tracking_number"],
        "delivery_date": order["delivery_date"]
    }

def check_inventory(product_id):

    with closing(get_connection()) as conn:

        row = conn.execute(
            """
            SELECT
                product_id,
                name,
                stock_quantity

            FROM products

            WHERE product_id = ?
            """,
            (product_id,)
        ).fetchone()

        if row is None:
            return _error("Product not found.")

        return {
            "ok": True,
            **dict(row),
            "available": row["stock_quantity"] > 0
        }

def _evaluate_policy(
    conn,
    customer_id,
    order_id,
    product_id,
    reason,
    action
):

    order = _find_order(
        conn,
        customer_id,
        order_id
    )

    if order is None:
        return _error(
            "Order not found for this customer."
        )

    item = conn.execute(
        """
        SELECT quantity, unit_price_pkr
        FROM order_items
        WHERE order_id = ?
        AND product_id = ?
        """,
        (order_id, product_id)
    ).fetchone()

    if item is None:
        return _error(
            "Product is not part of this order."
        )

    if (
        order["status"] != "delivered"
        or not order["delivery_date"]
    ):
        return {
            "ok": True,
            "eligible": False,
            "message": "Order has not been delivered."
        }

    policy = conn.execute(
        """
        SELECT return_window_days
        FROM policies
        WHERE reason = ?
        AND action = ?
        """,
        (reason, action)
    ).fetchone()

    if policy is None:
        return {
            "ok": True,
            "eligible": False,
            "message": "No matching return policy."
        }

    today = date.fromisoformat(
        conn.execute(
            "SELECT date('now')"
        ).fetchone()[0]
    )

    delivery_date = date.fromisoformat(
        order["delivery_date"]
    )

    days = (today - delivery_date).days

    window = policy["return_window_days"]

    eligible = 0 <= days <= window

    return {
        "ok": True,
        "eligible": eligible,
        "days_since_delivery": days,
        "return_window_days": window,
        "quantity": item["quantity"],
        "unit_price_pkr": item["unit_price_pkr"],
        "message": (
            "Within return window."
            if eligible
            else "Outside return window."
        )
    }


def check_return_eligibility(
    customer_id,
    order_id,
    product_id,
    reason,
    action
):

    with closing(get_connection()) as conn:

        return _evaluate_policy(
            conn,
            customer_id,
            order_id,
            product_id,
            reason,
            action
        )

def calculate_refund(
    customer_id,
    order_id,
    product_id,
    reason
):

    result = check_return_eligibility(
        customer_id,
        order_id,
        product_id,
        reason,
        "refund"
    )

    if not result["ok"] or not result["eligible"]:
        return result

    refund_amount = (
        result["quantity"]
        * result["unit_price_pkr"]
    )

    return {
        "ok": True,
        "eligible": True,
        "refund_amount_pkr": refund_amount,
        "message": (
            "Estimated refund only; "
            "no money transferred."
        )
    }

def get_ticket_status(customer_id, ticket_id):

    with closing(get_connection()) as conn:

        row = conn.execute(
            """
            SELECT t.*

            FROM support_tickets t

            JOIN orders o
                ON t.order_id = o.order_id

            WHERE t.ticket_id = ?
            AND o.customer_id = ?
            """,
            (ticket_id, customer_id)
        ).fetchone()

        if row is None:
            return _error(
                "Ticket not found for this customer."
            )

        return {
            "ok": True,
            "ticket": dict(row)
        }

def create_support_ticket(
    customer_id,
    order_id,
    issue
):

    issue = issue.strip()

    if not issue or len(issue) > 500:
        return _error(
            "Issue must contain 1 to 500 characters."
        )

    with closing(get_connection()) as conn, conn:

        conn.execute("BEGIN IMMEDIATE")

        if _find_order(
            conn,
            customer_id,
            order_id
        ) is None:

            return _error(
                "Order not found for this customer."
            )

        existing = conn.execute(
            """
            SELECT ticket_id
            FROM support_tickets
            WHERE order_id = ?
            AND issue = ?
            AND status = 'open'
            """,
            (order_id, issue)
        ).fetchone()

        if existing:

            return {
                "ok": True,
                "ticket_id": existing["ticket_id"],
                "status": "open",
                "created": False
            }

        ticket_id = f"TKT-{uuid4().hex}"

        conn.execute(
            """
            INSERT INTO support_tickets (
                ticket_id,
                order_id,
                issue,
                status
            )

            VALUES (?, ?, ?, 'open')
            """,
            (ticket_id, order_id, issue)
        )

        return {
            "ok": True,
            "ticket_id": ticket_id,
            "status": "open",
            "created": True
        }

def create_resolution_request(
    customer_id,
    order_id,
    product_id,
    reason,
    action
):

    with closing(get_connection()) as conn, conn:

        conn.execute("BEGIN IMMEDIATE")

        result = _evaluate_policy(
            conn,
            customer_id,
            order_id,
            product_id,
            reason,
            action
        )

        if not result["ok"] or not result["eligible"]:
            return result

        existing = conn.execute(
            """
            SELECT request_id, status
            FROM resolution_requests

            WHERE order_id = ?
            AND product_id = ?
            AND status IN (
                'pending',
                'approved',
                'completed'
            )
            """,
            (order_id, product_id)
        ).fetchone()

        if existing:
            return _error(
                "An active or completed resolution "
                "already exists for this item."
            )

        if action == "replacement":

            stock = conn.execute(
                """
                SELECT stock_quantity
                FROM products
                WHERE product_id = ?
                """,
                (product_id,)
            ).fetchone()[0]

            if stock < result["quantity"]:

                return _error(
                    "Insufficient replacement stock."
                )

        request_id = f"REQ-{uuid4().hex}"

        conn.execute(
            """
            INSERT INTO resolution_requests (
                request_id,
                order_id,
                product_id,
                action,
                reason,
                status
            )

            VALUES (?, ?, ?, ?, ?, 'pending')
            """,
            (
                request_id,
                order_id,
                product_id,
                action,
                reason
            )
        )

        return {
            "ok": True,
            "request_id": request_id,
            "status": "pending",
            "message": (
                "Request registered; "
                "no refund or replacement executed."
            )
        }
