# WebSocket-потребитель (consumer) для обработки чата в реальном времени
# Django Channels использует асинхронные потребители для WebSocket-соединений
import json
from channels.generic.websocket import AsyncWebsocketConsumer
from channels.db import database_sync_to_async
from django.contrib.auth.models import User
from .models import ChatRoom, ChatMessage


class ChatConsumer(AsyncWebsocketConsumer):
    """
    Асинхронный WebSocket-потребитель для комнаты чата.

    Жизненный цикл соединения:
    1. connect()   — пользователь открыл WebSocket
    2. receive()   — пользователь отправил сообщение
    3. chat_message() — рассылка сообщения всем участникам комнаты
    4. disconnect() — пользователь закрыл вкладку / потерял соединение
    """

    async def connect(self):
        """Обрабатывает новое WebSocket-подключение."""
        # Получаем имя комнаты из URL-маршрута (routing.py)
        self.room_name = self.scope['url_route']['kwargs']['room_name']
        # Формируем уникальное имя группы каналов для данной комнаты
        # Channels использует группы для рассылки всем участникам комнаты
        self.room_group_name = f'chat_{self.room_name}'

        # Добавляем этот канал в группу комнаты
        await self.channel_layer.group_add(
            self.room_group_name,
            self.channel_name
        )

        # Подтверждаем WebSocket-соединение
        await self.accept()

        # Отправляем последние 50 сообщений новому участнику как история
        messages = await self.get_last_messages(self.room_name)
        for msg in messages:
            await self.send(text_data=json.dumps({
                'type': 'history',         # тип события — история
                'message': msg['content'],
                'username': msg['username'],
                'timestamp': msg['timestamp'],
            }))

    async def disconnect(self, close_code):
        """Вызывается при закрытии WebSocket-соединения."""
        # Убираем канал из группы комнаты, чтобы не получать лишние сообщения
        await self.channel_layer.group_discard(
            self.room_group_name,
            self.channel_name
        )

    async def receive(self, text_data):
        """Получает сообщение от WebSocket-клиента и рассылает его всем."""
        # Декодируем JSON из текстового фрейма
        data = json.loads(text_data)
        message = data.get('message', '').strip()

        # Игнорируем пустые сообщения
        if not message:
            return

        # Получаем текущего пользователя из scope (установлен middleware)
        user = self.scope['user']

        # Если пользователь не авторизован — отказываем в отправке
        if not user.is_authenticated:
            await self.send(text_data=json.dumps({
                'type': 'error',
                'message': 'Необходимо войти в систему для отправки сообщений.'
            }))
            return

        # Сохраняем сообщение в базу данных (синхронная операция через обёртку)
        await self.save_message(user, self.room_name, message)

        # Рассылаем сообщение всем подключённым участникам комнаты
        await self.channel_layer.group_send(
            self.room_group_name,
            {
                'type': 'chat_message',    # имя метода-обработчика ниже
                'message': message,
                'username': user.username,
            }
        )

    async def chat_message(self, event):
        """
        Получает событие из группы (от group_send) и отправляет его клиенту.
        Этот метод вызывается для каждого участника комнаты.
        """
        # Отправляем сообщение конкретному WebSocket-клиенту
        await self.send(text_data=json.dumps({
            'type': 'message',
            'message': event['message'],
            'username': event['username'],
        }))

    @database_sync_to_async
    def save_message(self, user, room_name, content):
        """
        Синхронная операция сохранения сообщения в БД,
        обёрнутая в database_sync_to_async для безопасного вызова из async-кода.
        """
        # Получаем или создаём комнату с таким именем
        room, _ = ChatRoom.objects.get_or_create(name=room_name)
        # Создаём запись сообщения
        return ChatMessage.objects.create(room=room, user=user, content=content)

    @database_sync_to_async
    def get_last_messages(self, room_name, count=50):
        """
        Возвращает последние `count` сообщений из комнаты
        в формате, удобном для JSON-сериализации.
        """
        try:
            room = ChatRoom.objects.get(name=room_name)
        except ChatRoom.DoesNotExist:
            # Комната ещё не существует — история пуста
            return []

        # Берём последние 50 сообщений, сортируем по времени
        messages = ChatMessage.objects.filter(room=room).select_related('user').order_by('-timestamp')[:count]
        # Разворачиваем список, чтобы старые сообщения шли первыми
        result = []
        for msg in reversed(list(messages)):
            result.append({
                'content': msg.content,
                'username': msg.user.username,
                'timestamp': msg.timestamp.strftime('%d.%m.%Y %H:%M'),
            })
        return result
