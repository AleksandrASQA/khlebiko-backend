from fastapi import APIRouter, Depends, HTTPException, Form, Request, Cookie
from fastapi.responses import RedirectResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy.orm import Session
from jose import jwt, JWTError
from app.database import get_db
from app.models import Product, Order, OrderItem, User
from app.security import SECRET_KEY, ALGORITHM

router = APIRouter(prefix="/admin", tags=["admin"])
templates = Jinja2Templates(directory="templates")


def get_token_from_cookie(access_token: str = Cookie(None)):
    """Достаём токен из cookie"""
    if not access_token:
        return None
    if access_token.startswith("Bearer "):
        return access_token[7:]
    return access_token


def check_admin(token: str = Depends(get_token_from_cookie)):
    """
    Проверяет:
    1. Валидность JWT-токена
    2. Что пользователь существует и имеет is_admin=True
    Иначе — редирект.
    """
    if not token:
        raise HTTPException(status_code=302, headers={"Location": "/login"})
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        username = payload.get("sub")
        if username is None:
            raise HTTPException(status_code=302, headers={"Location": "/login"})
    except JWTError:
        raise HTTPException(status_code=302, headers={"Location": "/login"})

    # Проверка роли в БД
    db = next(get_db())
    user = db.query(User).filter(User.username == username).first()
    if not user or not user.is_admin:
        raise HTTPException(status_code=302, headers={"Location": "/"})

    return username


@router.get("/add-product")
async def add_product_page(request: Request, username: str = Depends(check_admin)):
    """Страница добавления товара"""
    return templates.TemplateResponse(
        request=request, name="admin/add_product.html", context={"username": username}
    )


@router.post("/add-product")
async def add_product(
    name: str = Form(...),
    description: str = Form(""),
    price: float = Form(...),
    image_url: str = Form(""),
    db: Session = Depends(get_db),
    _username: str = Depends(check_admin),
):
    """Создать новый товар"""
    new_product = Product(
        name=name,
        description=description or None,
        price=price,
        image_url=image_url or None,
        is_available=True,
    )
    db.add(new_product)
    db.commit()
    return RedirectResponse(url="/admin/products", status_code=303)


@router.get("/products")
async def products_list(
    request: Request,
    username: str = Depends(check_admin),
    db: Session = Depends(get_db),
):
    """Список всех товаров"""
    products = db.query(Product).order_by(Product.id).all()
    return templates.TemplateResponse(
        request=request,
        name="admin/products.html",
        context={"products": products, "username": username},
    )


@router.get("/orders")
async def orders_list(
    request: Request,
    username: str = Depends(check_admin),
    db: Session = Depends(get_db),
):
    """Список всех заказов"""
    from sqlalchemy.orm import joinedload

    orders = (
        db.query(Order)
        .options(joinedload(Order.items).joinedload(OrderItem.product))
        .order_by(Order.created_at.desc())
        .all()
    )

    return templates.TemplateResponse(
        request=request,
        name="admin/orders.html",
        context={"orders": orders, "username": username},
    )


@router.get("/logout")
async def logout():
    """Выйти из системы"""
    response = RedirectResponse(url="/", status_code=303)
    response.delete_cookie("access_token")
    return response


@router.get("/products/{product_id}/edit")
async def edit_product_page(
    request: Request,
    product_id: int,
    db: Session = Depends(get_db),
    username: str = Depends(check_admin),
):
    """Страница редактирования товара"""
    product = db.query(Product).filter(Product.id == product_id).first()
    if not product:
        raise HTTPException(status_code=404, detail="Товар не найден")
    return templates.TemplateResponse(
        request=request,
        name="admin/edit_product.html",
        context={"product": product, "username": username},
    )


@router.post("/products/{product_id}")
async def update_product(
    product_id: int,
    name: str = Form(...),
    description: str = Form(""),
    price: float = Form(...),
    image_url: str = Form(""),
    is_available: str = Form(""),
    db: Session = Depends(get_db),
    _username: str = Depends(check_admin),
):
    """Обновление товара из HTML-формы (POST)"""
    product = db.query(Product).filter(Product.id == product_id).first()
    if not product:
        raise HTTPException(status_code=404, detail="Товар не найден")

    product.name = name
    product.description = description
    product.price = price
    product.image_url = image_url
    product.is_available = (is_available == "on")

    db.commit()
    return RedirectResponse(url="/admin/products", status_code=303)


@router.post("/products/{product_id}/delete")
async def delete_product(
    product_id: int,
    db: Session = Depends(get_db),
    _username: str = Depends(check_admin),
):
    """Удаление товара из HTML-формы (POST)"""
    product = db.query(Product).filter(Product.id == product_id).first()
    if not product:
        raise HTTPException(status_code=404, detail="Товар не найден")

    db.query(OrderItem).filter(OrderItem.product_id == product_id).delete()
    db.delete(product)
    db.commit()
    return RedirectResponse(url="/admin/products", status_code=303)


@router.post("/orders/{order_id}/delete")
async def delete_order(
    order_id: int,
    db: Session = Depends(get_db),
    _username: str = Depends(check_admin),
):
    """Удаление заказа из HTML-формы (POST)"""
    order = db.query(Order).filter(Order.id == order_id).first()
    if not order:
        raise HTTPException(status_code=404, detail="Заказ не найден")

    db.query(OrderItem).filter(OrderItem.order_id == order_id).delete()
    db.delete(order)
    db.commit()
    return RedirectResponse(url="/admin/orders", status_code=303)


@router.post("/orders/{order_id}/status")
async def update_order_status(
    order_id: int,
    status: str = Form(...),  # "done" / "new" / "cancelled"
    db: Session = Depends(get_db),
    _username: str = Depends(check_admin),
):
    """Смена статуса заказа из HTML-формы (POST)"""
    order = db.query(Order).filter(Order.id == order_id).first()
    if not order:
        raise HTTPException(status_code=404, detail="Заказ не найден")

    # Валидация: разрешаем только известные статусы
    allowed = {"new", "done", "cancelled"}
    if status not in allowed:
        raise HTTPException(status_code=400, detail="Недопустимый статус")

    order.status = status
    db.commit()
    return RedirectResponse(url="/admin/orders", status_code=303)
