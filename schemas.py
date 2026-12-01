
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class ToolInput(BaseModel):

    model_config = ConfigDict(
        extra="forbid",
        strict=True
    )


class OrderInput(ToolInput):

    order_id: str = Field(
        ...,
        pattern=r"^ORD-[0-9]+$",
        description=(
            "Customer order identifier, "
            "for example ORD-1001."
        )
    )


class InventoryInput(ToolInput):

    product_id: str = Field(
        ...,
        pattern=r"^P-[0-9]+$",
        description=(
            "Product identifier, "
            "for example P-101."
        )
    )


class ReturnInput(OrderInput):

    product_id: str = Field(
        ...,
        pattern=r"^P-[0-9]+$",
        description="Product identifier."
    )

    reason: Literal[
        "damaged",
        "change_of_mind"
    ] = Field(
        ...,
        description="Actual reason for returning the product."
    )

    action: Literal[
        "refund",
        "replacement"
    ] = Field(
        ...,
        description="Requested resolution action."
    )


class RefundInput(OrderInput):

    product_id: str = Field(
        ...,
        pattern=r"^P-[0-9]+$",
        description="Product identifier."
    )

    reason: Literal[
        "damaged",
        "change_of_mind"
    ]


class TicketStatusInput(ToolInput):

    ticket_id: str = Field(
        ...,
        pattern=r"^TKT-([0-9]+|[a-f0-9]{32})$",
        description="Existing support ticket identifier."
    )


class TicketCreationInput(OrderInput):

    issue: str = Field(
        ...,
        min_length=1,
        max_length=500,
        description="Description of the customer's actual complaint."
    )
