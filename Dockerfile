# ========================================
# Dockerfile для FastAPI приложения "Пекарня Хлебико"
# ========================================

# Базовый образ Python 3.12 (slim — минимальный размер)
FROM python:3.12-slim

# Метаданные
LABEL maintainer="your-email@example.com"
LABEL description="Backend для интернет-магазина пекарни на FastAPI"

# Рабочая директория внутри контейнера
WORKDIR /app

# Переменные окружения для Python
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1

# Копируем только requirements.txt сначала (для кэширования слоёв Docker)
COPY requirements.txt .

# Устанавливаем зависимости
RUN pip install --upgrade pip && \
    pip install -r requirements.txt

# Копируем весь код проекта
COPY . .

# Открываем порт, на котором работает uvicorn
EXPOSE 8000

# Скрипт запуска: применяем миграции и стартуем приложение
CMD ["sh", "-c", "alembic upgrade head && uvicorn app.main:app --host 0.0.0.0 --port 8000"]