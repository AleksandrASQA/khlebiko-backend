"""
Модуль для инициализации Jinja2-шаблонов.

Вынесен отдельно, чтобы избежать циклического импорта:
main.py → routers → main.py (templates)
"""
from fastapi.templating import Jinja2Templates

# Создаём экземпляр шаблонов один раз
templates = Jinja2Templates(directory="templates")
