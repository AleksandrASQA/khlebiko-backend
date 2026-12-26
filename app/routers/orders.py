"""
Роуты для работы с заказами клиентов.

"""
from fastapi import (
    APIRouter,
    Depends,
    HTTPException,
    Request,
    Form,
)
from fastapi.responses import RedirectResponse
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.database import get_db
from app.models import User, Product, Order, OrderItem
from app.security import (
    get_token_from_cookie,
    SECRET_KEY,
    ALGORITHM,
)
from app.templates import templates
from jose import jwt, JWTError

router = APIRouter()


# Получение текущего пользователя
async def get_current_user(
    token: str = Depends(get_token_from_cookie),
    db: AsyncSession = Depends(get_db),
):
    """
    Зависимость для получения текущего авторизованного пользователя.

    Извлекает токен из cookie, декодирует JWT,
    находит пользователя в БД.

    Если токен невалидный или пользователь не найден -
    редирект на /login.
    """
    if not token:
        raise HTTPException(status_code=302, headers={"Location": "/login"})

    # Отрезаем префикс "Bearer ", если он есть
    if token.startswith("Bearer "):
        token = token[7:]

    try:
        # Декодируем JWT-токен
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        username = payload.get("sub")
    except JWTError:
        raise HTTPException(status_code=302, headers={"Location": "/login"})

    # Ищем пользователя в БД
    result = await db.execute(
        select(User).where(User.username == username)
    )
    user = result.scalar_one_or_none()

    if not user:
        raise HTTPException(status_code=302, headers={"Location": "/login"})
    return user


# Страница успеха
@router.get("/order/success")
async def order_success(request: Request, order_id: int):
    """Страница успешного оформления заказа."""
    return templates.TemplateResponse(
        request=request,
        name="success.html",
        context={"order_id": order_id},
    )


# Страница оформления заказа
@router.get("/order/{product_id}")
async def order_page(
    request: Request,
    product_id: int,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """
    Страница оформления заказа для конкретного товара.

    Только для авторизованных пользователей.
    Показывает форму с предзаполненным телефоном из профиля.
    """
    # Ищем товар по ID
    result = await db.execute(
        select(Product).where(Product.id == product_id)
    )
    product = result.scalar_one_or_none()

    if not product:
        raise HTTPException(status_code=404, detail="Товар не найден")
    return templates.TemplateResponse(
        request=request,
        name="order.html",
        context={
            "product": product,
            "user": user,
            "username": user.username,
        },
    )


# Создание заказа
@router.post("/order/{product_id}")
async def submit_order(
    request: Request,
    product_id: int,
    address: str = Form(...),
    quantity: int = Form(1),
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """
    Создание нового заказа.

    Создаёт заказ и позицию заказа (Order + OrderItem).
    Использует flush() для получения ID заказа до commit().
    """
    # Ищем товар
    result = await db.execute(
        select(Product).where(Product.id == product_id)
    )
    product = result.scalar_one_or_none()

    if not product:
        raise HTTPException(status_code=404, detail="Товар не найден")

    # Создаём заказ
    order = Order(
        user_id=user.id,
        customer_name=user.username,
        customer_phone=user.phone or "",
        address=address,
        total_price=product.price * quantity,
        status="new",
    )
    db.add(order)
    await db.flush()

    # Создаём позицию заказа
    item = OrderItem(
        order_id=order.id,
        product_id=product.id,
        quantity=quantity,
        price=product.price,
    )
    db.add(item)
    await db.commit()

    # Редирект на страницу успеха
    return RedirectResponse(
        url=f"/order/success?order_id={order.id}",
        status_code=303,
    )


# Мои заказы
@router.get("/my-orders")
async def my_orders(
    request: Request,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """
    Страница "Мои заказы" - показывает только заказы текущего пользователя.

    Использует selectinload для загрузки позиций и товаров,
    чтобы избежать N+1 проблемы.
    """
    # Строим запрос с eager loading
    stmt = (
        select(Order)
        .where(Order.user_id == user.id)
        .options(
            selectinload(Order.items)           # Загрузить позиции
            .selectinload(OrderItem.product)    # Загрузить товары
        )
        .order_by(Order.created_at.desc())      # Сортировка по дате
    )

    result = await db.execute(stmt)
    orders = result.scalars().all()  # Получить все заказы

    return templates.TemplateResponse(
        request=request,
        name="my_orders.html",
        context={
            "orders": orders,
            "username": user.username,
        },
    )
