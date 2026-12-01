
import pytest

from contextlib import closing

import database

from business import (
    get_order_details,
    track_shipment,
    check_inventory,
    check_return_eligibility,
    calculate_refund,
    get_ticket_status,
    create_support_ticket,
    create_resolution_request
)


@pytest.fixture(autouse=True)
def isolated_database(tmp_path, monkeypatch):

    monkeypatch.setattr(
        database,
        "DATABASE_PATH",
        tmp_path / "test.db"
    )

    database.initialize_database()


def test_order_lookup():

    result = get_order_details(
        "C-001",
        "ORD-1001"
    )

    assert result["ok"]
    assert result["total_pkr"] == 150000

    assert not get_order_details(
        "C-002",
        "ORD-1001"
    )["ok"]

    assert not get_order_details(
        "C-001",
        "' OR 1=1 --"
    )["ok"]


def test_tracking():

    result = track_shipment(
        "C-002",
        "ORD-1002"
    )

    assert result["status"] == "shipped"

    assert (
        result["tracking_number"]
        == "TRK-1002"
    )


def test_inventory():

    assert (
        check_inventory("P-101")["stock_quantity"]
        == 8
    )

    assert not check_inventory(
        "P-103"
    )["available"]


def test_policy():

    assert check_return_eligibility(
        "C-001",
        "ORD-1001",
        "P-101",
        "damaged",
        "replacement"
    )["eligible"]

    assert not check_return_eligibility(
        "C-003",
        "ORD-1003",
        "P-104",
        "damaged",
        "replacement"
    )["eligible"]

    assert not check_return_eligibility(
        "C-002",
        "ORD-1002",
        "P-102",
        "damaged",
        "refund"
    )["eligible"]


def test_refund():

    result = calculate_refund(
        "C-001",
        "ORD-1001",
        "P-101",
        "damaged"
    )

    assert (
        result["refund_amount_pkr"]
        == 150000
    )


def test_ticket():

    first = create_support_ticket(
        "C-001",
        "ORD-1001",
        "Damaged laptop"
    )

    second = create_support_ticket(
        "C-001",
        "ORD-1001",
        "Damaged laptop"
    )

    assert first["created"]
    assert not second["created"]

    assert (
        first["ticket_id"]
        == second["ticket_id"]
    )

    assert get_ticket_status(
        "C-001",
        first["ticket_id"]
    )["ok"]

    assert not get_ticket_status(
        "C-002",
        first["ticket_id"]
    )["ok"]


def test_resolution():

    result = create_resolution_request(
        "C-001",
        "ORD-1001",
        "P-101",
        "damaged",
        "replacement"
    )

    assert result["status"] == "pending"

    assert (
        check_inventory("P-101")["stock_quantity"]
        == 8
    )

    assert not create_resolution_request(
        "C-001",
        "ORD-1001",
        "P-101",
        "damaged",
        "refund"
    )["ok"]

    with closing(database.get_connection()) as conn:

        count = conn.execute(
            """
            SELECT COUNT(*)
            FROM resolution_requests
            """
        ).fetchone()[0]

        assert count == 1


def test_unavailable_replacement():

    assert not create_resolution_request(
        "C-001",
        "ORD-1004",
        "P-103",
        "damaged",
        "replacement"
    )["ok"]

    result = create_resolution_request(
        "C-001",
        "ORD-1004",
        "P-103",
        "damaged",
        "refund"
    )

    assert result["status"] == "pending"
