"""
Роуты для регистрации и авторизации пользователей.

- Все функции объявлены как async def
- await db.execute() для выполнения запросов
- await db.commit() для сохранения изменений
"""
import re

from datetime import timedelta
from fastapi import (
    APIRouter,
    Depends,
    Request,
    Form,
)
from fastapi.responses import RedirectResponse
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.models import User
from app.security import (
    get_password_hash,            # Хэширование пароля
    verify_password,              # Проверка пароля
    create_access_token,          # Создание JWT-токена
    ACCESS_TOKEN_EXPIRE_MINUTES,  # Время жизни токена
)
from app.templates import templates


router = APIRouter()  # Создаём роутер

# Регулярное выражение для валидации телефона
# Допускает форматы: +7XXXXXXXXXX, 8XXXXXXXXXX, +7 (XXX) XXX-XX-XX, 8-XXX-XXX-XX-XX
PHONE_PATTERN = re.compile(
    r'^(\+7|8)?[\s\-]?\(?\d{3}\)?[\s\-]?\d{3}[\s\-]?\d{2}[\s\-]?\d{2}$'
)


def normalize_phone(phone: str) -> str:
    """
    Нормализует телефон к формату +7XXXXXXXXXX.
    Если номер начинается с 8 — заменяет на +7.
    Удаляет все нецифровые символы, кроме ведущего +.
    """
    # Удаляем всё, кроме цифр и ведущего +
    cleaned = re.sub(r'[^\d+]', '', phone)

    # Если начинается с 8, заменяем на +7
    if cleaned.startswith('8'):
        cleaned = '+7' + cleaned[1:]
    elif cleaned.startswith('7') and not cleaned.startswith('+7'):
        cleaned = '+7' + cleaned[1:]
    elif not cleaned.startswith('+7'):
        cleaned = '+7' + cleaned
    return cleaned


def validate_phone(phone: str) -> bool:
    """Проверяет, что телефон соответствует допустимому формату."""
    if not phone:
        return False
    # Убираем пробелы, скобки, дефисы для проверки
    digits_only = re.sub(r'[^\d]', '', phone)
    # Должно быть 10 или 11 цифр (11 если с 7/8)
    if len(digits_only) not in (10, 11):
        return False
    # Если 11 цифр — первая должна быть 7 или 8
    if len(digits_only) == 11 and digits_only[0] not in ('7', '8'):
        return False
    return True


# Регистрация пользователя
@router.post("/register")
async def register_user(
    request: Request,
    username: str = Form(...),
    phone: str = Form(...),
    password: str = Form(...),
    db: AsyncSession = Depends(get_db),
):
    """
    Регистрация нового пользователя.
    Валидация:
    - Логин минимум 2 символа
    - Пароль минимум 6 символов
    - Логин должен быть уникальным

    При успехе: редирект на /login?registered=1
    При ошибке: возврат на форму с сообщением
    """
    # Валидация длины логина
    if len(username) < 2:
        return templates.TemplateResponse(
            request=request,
            name="register.html",
            status_code=400,
            context={
                "error": "Логин должен быть не короче 2 символов",
                "username": username,
            },
        )

    # Валидация длины пароля
    if len(password) < 6:
        return templates.TemplateResponse(
            request=request,
            name="register.html",
            status_code=400,
            context={
                "error": "Пароль должен быть не короче 6 символов",
                "username": username,
            },
        )

    # Валидация телефона
    if not validate_phone(phone):
        return templates.TemplateResponse(
            request=request, name="register.html", status_code=400,
            context={
                "error": "Неверный формат телефона. Пример: +7 (999) 123-45-67",
                "username": username,
            },
        )

    # Нормализация телефона перед сохранением
    phone = normalize_phone(phone)

    # Проверяем, не занят ли логин
    result = await db.execute(select(User).where(User.username == username))
    if result.scalar_one_or_none():
        return templates.TemplateResponse(
            request=request, name="register.html", status_code=400,
            context={"error": "Логин уже занят", "username": username},
        )

    user = User(
        username=username,
        hashed_password=get_password_hash(password),
        phone=phone,
    )
    db.add(user)
    await db.commit()
    return RedirectResponse(url="/login?registered=1", status_code=303)


# Вход пользователя
@router.post("/login")
async def login_user(
    request: Request,
    username: str = Form(...),
    password: str = Form(...),
    db: AsyncSession = Depends(get_db),
):
    """
    Авторизация пользователя.
    Проверяем логин и пароль.
    При успехе: создаём JWT-токен, сохраняем в cookie, редирект по роли.
    При ошибке: возврат на форму с сообщением.
    """
    # Ищем пользователя по логину
    result = await db.execute(
        select(User).where(User.username == username)
    )
    user = result.scalar_one_or_none()

    # Проверяем существование и пароль
    if not user or not verify_password(password, user.hashed_password):
        return templates.TemplateResponse(
            request=request,
            name="login.html",
            status_code=401,
            context={
                "error": "Неверный логин или пароль",
                "username": username,
            },
        )

    # Создаём JWT-токен
    access_token = create_access_token(
        data={"sub": user.username},
        expires_delta=timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES),
    )

    # Определяем, куда редиректить
    redirect_url = "/admin/products" if user.is_admin else "/"

    # Создаём ответ с редиректом
    response = RedirectResponse(url=redirect_url, status_code=303)

    # Сохраняем токен в httpOnly-cookie (защита от XSS)
    response.set_cookie(
        key="access_token",
        value=f"Bearer {access_token}",
        httponly=True,
        max_age=1800,
        samesite="lax",
    )
    return response


# Выход пользователя
@router.get("/logout")
async def logout_user():
    """
    Выход пользователя из системы.
    Удаляет cookie с JWT-токеном и редиректит на главную.
    """
    response = RedirectResponse(url="/", status_code=303)
    response.delete_cookie(
        key="access_token",
        path="/",
    )
    return response
