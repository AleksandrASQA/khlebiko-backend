"""
Главный модуль приложения FastAPI.

Определяет:
- Экземпляр приложения
- Подключение статики и шаблонов
- Публичные роуты (главная, меню, о нас, новости, контакты)
- Зависимость для получения текущего пользователя
"""
from fastapi import (
    FastAPI,          # Основной класс приложения
    Depends,          # Внедрение зависимостей
    Request,          # Объект запроса
)
from fastapi.staticfiles import StaticFiles  # Раздача статики
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.models import Product, User
from app.security import (
    get_token_from_cookie,
    SECRET_KEY,
    ALGORITHM,
)
from app.routers import auth, orders, admin
from jose import jwt, JWTError
from app.templates import templates


# Создание приложения
app = FastAPI(
    title="Пекарня Хлебико",
    redoc_url=None,
)

# Подключаем статику (CSS, JS, изображения)
app.mount("/static", StaticFiles(directory="static"), name="static")

# Регистрируем роутеры
app.include_router(auth.router, tags=["auth"])
app.include_router(orders.router, tags=["orders"])
app.include_router(admin.router, prefix="/admin", tags=["admin"])


# Получение текущего пользователя
async def get_optional_user(
    token: str = Depends(get_token_from_cookie),
    db: AsyncSession = Depends(get_db),
):
    """
    Зависимость для получения текущего пользователя.

    Используется на публичных страницах для отображения кнопок
    "Войти/Выйти" в шапке.
    """
    if not token:
        return None

    # Отрезаем префикс "Bearer "
    if token.startswith("Bearer "):
        token = token[7:]

    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        username = payload.get("sub")
        result = await db.execute(
            select(User).where(User.username == username)
        )
        return result.scalar_one_or_none()
    except JWTError:
        return None


# Главная страница
@app.get("/")
async def home(
    request: Request,
    user: User = Depends(get_optional_user),
):
    """
    Главная страница сайта.

    Показывает:
    - Кнопки "Войти/Регистрация" или "Мои заказы/Выйти"
    - Кнопку "Админка" если пользователь - админ.
    """
    return templates.TemplateResponse(
        request=request,
        name="index.html",
        context={
            "username": user.username if user else None,
            "is_admin": bool(user and user.is_admin),
        },
    )


# Страница меню
@app.get("/menu")
async def menu_page(
    request: Request,
    user: User = Depends(get_optional_user),
    db: AsyncSession = Depends(get_db),
):
    """
    Страница каталога товаров.

    Показывает все доступные товары.
    """
    result = await db.execute(
        select(Product)
        .where(Product.is_available)
        .order_by(Product.price.desc())
    )
    products = result.scalars().all()

    return templates.TemplateResponse(
        request=request,
        name="menu.html",
        context={
            "products": products,
            "username": user.username if user else None,
            "is_admin": bool(user and user.is_admin),
        },
    )


# Страница входа
@app.get("/login")
async def login_page(request: Request, registered: int = 0):
    """
    Страница авторизации.

    Параметр registered=1 показывает сообщение
    "Регистрация успешна" после регистрации.
    """
    return templates.TemplateResponse(
        request=request,
        name="login.html",
        context={"registered": registered},
    )


# Страница регистрации
@app.get("/register")
async def register_page(request: Request):
    """Страница регистрации нового пользователя."""
    return templates.TemplateResponse(
        request=request,
        name="register.html",
        context={},
    )


# Страница 'О нас'
@app.get("/about")
async def about_page(request: Request, user: User = Depends(get_optional_user)):
    """Страница 'О нас'."""
    return templates.TemplateResponse(
        request=request,
        name="about.html",
        context={
            "username": user.username if user else None,
            "is_admin": bool(user and user.is_admin),
        },
    )


# Страница 'Новости'
@app.get("/news")
async def news_page(request: Request, user: User = Depends(get_optional_user)):
    """Страница 'Новости'."""
    return templates.TemplateResponse(
        request=request,
        name="news.html",
        context={
            "username": user.username if user else None,
            "is_admin": bool(user and user.is_admin),
        },
    )


# Страница 'Контакты'
@app.get("/contacts")
async def contacts_page(request: Request, user: User = Depends(get_optional_user)):
    """Страница 'Контакты'."""
    return templates.TemplateResponse(
        request=request,
        name="contacts.html",
        context={
            "username": user.username if user else None,
            "is_admin": bool(user and user.is_admin),
        },
    )
