import re
from fastapi import APIRouter, Depends, HTTPException, Form, Request
from fastapi.responses import RedirectResponse
from fastapi.security import OAuth2PasswordRequestForm
from fastapi.templating import Jinja2Templates
from sqlalchemy.orm import Session
from datetime import timedelta
from app.database import get_db
from app.models import User
from app.security import (
    get_password_hash,
    verify_password,
    create_access_token,
    ACCESS_TOKEN_EXPIRE_MINUTES,
)

router = APIRouter(tags=["auth"])
templates = Jinja2Templates(directory="templates")


def normalize_phone(raw: str) -> str:
    """
    Приводит телефон к формату +7XXXXXXXXXX.
    Принимает: '8(999)123-45-67', '+7 999 123 45 67', '79991234567' и т.п.
    """
    digits = re.sub(r"\D", "", raw)

    if len(digits) == 11 and digits.startswith("8"):
        digits = "7" + digits[1:]
    elif len(digits) == 10:
        digits = "7" + digits
    elif len(digits) == 9:
        digits = "7" + digits

    if len(digits) != 11 or not digits.startswith("7"):
        raise HTTPException(
            status_code=400,
            detail="Некорректный номер телефона. Введите 10-11 цифр.",
        )
    return f"+{digits}"


@router.post("/register")
async def register_user(
    request: Request,
    username: str = Form(...),
    password: str = Form(...),
    phone: str = Form(...),
    db: Session = Depends(get_db),
):
    """Регистрация нового пользователя"""
    # Проверка уникальности логина
    db_user = db.query(User).filter(User.username == username).first()
    if db_user:
        return templates.TemplateResponse(
            request=request,
            name="register.html",
            status_code=400,
            context={
                "error": "Пользователь с таким логином уже существует",
                "username": username,
            },
        )

    # Валидация
    if len(username) < 2:
        return templates.TemplateResponse(
            request=request,
            name="register.html",
            status_code=400,
            context={"error": "Логин должен быть минимум 2 символа"},
        )

    if len(password) < 6:
        return templates.TemplateResponse(
            request=request,
            name="register.html",
            status_code=400,
            context={"error": "Пароль должен быть минимум 6 символов"},
        )

    # Нормализация телефона
    try:
        normalized_phone = normalize_phone(phone)
    except HTTPException as e:
        return templates.TemplateResponse(
            request=request,
            name="register.html",
            status_code=400,
            context={"error": e.detail},
        )

    # Создаём пользователя
    new_user = User(
        username=username,
        hashed_password=get_password_hash(password),
        phone=normalized_phone,
        is_admin=False,
    )
    db.add(new_user)
    db.commit()

    return RedirectResponse(url="/login?registered=1", status_code=303)


@router.post("/login")
async def login_user(
    request: Request,
    form_data: OAuth2PasswordRequestForm = Depends(),
    db: Session = Depends(get_db),
):
    """Вход пользователя и установка JWT-токена в httpOnly-cookie"""
    user = db.query(User).filter(User.username == form_data.username).first()

    # Если пользователя нет ИЛИ пароль не совпал — возвращаем форму с ошибкой
    if not user or not verify_password(form_data.password, user.hashed_password):
        return templates.TemplateResponse(
            request=request,
            name="login.html",
            status_code=401,
            context={
                "error": "Неверный логин или пароль",
                "username": form_data.username,  # сохраняем введённый логин
                "registered": 0,
            },
        )

    # Всё ок — создаём токен
    access_token_expires = timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    access_token = create_access_token(
        data={"sub": user.username},
        expires_delta=access_token_expires,
    )

    # Админа — в админку, обычного клиента — на главную
    redirect_url = "/admin/products" if user.is_admin else "/"
    response = RedirectResponse(url=redirect_url, status_code=303)
    response.set_cookie(
        key="access_token",
        value=f"Bearer {access_token}",
        httponly=True,
        max_age=1800,
        samesite="lax",
    )
    return response
