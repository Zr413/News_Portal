# Маршрутизация WebSocket-соединений для приложения чата
# Аналог urls.py, но для WebSocket-протокола
from django.urls import re_path
from . import consumers

# Список WebSocket URL-шаблонов
websocket_urlpatterns = [
    # ws://hostname/ws/chat/<room_name>/
    # room_name — имя комнаты, передаётся в ChatConsumer через scope
    re_path(r'ws/chat/(?P<room_name>\w+)/$', consumers.ChatConsumer.as_asgi()),
]
