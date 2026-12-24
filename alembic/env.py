from logging.config import fileConfig
from alembic import context
from dotenv import load_dotenv
from app.database import Base
import os

# Загружаем переменные из .env (локально) или из окружения контейнера (в Docker)
load_dotenv()

# Alembic Config object
config = context.config

# ========================================
# ВАЖНО: явно устанавливаем URL из переменных окружения
# Это переопределяет значение из alembic.ini
# ========================================
DATABASE_URL = (
    f"postgresql+psycopg2://{os.getenv('POSTGRES_USER', 'bakery_user')}"
    f":{os.getenv('POSTGRES_PASSWORD', 'bakery_password')}"
    f"@{os.getenv('POSTGRES_HOST', 'localhost')}"
    f":{os.getenv('POSTGRES_PORT', '5433')}"
    f"/{os.getenv('POSTGRES_DB', 'bakery_db')}"
)
config.set_main_option("sqlalchemy.url", DATABASE_URL)

# Настройка логирования
if config.config_file_name is not None:
    fileConfig(config.config_file_name)

# Метаданные для autogenerate
target_metadata = Base.metadata


def run_migrations_offline() -> None:
    """Run migrations in 'offline' mode."""
    url = config.get_main_option("sqlalchemy.url")
    context.configure(
        url=url,
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
    )

    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online() -> None:
    """Run migrations in 'online' mode."""
    from app.database import engine

    connectable = engine

    with connectable.connect() as connection:
        context.configure(
            connection=connection, target_metadata=target_metadata
        )

        with context.begin_transaction():
            context.run_migrations()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
