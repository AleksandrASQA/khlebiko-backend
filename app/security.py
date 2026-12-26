"""
Модуль безопасности для работы с паролями и JWT-токенами.

Функции:
- Хэширование паролей через bcrypt
- Создание и проверка JWT-токенов
- Извлечение токена из httpOnly-cookie
"""
from datetime import datetime, timedelta
from typing import Optional

from jose import jwt, JWTError
from passlib.context import CryptContext
from fastapi import Cookie
from dotenv import load_dotenv

import os


load_dotenv()

# Секретный ключ для подписи JWT-токенов
SECRET_KEY = os.getenv("SECRET_KEY", "fallback-secret-key")

# Алгоритм шифрования JWT
ALGORITHM = "HS256"

# Время жизни токена в минутах (30 минут)
ACCESS_TOKEN_EXPIRE_MINUTES = 30


# Хэширование паролей
# Создаём контекст для bcrypt
# schemes=["bcrypt"] - используем алгоритм bcrypt
# bcrypt_rounds=12 - количество раундов хэширования (чем больше, тем медленнее, но безопаснее)
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")


def get_password_hash(password: str) -> str:
    """
    Хэширует пароль через bcrypt.

    Пример:
        get_password_hash("secret123")
        '$2b$12$KIXxG8qZ5J5J5J5J5J5J5uHqYvXzKqYvXzKqYvXzKqYvXzKqYvXz'
    """
    return pwd_context.hash(password)


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """
    Проверяет соответствие пароля хэшу.
    """
    return pwd_context.verify(plain_password, hashed_password)


# Работа с JWT-токенами
def create_access_token(
    data: dict,
    expires_delta: Optional[timedelta] = None
) -> str:
    """
    Создаёт JWT-токен с данными и временем истечения.

    Args:
        data: Данные для кодирования в токене (обычно {"sub": username})
        expires_delta: Время жизни токена. Если None, используется ACCESS_TOKEN_EXPIRE_MINUTES

    Returns:
        JWT-токен (строка)

    Пример:
        create_access_token({"sub": "admin"}, timedelta(minutes=30))
        'eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...'
    """
    to_encode = data.copy()

    # Устанавливаем время истечения
    if expires_delta:
        expire = datetime.utcnow() + expires_delta
    else:
        expire = datetime.utcnow() + timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)

    # Добавляем время истечения в payload
    to_encode.update({"exp": expire})

    # Кодируем токен
    encoded_jwt = jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)

    return encoded_jwt


# Извлечение токена из cookie
def get_token_from_cookie(
    access_token: Optional[str] = Cookie(None)
) -> Optional[str]:
    """
    Извлекает JWT-токен из httpOnly-cookie.

    FastAPI автоматически читает cookie с именем access_token.
    Если cookie отсутствует, возвращает None.

    Args:
        access_token: Значение cookie access_token (автоматически передаётся FastAPI)

    Returns:
        Токен (строка) или None если cookie отсутствует

    Важно:
        Токен в cookie хранится с префиксом "Bearer " для совместимости
        с заголовком Authorization. При декодировании JWT нужно отрезать
        этот префикс.
    """
    return access_token


# Вспомогательная функция для декодирования токена
def decode_token(token: str) -> Optional[dict]:
    """
    Декодирует JWT-токен и возвращает payload.

    Args:
        token: JWT-токен (с префиксом "Bearer " или без)

    Returns:
        Payload токена (dict) или None если токен невалидный

    Пример:
        decode_token("Bearer eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...")
        {"sub": "admin", "exp": 1234567890}
    """
    # Отрезаем префикс "Bearer ", если он есть
    if token.startswith("Bearer "):
        token = token[7:]

    try:
        # Декодируем токен
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        return payload
    except JWTError:
        # Токен невалидный или истёк
        return None
