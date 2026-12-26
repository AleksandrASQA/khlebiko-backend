# 🥐 Пекарня Хлебико — Интернет-магазин выпечки

Веб-приложение для управления пекарней с каталогом товаров, оформлением заказов и административной панелью.

## ✨ Функционал

### 🛒 Для клиентов
- **Каталог товаров** — просмотр выпечки с фильтрацией по наличию
- **Оформление заказа** — выбор товара, указание адреса доставки
- **История заказов** — страница "Мои заказы" с деталями покупок
- **Регистрация и авторизация** — создание аккаунта с валидацией телефона

### 🔧 Для администраторов
- **Управление товарами** — добавление, редактирование, удаление выпечки; флаг «В наличии»
- **Управление заказами** — просмотр всех заказов клиентов, смена статусов, удаление
- **REST API** — эндпоинт `/admin/api/orders` возвращает заказы в JSON (Pydantic-схемы)
- **Разграничение ролей** — только админы имеют доступ к панели управления

### 🛡 Безопасность
- **JWT-токены** в httpOnly-cookie для защиты от XSS
- **Хэширование паролей** через bcrypt
- **Валидация данных** на сервере и клиенте
- **Разграничение прав** — проверка роли `is_admin` при каждом запросе
- **Каскадные правила** — `ON DELETE SET NULL` для товаров (история заказов сохраняется), `delete-orphan` для позиций заказа

---

## 🚀 Технологии

| Категория | Технологии |
|-----------|-----------|
| **Backend** | FastAPI, SQLAlchemy 2.0 (`select()`, `Mapped`), Alembic |
| **База данных** | PostgreSQL 16 (asyncpg) |
| **Авторизация** | JWT (python-jose), bcrypt |
| **Шаблоны** | Jinja2, HTML5, CSS3 |
| **Контейнеризация** | Docker, Docker Compose |
| **Миграции** | Alembic (async-режим через `run_sync`) |
| **API документация** | Swagger UI (`/docs`), OpenAPI JSON (`/openapi.json`) |
| **Линтинг** | flake8 |

---

## 📁 Структура проекта

```
bakery-backend/
├── app/
│   ├── __init__.py
│   ├── main.py              # Точка входа, регистрация роутеров
│   ├── database.py           # Async engine + async_sessionmaker
│   ├── models.py             # ORM-модели (User, Product, Order, OrderItem)
│   ├── schemas.py            # Pydantic-схемы для REST API
│   ├── security.py           # JWT, bcrypt, извлечение токена из cookie
│   ├── templates.py          # Jinja2-шаблоны + фильтр msk
│   └── routers/
│       ├── __init__.py
│       ├── auth.py           # Регистрация, вход, выход
│       ├── orders.py         # Оформление заказов, «Мои заказы»
│       └── admin.py          # Админ-панель (CRUD товаров и заказов)
├── templates/                # Jinja2-шаблоны
│   ├── index.html            # Главная (лендинг)
│   ├── menu.html             # Каталог
│   ├── order.html            # Оформление заказа
│   ├── my_orders.html        # Мои заказы
│   ├── login.html            # Вход
│   ├── register.html         # Регистрация
│   ├── success.html          # Страница успеха
│   └── admin/                # Шаблоны админки
├── static/                   # Статика (CSS, изображения, шрифты)
├── alembic/                  # Миграции БД
├── .env                      # Переменные окружения (не коммитится)
├── .gitignore
├── .dockerignore
├── Dockerfile                # Образ приложения
├── docker-compose.yml        # Оркестрация: app + db + pgAdmin
├── requirements.txt          # Зависимости Python
├── seed.sql                  # Начальное наполнение БД (9 товаров)
└── README.md
```

---

## 🛠 Установка и запуск

### Требования
- Python 3.12+
- Docker и Docker Compose
- Git

### 1. Клонирование репозитория
```bash
git clone https://github.com/AleksandrASQA/khlebiko-backend.git
cd bakery-backend
```

### 2. Настpойка пepeменныx oкружения
```bash
Создай файл .env в кoрне пpoeктa:
POSTGRES_USER=bakery_user
POSTGRES_PASSWORD=secret123
POSTGRES_HOST=localhost
POSTGRES_PORT=5433
POSTGRES_DB=bakery_db
```

