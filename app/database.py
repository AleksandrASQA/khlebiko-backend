"""
Модуль настройки подключения к базе данных (asyncpg).
"""
import os
from dotenv import load_dotenv
from sqlalchemy.ext.asyncio import (
    create_async_engine,
    async_sessionmaker,
    AsyncSession,
)
from sqlalchemy.orm import DeclarativeBase

# Загружаем .env ДО чтения переменных
load_dotenv(override=True)

# URL подключения к базе данных
DATABASE_URL = (
    f"postgresql+asyncpg://{os.getenv('POSTGRES_USER', 'bakery_user')}"
    f":{os.getenv('POSTGRES_PASSWORD', 'secret123')}"
    f"@{os.getenv('POSTGRES_HOST', 'localhost')}"
    f":{os.getenv('POSTGRES_PORT', '5433')}"
    f"/{os.getenv('POSTGRES_DB', 'bakery_db')}"
)

# Создание асинхронного движка
engine = create_async_engine(DATABASE_URL, echo=False, pool_pre_ping=True)

# Фабрика асинхронных сессий
async_session_maker = async_sessionmaker(
    engine,
    class_=AsyncSession,      # Используем асинхронную сессию
    expire_on_commit=False    # Не инвалидировать объекты после commit
)


# Базовый класс для моделей
class Base(DeclarativeBase):
    """
    Все модели (User, Product, Order) наследуются от него.
    """
    pass


# Зависимость для получения сессии БД
async def get_db():
    """
    Асинхронный генератор, который создаёт и закрывает сессию БД.
    Используется через Depends(get_db) в роутах.
    """
    async with async_session_maker() as session:
        yield session
