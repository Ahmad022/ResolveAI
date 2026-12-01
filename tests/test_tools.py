
import json

import pytest

from pydantic import ValidationError
from langchain_core.messages import ToolMessage

import database

from tools import build_tools


@pytest.fixture(autouse=True)
def isolated_database(tmp_path, monkeypatch):

    monkeypatch.setattr(
        database,
        "DATABASE_PATH",
        tmp_path / "test_tools.db"
    )

    database.initialize_database()


@pytest.fixture
def registry():

    return {
        item.name: item
        for item in build_tools("C-001")
    }


def test_default_registry():

    tools = build_tools("C-001")

    assert len(tools) == 6

    names = [item.name for item in tools]

    assert "get_order_details" in names

    assert "create_support_ticket" not in names

    assert "create_resolution_request" not in names


def test_write_enabled_registry():

    tools = build_tools(
        "C-001",
        include_writes=True
    )

    assert len(tools) == 8


def test_order_tool(registry):

    result = registry[
        "get_order_details"
    ].invoke({
        "order_id": "ORD-1001"
    })

    assert result["ok"]

    assert result["total_pkr"] == 150000


def test_customer_isolation(registry):

    result = registry[
        "get_order_details"
    ].invoke({
        "order_id": "ORD-1002"
    })

    assert not result["ok"]


def test_customer_identity_hidden(registry):

    schema = registry[
        "get_order_details"
    ].args_schema.model_json_schema()

    assert (
        "customer_id"
        not in schema["properties"]
    )


def test_invalid_order_id(registry):

    with pytest.raises(ValidationError):

        registry[
            "get_order_details"
        ].invoke({
            "order_id": "INVALID"
        })


def test_identity_override(registry):

    with pytest.raises(ValidationError):

        registry[
            "get_order_details"
        ].invoke({
            "order_id": "ORD-1002",
            "customer_id": "C-002"
        })


def test_inventory_tool(registry):

    result = registry[
        "check_inventory"
    ].invoke({
        "product_id": "P-103"
    })

    assert result["ok"]

    assert not result["available"]


def test_invalid_action(registry):

    with pytest.raises(ValidationError):

        registry[
            "check_return_eligibility"
        ].invoke({
            "order_id": "ORD-1001",
            "product_id": "P-101",
            "reason": "damaged",
            "action": "transfer_money"
        })


def test_tool_message(registry):

    response = registry[
        "check_inventory"
    ].invoke({
        "name": "check_inventory",
        "args": {
            "product_id": "P-101"
        },
        "id": "call_test_001",
        "type": "tool_call"
    })

    assert isinstance(response, ToolMessage)

    assert (
        response.tool_call_id
        == "call_test_001"
    )

    content = json.loads(response.content)

    assert content["stock_quantity"] == 8


def test_pending_resolution_tool():

    tools = build_tools(
        "C-001",
        include_writes=True
    )

    registry = {
        item.name: item
        for item in tools
    }

    result = registry[
        "create_resolution_request"
    ].invoke({
        "order_id": "ORD-1001",
        "product_id": "P-101",
        "reason": "damaged",
        "action": "replacement"
    })

    assert result["ok"]

    assert result["status"] == "pending"

    inventory = registry[
        "check_inventory"
    ].invoke({
        "product_id": "P-101"
    })

    assert inventory["stock_quantity"] == 8


def test_support_ticket_tool():

    tools = build_tools(
        "C-001",
        include_writes=True
    )

    registry = {
        item.name: item
        for item in tools
    }

    result = registry[
        "create_support_ticket"
    ].invoke({
        "order_id": "ORD-1001",
        "issue": "Damaged laptop"
    })

    assert result["ok"]

    assert result["created"]

    ticket = registry[
        "get_ticket_status"
    ].invoke({
        "ticket_id": result["ticket_id"]
    })

    assert ticket["ok"]

    assert ticket["ticket"]["status"] == "open"
