"""
ASGI-конфигурация для проекта News_Portal.

Django Channels расширяет стандартный ASGI, добавляя поддержку WebSocket.
Маршрутизация разделена:
  - HTTP-запросы → стандартное Django-приложение
  - WebSocket-запросы → обработчики чата (consumers.py)

Подробнее: https://channels.readthedocs.io/en/stable/
"""
import os
from django.core.asgi import get_asgi_application
from channels.routing import ProtocolTypeRouter, URLRouter
from channels.auth import AuthMiddlewareStack
import chat.routing

# Указываем модуль настроек Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'News_Portal.settings')

# Инициализируем стандартное Django-приложение для HTTP
django_asgi_app = get_asgi_application()

# ProtocolTypeRouter — главный маршрутизатор ASGI
# Разделяет трафик по типу протокола
application = ProtocolTypeRouter({
    # HTTP-протокол → стандартный обработчик Django
    'http': django_asgi_app,

    # WebSocket-протокол → обработчики чата
    # AuthMiddlewareStack добавляет информацию о пользователе из сессии
    # в scope WebSocket-соединения (аналог request.user для HTTP)
    'websocket': AuthMiddlewareStack(
        URLRouter(
            # Импортируем URL-шаблоны WebSocket из приложения чата
            chat.routing.websocket_urlpatterns
        )
    ),
})
