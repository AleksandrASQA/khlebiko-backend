from pydantic import BaseModel
from datetime import datetime
from typing import Optional


class ProductSchema(BaseModel):
    """Краткое представление товара внутри позиции заказа."""
    id: int
    name: str
    price: float

    class Config:
        from_attributes = True


class OrderItemSchema(BaseModel):
    """Позиция заказа — читает product.name через вложенную схему."""
    id: int
    quantity: int
    price: float
    product: Optional[ProductSchema] = None

    class Config:
        from_attributes = True


class OrderSchema(BaseModel):
    id: int
    customer_name: str
    customer_phone: str
    address: Optional[str] = None
    total_price: float
    status: str
    created_at: datetime
    items: list[OrderItemSchema] = []

    class Config:
        from_attributes = True
