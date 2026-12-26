"""
Роуты админ-панели для управления товарами и заказами.

Только для пользователей с is_admin=True.
Все функции async def с async/await.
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

from app.schemas import OrderSchema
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


# Проверка прав администратора
async def check_admin(
    token: str = Depends(get_token_from_cookie),
    db: AsyncSession = Depends(get_db),
):
    """
    Зависимость для проверки прав администратора.

    Проверяет:
    1. Валидность JWT-токена
    2. Существование пользователя
    3. Наличие роли is_admin=True

    При неудаче - редирект на /login или /.
    """
    if not token:
        raise HTTPException(status_code=302, headers={"Location": "/login"})

    # Отрезаем префикс "Bearer "
    if token.startswith("Bearer "):
        token = token[7:]

    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        username = payload.get("sub")
        if username is None:
            raise HTTPException(status_code=302, headers={"Location": "/login"})
    except JWTError:
        raise HTTPException(status_code=302, headers={"Location": "/login"})

    # Ищем пользователя и проверяем роль
    result = await db.execute(
        select(User).where(User.username == username)
    )
    user = result.scalar_one_or_none()

    if not user or not user.is_admin:
        raise HTTPException(status_code=302, headers={"Location": "/"})

    return username


# Список товаров
@router.get("/products")
async def products_list(
    request: Request,
    username: str = Depends(check_admin),
    db: AsyncSession = Depends(get_db),
):
    """Страница списка товаров для администратора."""
    result = await db.execute(
        select(Product).order_by(Product.id)
    )
    products = result.scalars().all()

    return templates.TemplateResponse(
        request=request,
        name="admin/products.html",
        context={
            "products": products,
            "username": username,
        },
    )


# Страница добавления товара
@router.get("/add-product")
async def add_product_page(
    request: Request,
    username: str = Depends(check_admin),
):
    """Страница формы добавления товара."""
    return templates.TemplateResponse(
        request=request,
        name="admin/add_product.html",
        context={"username": username},
    )


# Добавление товара
@router.post("/add-product")
async def add_product(
    request: Request,
    name: str = Form(...),
    description: str = Form(""),
    price: float = Form(...),
    image_url: str = Form(""),
    is_available: bool = Form(True),
    username: str = Depends(check_admin),
    db: AsyncSession = Depends(get_db),
):
    """
    Создание нового товара.

    Получает данные из формы, создаёт объект Product,
    сохраняет в БД и редиректит на список товаров.
    """
    product = Product(
        name=name,
        description=description,
        price=price,
        image_url=image_url,
        is_available=is_available,
    )
    db.add(product)
    await db.commit()

    return RedirectResponse(url="/admin/products", status_code=303)


# Страница редактирования товара
@router.get("/products/{product_id}/edit")
async def edit_product_page(
    request: Request,
    product_id: int,
    username: str = Depends(check_admin),
    db: AsyncSession = Depends(get_db),
):
    """Страница формы редактирования товара."""
    result = await db.execute(
        select(Product).where(Product.id == product_id)
    )
    product = result.scalar_one_or_none()

    if not product:
        raise HTTPException(status_code=404, detail="Товар не найден")

    return templates.TemplateResponse(
        request=request,
        name="admin/edit_product.html",
        context={
            "product": product,
            "username": username,
        },
    )


# Обновление товара
@router.post("/products/{product_id}")
async def update_product(
    request: Request,
    product_id: int,
    name: str = Form(...),
    description: str = Form(""),
    price: float = Form(...),
    image_url: str = Form(""),
    is_available: bool = Form(False),
    username: str = Depends(check_admin),
    db: AsyncSession = Depends(get_db),
):
    """
    Обновление существующего товара.

    Находит товар по ID, обновляет поля,
    сохраняет изменения и редиректит на список.
    """
    result = await db.execute(
        select(Product).where(Product.id == product_id)
    )
    product = result.scalar_one_or_none()

    if not product:
        raise HTTPException(status_code=404, detail="Товар не найден")

    # Обновляем поля
    product.name = name
    product.description = description
    product.price = price
    product.image_url = image_url
    product.is_available = is_available

    await db.commit()
    return RedirectResponse(url="/admin/products", status_code=303)


# Удаление товара
@router.post("/products/{product_id}/delete")
async def delete_product(
    request: Request,
    product_id: int,
    username: str = Depends(check_admin),
    db: AsyncSession = Depends(get_db),
):
    """Удаление товара из базы данных."""
    result = await db.execute(
        select(Product).where(Product.id == product_id)
    )
    product = result.scalar_one_or_none()

    if product:
        await db.delete(product)
        await db.commit()
    return RedirectResponse(url="/admin/products", status_code=303)


# Список заказов
@router.get("/orders")
async def orders_list(
    request: Request,
    username: str = Depends(check_admin),
    db: AsyncSession = Depends(get_db),
):
    """
    Страница списка всех заказов.

    Использует selectinload для загрузки позиций и товаров,
    чтобы показать состав заказа в таблице.
    """
    stmt = (
        select(Order)
        .options(
            selectinload(Order.items)
            .selectinload(OrderItem.product)
        )
        .order_by(Order.created_at.desc())
    )
    result = await db.execute(stmt)
    orders = result.scalars().all()

    return templates.TemplateResponse(
        request=request,
        name="admin/orders.html",
        context={
            "orders": orders,
            "username": username,
        },
    )


# Список заказов (JSON-эндпоинт)
@router.get("/api/orders", response_model=list[OrderSchema])
async def orders_api(
    username: str = Depends(check_admin),
    db: AsyncSession = Depends(get_db),
):
    """REST API: список всех заказов в формате JSON."""
    stmt = (
        select(Order)
        .options(
            selectinload(Order.items).selectinload(OrderItem.product)
        )
        .order_by(Order.created_at.desc())
    )
    result = await db.execute(stmt)
    orders = result.scalars().all()
    return orders


# Смена статуса заказа
@router.post("/orders/{order_id}/status")
async def update_order_status(
    order_id: int,
    status: str = Form(...),
    username: str = Depends(check_admin),
    db: AsyncSession = Depends(get_db),
):
    """
    Изменение статуса заказа (new → done → cancelled).

    Валидирует статус (только разрешённые значения),
    обновляет поле status и редиректит на список заказов.
    """
    result = await db.execute(
        select(Order).where(Order.id == order_id)
    )
    order = result.scalar_one_or_none()

    if not order:
        raise HTTPException(status_code=404, detail="Заказ не найден")

    # Валидация статуса
    allowed_statuses = {"new", "done", "cancelled"}
    if status not in allowed_statuses:
        raise HTTPException(status_code=400, detail="Недопустимый статус")

    order.status = status
    await db.commit()
    return RedirectResponse(url="/admin/orders", status_code=303)


# Удаление заказа
@router.post("/orders/{order_id}/delete")
async def delete_order(
    order_id: int,
    username: str = Depends(check_admin),
    db: AsyncSession = Depends(get_db),
):
    """Удаление заказа из базы данных."""
    result = await db.execute(
        select(Order).where(Order.id == order_id)
    )
    order = result.scalar_one_or_none()

    if order:
        await db.delete(order)
        await db.commit()
    return RedirectResponse(url="/admin/orders", status_code=303)