### 3. Зaпуск через Doсker Cοmрoѕе
```bash
# Собрать образы и запустить все сервисы
docker compose up --build

# Или в фоновом режиме
docker compose up -d --build

После запуска:
Приложение: http://localhost:8000
Swagger API: http://localhost:8000/docs
pgAdmin: http://localhost:5050 (логин: admin@khlebiko.ru,‍ пароль: admin)
```

### 4. Локальная разработка (без Dockеr для прилοжeния)
```bash
# Запустить только базу данных
docker compose up -d db pgadmin

# Создать виртуальное окружение
python -m venv venv
source venv/bin/activate  # Linux/Mac
.\venv\Scripts\activate  # Windows

# Установить зависимости
pip install -r requirements.txt

# Применить миграции
alembic upgrade head

# Запустить сервер разработки
uvicorn app.main:app --reload
```
### 5. Начальное наполнение БД
```bash
docker compose cp seed.sql db:/tmp/seed.sql
docker compose exec db psql -U bakery_user -d bakery_db -f /tmp/seed.sql
```

### 6. Создание администратора
1. Зарегистрируйся через сайт: http://localhost:8000/register (логин admin)
2. Сделай его администратором:
   ```bash
   docker compose exec db psql -U bakery_user -d bakery_db -c "UPDATE users SET is_admin = true WHERE username = 'admin';"
   ```
3. Войди через http://localhost:8000/login — попадёшь в админ-панель.

## 📡 API документация

FastAPI автоматически генерирует интерактивную документацию:

- **Swagger UI:** http://localhost:8000/docs
- **OpenAPI JSON:** http://localhost:8000/openapi.json

### Основные эндпоинты

| Метод | Путь | Описание |
|-------|------|----------|
| GET | `/` | Главная страница (лендинг) |
| GET | `/menu` | Меню товаров |
| GET | `/about` | О нас |
| GET | `/news` | Новости |
| GET | `/contacts` | Контакты |
| POST | `/register` | Регистрация |
| POST | `/login` | Вход |
| GET | `/logout` | Выход |
| GET | `/order/{product_id}` | Страница оформления заказа |
| POST | `/order/{product_id}` | Создание заказа |
| GET | `/order/success` | Страница успеха |
| GET | `/my-orders` | Мои заказы |
| GET | `/admin/products` | Список товаров (админ) |
| GET | `/admin/add-product` | Страница добавления товара |
| POST | `/admin/add-product` | Добавить товар |
| GET | `/admin/products/{id}/edit` | Страница редактирования товара |
| POST | `/admin/products/{id}` | Обновить товар |
| POST | `/admin/products/{id}/delete` | Удалить товар |
| GET | `/admin/orders` | Список заказов (админ) |
| POST | `/admin/orders/{id}/status` | Сменить статус заказа |
| POST | `/admin/orders/{id}/delete` | Удалить заказ |
| GET | `/admin/api/orders` | **REST API:** список заказов в JSON |

### Тестирование через Swagger

Открой http://localhost:8000/docs
Войди на сайте как админ
Скопируй значение cookie access_token (F12 → Application → Cookies)
В Swagger вставь токен в поле access_token (с префиксом Bearer или без)
Execute — получишь HTML-страницу или JSON (для /admin/api/orders)

---

## 🗄 База данных

### Модели

| Таблица | Описание |
|---------|----------|
| `users` | Пользователи (клиенты и администраторы) |
| `products` | Товары (выпечка) |
| `orders` | Заказы клиентов |
| `order_items` | Позиции в заказе (связь orders ↔ products) |

### Миграции

```bash
# Создать новую миграцию
alembic revision --autogenerate -m "описание изменений"

# Применить миграции
alembic upgrade head

# Откатить последнюю миграцию
alembic downgrade -1
```

### 🚀 Планы на будущее

- [ ] Корзина вместо одиночных заказов
- [ ] Онлайн-оплата (ЮKassa, CloudPayments)
- [ ] Email/SMS-уведомления о статусе заказа
- [ ] Тесты на pytest + httpx
- [ ] CI/CD через GitHub Actions
- [ ] Кэширование через Redis

### 👨‍💻 Автор

**Александр Аверин**  
Студент курса OTUS «Python Developer. Basic»  
Дипломный проект 2026

- GitHub: [github.com/AleksandrASQA](https://github.com/AleksandrASQA)
