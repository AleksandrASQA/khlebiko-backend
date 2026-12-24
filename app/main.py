from fastapi import FastAPI, Request, Depends, Cookie
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from sqlalchemy.orm import Session
from jose import jwt, JWTError
from app.database import get_db
from app.models import Product, User
from app.routers import auth, orders, admin
from app.security import SECRET_KEY, ALGORITHM

app = FastAPI(
    title="Пекарня Хлебико API",
    description="API для управления пекарней: меню, заказы, авторизация",
    version="1.0.0",
)

app.mount("/static", StaticFiles(directory="static"), name="static")
templates = Jinja2Templates(directory="templates")


# Подключаем роуты
app.include_router(auth.router)
app.include_router(orders.router)
app.include_router(admin.router)


# Вспомогательная функция: читаем username из cookie
def get_current_user(
    access_token: str = Cookie(None),
    db: Session = Depends(get_db),
):
    """
    Достаёт пользователя из cookie с JWT-токеном.
    Возвращает объект User или None (если не авторизован / токен битый).
    """
    if not access_token:
        return None
    try:
        if access_token.startswith("Bearer "):
            access_token = access_token[7:]
        payload = jwt.decode(access_token, SECRET_KEY, algorithms=[ALGORITHM])
        username = payload.get("sub")
        if not username:
            return None
    except JWTError:
        return None
    return db.query(User).filter(User.username == username).first()


@app.get("/")
async def home(
    request: Request,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    """Главная страница"""
    products = db.query(Product).filter(Product.is_available).order_by(Product.id).all()
    return templates.TemplateResponse(
        request=request,
        name="index.html",
        context={
            "products": products,
            "username": user.username if user else None,
            "is_admin": bool(user and user.is_admin),
        },
    )


@app.get("/menu")
async def menu_page(
    request: Request,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    """Страница меню"""
    products = db.query(Product).filter(Product.is_available).order_by(Product.price.desc()).all()
    return templates.TemplateResponse(
        request=request,
        name="menu.html",
        context={
            "products": products,
            "username": user.username if user else None,
            "is_admin": bool(user and user.is_admin),
        },
    )


@app.get("/about")
async def about_page(request: Request, user: User = Depends(get_current_user)):
    """Страница 'О нас'"""
    return templates.TemplateResponse(
        request=request,
        name="about.html",
        context={
            "username": user.username if user else None,
            "is_admin": bool(user and user.is_admin),
        },
    )


@app.get("/news")
async def news_page(request: Request, user: User = Depends(get_current_user)):
    """Страница новостей"""
    return templates.TemplateResponse(
        request=request,
        name="news.html",
        context={
            "username": user.username if user else None,
            "is_admin": bool(user and user.is_admin),
        },
    )


@app.get("/contacts")
async def contacts_page(request: Request, user: User = Depends(get_current_user)):
    """Страница 'Контакты'"""
    return templates.TemplateResponse(
        request=request,
        name="contacts.html",
        context={
            "username": user.username if user else None,
            "is_admin": bool(user and user.is_admin),
        },
    )


@app.get("/login")
async def login_page(request: Request, registered: int = 0):
    """Страница авторизации"""
    return templates.TemplateResponse(
        request=request, name="login.html", context={"registered": registered}
    )


@app.get("/register")
async def register_page(request: Request):
    """Страница регистрации"""
    return templates.TemplateResponse(request=request, name="register.html")
