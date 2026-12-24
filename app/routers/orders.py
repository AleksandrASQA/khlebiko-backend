from fastapi import APIRouter, Depends, HTTPException, Form, Request, Cookie
from fastapi.responses import RedirectResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy.orm import Session
from jose import jwt, JWTError
from app.database import get_db
from app.models import Product, Order, OrderItem, User
from app.security import SECRET_KEY, ALGORITHM

router = APIRouter(tags=["orders"])
templates = Jinja2Templates(directory="templates")


def get_username_from_cookie(access_token: str = Cookie(None)) -> str | None:
    """Достаёт username из cookie (если токен валидный)"""
    if not access_token:
        return None
    try:
        if access_token.startswith("Bearer "):
            access_token = access_token[7:]
        payload = jwt.decode(access_token, SECRET_KEY, algorithms=[ALGORITHM])
        return payload.get("sub")
    except JWTError:
        return None


def require_auth(username: str = Depends(get_username_from_cookie)):
    """Требует авторизацию. Если токена нет — редирект на /login"""
    if not username:
        raise HTTPException(status_code=302, headers={"Location": "/login"})
    return username


@router.get("/order/success")
async def order_success(request: Request, order_id: int):
    """Страница подтверждения заказа"""
    return templates.TemplateResponse(
        request=request,
        name="success.html",
        context={"order_id": order_id},
    )


@router.get("/my-orders")
async def my_orders(
    request: Request,
    db: Session = Depends(get_db),
    username: str = Depends(require_auth),
):
    """Страница 'Мои заказы' — только для авторизованных"""
    user = db.query(User).filter(User.username == username).first()
    if not user:
        raise HTTPException(status_code=404, detail="Пользователь не найден")

    # Загружаем заказы с позициями (eager loading через joinedload)
    from sqlalchemy.orm import joinedload

    orders = (
        db.query(Order)
        .options(joinedload(Order.items).joinedload(OrderItem.product))
        .filter(Order.user_id == user.id)
        .order_by(Order.created_at.desc())
        .all()
    )

    return templates.TemplateResponse(
        request=request,
        name="my_orders.html",
        context={"orders": orders, "username": username},
    )


@router.get("/order/{product_id}")
async def order_page(
    request: Request,
    product_id: int,
    db: Session = Depends(get_db),
    username: str = Depends(require_auth),
):
    """Страница оформления заказа (только для авторизованных)"""
    product = db.query(Product).filter(Product.id == product_id).first()
    if not product:
        raise HTTPException(status_code=404, detail="Товар не найден")

    user = db.query(User).filter(User.username == username).first()
    return templates.TemplateResponse(
        request=request,
        name="order.html",
        context={"product": product, "username": username, "user": user},
    )


@router.post("/order/{product_id}")
async def submit_order(
    product_id: int,
    address: str = Form(""),
    quantity: int = Form(1),
    db: Session = Depends(get_db),
    username: str = Depends(require_auth),
):
    """Обработка формы заказа"""
    product = db.query(Product).filter(Product.id == product_id).first()
    if not product:
        raise HTTPException(status_code=404, detail="Товар не найден")

    user = db.query(User).filter(User.username == username).first()
    if not user:
        raise HTTPException(status_code=404, detail="Пользователь не найден")

    total_price = product.price * quantity
    new_order = Order(
        customer_name=user.username,
        customer_phone=user.phone or "+7 (000) 000-00-00",
        address=address if address else None,
        total_price=total_price,
        status="new",
        user_id=user.id,
    )
    db.add(new_order)
    db.commit()
    db.refresh(new_order)

    order_item = OrderItem(
        order_id=new_order.id,
        product_id=product.id,
        quantity=quantity,
        price_at_order=product.price,
    )
    db.add(order_item)
    db.commit()

    return RedirectResponse(
        url=f"/order/success?order_id={new_order.id}", status_code=303
    )
