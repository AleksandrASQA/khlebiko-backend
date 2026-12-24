"""
Модели базы данных для приложения "Пекарня Хлебико".

Структура БД:
    users          — администраторы (авторизация)
    categories     — категории товаров (Выпечка, Торты, Пироги)
    products       — товары (выпечка)
    orders         — заказы клиентов
    order_items    — позиции в заказе (связь orders ↔ products)
"""

from sqlalchemy import String, Text, Float, Integer, DateTime, ForeignKey, Boolean
from sqlalchemy.orm import Mapped, mapped_column, relationship
from datetime import datetime
from .database import Base


class User(Base):
    """Пользователь пекарни.

    Роль:
    - is_admin=True  → доступ к админ-панели
    - is_admin=False → обычный клиент (заказы, "Мои заказы")
    """
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    username: Mapped[str] = mapped_column(String(50), unique=True, index=True)
    hashed_password: Mapped[str] = mapped_column(String(255))
    phone: Mapped[str] = mapped_column(String(20), nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    is_admin: Mapped[bool] = mapped_column(Boolean, default=False, server_default="false")
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

    # Связь: один пользователь может иметь много заказов
    orders: Mapped[list["Order"]] = relationship(back_populates="user")


class Product(Base):
    """
    Товар пекарни (круассан, багет, торт и т.д.).

    Основные поля:
    - name: название товара
    - description: описание (необязательно)
    - price: цена в рублях
    - image_url: путь к картинке (/static/img/...)
    - is_available: флаг "в наличии" (скрыть из меню без удаления)
    - category_id: ссылка на категорию (необязательно)
    """
    __tablename__ = "products"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    name: Mapped[str] = mapped_column(String(100), index=True)
    description: Mapped[str] = mapped_column(Text, nullable=True)
    price: Mapped[float] = mapped_column(Float)
    image_url: Mapped[str] = mapped_column(String(255), nullable=True)
    is_available: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

    # Связь с позициями заказов: один товар может быть во многих заказах
    order_items: Mapped[list["OrderItem"]] = relationship(back_populates="product")

    def __repr__(self) -> str:
        return f"<Product(id={self.id}, name='{self.name}', price={self.price})>"


class Order(Base):
    """
    Заказ клиента.

    Содержит контактные данные клиента и общую сумму.
    Конкретные товары хранятся в связанных OrderItem.

    Связь с User опциональна (nullable=True):
    - если заказ оформил гость — user_id = NULL
    - если заказ оформил админ через админку — user_id заполнен
    """
    __tablename__ = "orders"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    customer_name: Mapped[str] = mapped_column(String(100))
    customer_phone: Mapped[str] = mapped_column(String(20))
    address: Mapped[str] = mapped_column(String(255), nullable=True)
    total_price: Mapped[float] = mapped_column(Float, default=0.0)
    status: Mapped[str] = mapped_column(String(20), default="new")
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.now)

    # Опциональная связь с пользователем (кто оформил заказ)
    user_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("users.id"), nullable=True
    )
    user: Mapped["User"] = relationship(back_populates="orders")

    # Связь с позициями заказа: один заказ → много позиций
    items: Mapped[list["OrderItem"]] = relationship(back_populates="order")

    def __repr__(self) -> str:
        return f"<Order(id={self.id}, customer='{self.customer_name}', total={self.total_price})>"


class OrderItem(Base):
    """
    Позиция в заказе (конкретный товар + количество).

    Это связующая таблица между Order и Product (многие-ко-многим).
    """
    __tablename__ = "order_items"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    order_id: Mapped[int] = mapped_column(Integer, ForeignKey("orders.id"))
    product_id: Mapped[int] = mapped_column(Integer, ForeignKey("products.id"))
    quantity: Mapped[int] = mapped_column(Integer, default=1)
    price_at_order: Mapped[float] = mapped_column(Float)

    # Обратные связи
    order: Mapped["Order"] = relationship(back_populates="items")
    product: Mapped["Product"] = relationship(back_populates="order_items")

    def __repr__(self) -> str:
        return (
            f"<OrderItem(order_id={self.order_id}, "
            f"product_id={self.product_id}, "
            f"qty={self.quantity})>"
        )
