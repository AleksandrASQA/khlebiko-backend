"""
ORM-модели базы данных.

lazy="selectin" означает: при загрузке родителя автоматически
загружаются все связанные объекты одним IN-запросом.
"""
from datetime import datetime
from sqlalchemy import (
    Integer,
    String,
    Float,
    Boolean,
    DateTime,
    Text,
    ForeignKey,
)
from sqlalchemy.orm import (
    Mapped,
    mapped_column,
    relationship,
)
from app.database import Base
from typing import Optional


# Модель пользователя
class User(Base):
    """
    Пользователь системы (клиент или администратор).
    Поля:
    - id: уникальный идентификатор
    - username: логин (уникальный)
    - hashed_password: хэш пароля (bcrypt)
    - phone: телефон (необязательный)
    - is_active: активен ли пользователь
    - is_admin: является ли администратором
    - created_at: дата создания
    """
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    username: Mapped[str] = mapped_column(String(50), unique=True, index=True)
    hashed_password: Mapped[str] = mapped_column(String(255))
    phone: Mapped[str] = mapped_column(String(20), nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    is_admin: Mapped[bool] = mapped_column(Boolean, default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.now)

    # Связь с заказами пользователя
    orders: Mapped[list["Order"]] = relationship(
        back_populates="user",
        lazy="selectin"
    )


# Модель товара
class Product(Base):
    """
    Товар пекарни (круассан, багет, торт и т.д.).
    Поля:
    - id: уникальный идентификатор
    - name: название товара
    - description: описание (необязательное)
    - price: цена в рублях
    - image_url: путь к картинке (/static/img/...)
    - is_available: флаг "в наличии" (скрыть из меню без удаления)
    - created_at: дата создания
    """
    __tablename__ = "products"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    name: Mapped[str] = mapped_column(String(100), index=True)
    description: Mapped[str] = mapped_column(Text, nullable=True)
    price: Mapped[float] = mapped_column(Float)
    image_url: Mapped[str] = mapped_column(String(255), nullable=True)
    is_available: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.now)

    # Связь с позициями заказов
    # Один товар может быть во многих заказах
    order_items: Mapped[list["OrderItem"]] = relationship(
        back_populates="product",
        lazy="selectin"
    )


# Модель заказа
class Order(Base):
    """
    Заказ клиента.
    Поля:
    - id: уникальный идентификатор
    - user_id: ссылка на пользователя (nullable для гостей)
    - customer_name: имя клиента
    - customer_phone: телефон клиента
    - address: адрес доставки
    - total_price: общая сумма заказа
    - status: статус заказа (new/done/cancelled)
    - created_at: дата создания
    """
    __tablename__ = "orders"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), nullable=True)
    customer_name: Mapped[str] = mapped_column(String(100))
    customer_phone: Mapped[str] = mapped_column(String(20))
    address: Mapped[str] = mapped_column(Text, nullable=True)
    total_price: Mapped[float] = mapped_column(Float)
    status: Mapped[str] = mapped_column(String(20), default="new")
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.now)

    # Связь с пользователем
    user: Mapped["User"] = relationship(back_populates="orders")

    # Связь с позициями заказа
    items: Mapped[list["OrderItem"]] = relationship(
        back_populates="order",
        lazy="selectin",
        cascade="all, delete-orphan",
    )


# Модель позиции заказа
class OrderItem(Base):
    """
    Позиция в заказе (связь между заказом и товаром).
    Поля:
    - id: уникальный идентификатор
    - order_id: ссылка на заказ
    - product_id: ссылка на товар
    - quantity: количество
    - price: цена на момент заказа
    """
    __tablename__ = "order_items"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    order_id: Mapped[int] = mapped_column(ForeignKey("orders.id"))
    product_id: Mapped[Optional[int]] = mapped_column(
        ForeignKey("products.id", ondelete="SET NULL"),
        nullable=True,
    )
    quantity: Mapped[int] = mapped_column(Integer, default=1)
    price: Mapped[float] = mapped_column(Float)

    # Связь с заказом
    order: Mapped["Order"] = relationship(back_populates="items")

    # Связь с товаром
    # lazy="selectin" - загружать товар автоматически
    product: Mapped["Product"] = relationship(
        back_populates="order_items",
        lazy="selectin"
    )
