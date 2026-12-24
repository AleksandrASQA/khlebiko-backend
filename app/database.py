from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, DeclarativeBase
from dotenv import load_dotenv
import os

# Загружаем переменные из .env
load_dotenv()

# Формируем URL подключения (синхронный драйвер psycopg2)
DATABASE_URL = (
    f"postgresql+psycopg2://{os.getenv('POSTGRES_USER', 'bakery_user')}"
    f":{os.getenv('POSTGRES_PASSWORD', 'bakery_password')}"
    f"@{os.getenv('POSTGRES_HOST', 'localhost')}"
    f":{os.getenv('POSTGRES_PORT', '5433')}"
    f"/{os.getenv('POSTGRES_DB', 'bakery_db')}"
)

# Создаём синхронный движок
engine = create_engine(DATABASE_URL, echo=False, pool_pre_ping=True)

# Фабрика сессий
SessionLocal = sessionmaker(bind=engine, autocommit=False, autoflush=False)


# Базовый класс для всех моделей
class Base(DeclarativeBase):
    pass


# Функция-зависимость для получения сессии БД (используется в роутах)
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
