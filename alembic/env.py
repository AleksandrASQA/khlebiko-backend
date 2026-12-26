"""
Конфигурация Alembic для асинхронной базы данных.

В async-режиме нужно использовать run_sync() для выполнения
миграций, так как Alembic по умолчанию синхронный.
"""
from logging.config import fileConfig
from sqlalchemy import pool
from sqlalchemy.ext.asyncio import async_engine_from_config
from alembic import context
import asyncio

# Импортируем метаданные моделей
from app.models import Base

# Конфигурация Alembic
config = context.config
if config.config_file_name is not None:
    fileConfig(config.config_file_name)

target_metadata = Base.metadata


# Синхронная миграция (для offline-режима)
def run_migrations_offline() -> None:
    """Запуск миграций в 'offline' режиме."""
    url = config.get_main_option("sqlalchemy.url")
    context.configure(
        url=url,
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
    )
    with context.begin_transaction():
        context.run_migrations()


# Функция для выполнения миграций
def do_run_migrations(connection):
    """Выполнение миграций через переданное соединение."""
    context.configure(connection=connection, target_metadata=target_metadata)
    with context.begin_transaction():
        context.run_migrations()


# Асинхронная миграция (для online-режима)
def run_migrations_online() -> None:
    """
    Запуск миграций в 'online' режиме с async-движком.

    Используем run_sync() для выполнения синхронных операций
    Alembic в асинхронном контексте.
    """
    # Создаём асинхронный движок из конфига
    connectable = async_engine_from_config(
        config.get_section(config.config_ini_section, {}),
        prefix="sqlalchemy.",
        poolclass=pool.NullPool,
    )

    # Асинхронная функция для выполнения миграций
    async def run_async_migrations():
        async with connectable.connect() as connection:
            # run_sync() позволяет вызывать синхронный код
            await connection.run_sync(do_run_migrations)
        await connectable.dispose()

    # Запускаем асинхронную функцию
    asyncio.run(run_async_migrations())


# Выбор режима миграции
if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
