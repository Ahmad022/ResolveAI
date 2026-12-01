
from typing import Literal

from langchain_core.tools import tool

import business

from schemas import (
    OrderInput,
    InventoryInput,
    ReturnInput,
    RefundInput,
    TicketStatusInput,
    TicketCreationInput
)


def build_tools(
    customer_id: str,
    *,
    include_writes: bool = False
):
    """
    Create tools bound to a specific customer.

    By default, only read-only tools are exposed.
    Write operations must be enabled explicitly
    by the application.
    """

    if not customer_id or not customer_id.strip():
        raise ValueError(
            "Customer identity is required."
        )


    # =========================================
    # TOOL 1: ORDER DETAILS
    # =========================================

    @tool(args_schema=OrderInput)
    def get_order_details(
        order_id: str
    ) -> dict:

        """Retrieve order details, purchased items,
        prices and delivery status for an order
        belonging to the current customer."""

        return business.get_order_details(
            customer_id,
            order_id
        )


    # =========================================
    # TOOL 2: SHIPMENT TRACKING
    # =========================================

    @tool(args_schema=OrderInput)
    def track_shipment(
        order_id: str
    ) -> dict:

        """Retrieve the recorded shipment status,
        tracking number and delivery date for
        a customer's order."""

        return business.track_shipment(
            customer_id,
            order_id
        )


    # =========================================
    # TOOL 3: INVENTORY CHECK
    # =========================================

    @tool(args_schema=InventoryInput)
    def check_inventory(
        product_id: str
    ) -> dict:

        """Check the current available stock
        for a product. Does not reserve or
        modify inventory."""

        return business.check_inventory(
            product_id
        )


    # =========================================
    # TOOL 4: RETURN POLICY EVALUATION
    # =========================================

    @tool(args_schema=ReturnInput)
    def check_return_eligibility(
        order_id: str,
        product_id: str,
        reason: Literal[
            "damaged",
            "change_of_mind"
        ],
        action: Literal[
            "refund",
            "replacement"
        ]
    ) -> dict:

        """Evaluate whether a delivered order item
        qualifies for a refund or replacement
        under the current business policy.
        Does not create a request or execute
        a resolution."""

        return business.check_return_eligibility(
            customer_id,
            order_id,
            product_id,
            reason,
            action
        )


    # =========================================
    # TOOL 5: REFUND ESTIMATION
    # =========================================

    @tool(args_schema=RefundInput)
    def calculate_refund(
        order_id: str,
        product_id: str,
        reason: Literal[
            "damaged",
            "change_of_mind"
        ]
    ) -> dict:

        """Calculate the estimated eligible refund
        amount using the original purchase price.
        Does not transfer money or issue a refund."""

        return business.calculate_refund(
            customer_id,
            order_id,
            product_id,
            reason
        )


    # =========================================
    # TOOL 6: TICKET STATUS
    # =========================================

    @tool(args_schema=TicketStatusInput)
    def get_ticket_status(
        ticket_id: str
    ) -> dict:

        """Retrieve the status and details of an
        existing support ticket belonging to
        the current customer."""

        return business.get_ticket_status(
            customer_id,
            ticket_id
        )


    # =========================================
    # TOOL 7: SUPPORT TICKET CREATION
    # =========================================

    @tool(args_schema=TicketCreationInput)
    def create_support_ticket(
        order_id: str,
        issue: str
    ) -> dict:

        """Create a support ticket for an actual
        customer complaint associated with
        an existing order. Use when escalation
        is requested or necessary.
        Modifies the business database."""

        return business.create_support_ticket(
            customer_id,
            order_id,
            issue
        )


    # =========================================
    # TOOL 8: RESOLUTION REQUEST
    # =========================================

    @tool(args_schema=ReturnInput)
    def create_resolution_request(
        order_id: str,
        product_id: str,
        reason: Literal[
            "damaged",
            "change_of_mind"
        ],
        action: Literal[
            "refund",
            "replacement"
        ]
    ) -> dict:

        """Register a pending refund or replacement
        request after validating the applicable
        policy and inventory requirements.
        Does not approve requests, transfer money
        or ship replacement products."""

        return business.create_resolution_request(
            customer_id,
            order_id,
            product_id,
            reason,
            action
        )


    # =========================================
    # TOOL REGISTRATION
    # =========================================

    read_only_tools = [
        get_order_details,
        track_shipment,
        check_inventory,
        check_return_eligibility,
        calculate_refund,
        get_ticket_status
    ]

    write_tools = [
        create_support_ticket,
        create_resolution_request
    ]

    if include_writes:
        return read_only_tools + write_tools

    return read_only_tools
