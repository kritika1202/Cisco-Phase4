# Pydantic models for requests and responses
from typing import List
from pydantic import BaseModel, Field, field_validator, ConfigDict


class Item(BaseModel):
    """Item in an order."""
    name: str = Field(..., min_length=1, description="Item name")
    quantity: int = Field(..., gt=0, description="Item quantity (must be > 0)")
    unit_price: float = Field(..., gt=0, description="Item unit price (must be > 0)")


class CreateOrderRequest(BaseModel):
    """Request to create a new order."""
    customer_name: str = Field(..., min_length=1, description="Customer name")
    items: List[Item] = Field(..., min_length=1, description="Order items (must have at least one)")

    @field_validator('customer_name')
    @classmethod
    def customer_name_not_empty(cls, v):
        if not v or not v.strip():
            raise ValueError('Customer name cannot be empty')
        return v.strip()

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "customer_name": "Anu",
                "items": [
                    {"name": "Notebook", "quantity": 2, "unit_price": 50},
                    {"name": "Pen", "quantity": 1, "unit_price": 20}
                ]
            }
        }
    )


class OrderResponse(BaseModel):
    """Order response."""
    order_id: int
    customer_name: str
    items: List[Item]
    total: float

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "order_id": 1,
                "customer_name": "Anu",
                "items": [
                    {"name": "Notebook", "quantity": 2, "unit_price": 50},
                    {"name": "Pen", "quantity": 1, "unit_price": 20}
                ],
                "total": 120.0
            }
        }
    )


class HealthResponse(BaseModel):
    """Health check response."""
    status: str

    model_config = ConfigDict(
        json_schema_extra={
            "example": {"status": "healthy"}
        }
    )
