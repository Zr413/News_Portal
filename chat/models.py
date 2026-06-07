# Модели для системы чата в реальном времени
from django.db import models
from django.contrib.auth.models import User


class ChatRoom(models.Model):
    """
    Комната для чата — каждая комната имеет уникальное имя.
    Подписчики одной категории могут общаться в отдельной комнате.
    """
    # Уникальное имя комнаты (используется в URL и WebSocket)
    name = models.CharField(max_length=100, unique=True, verbose_name='Имя комнаты')
    # Описание комнаты — зачем она нужна
    description = models.TextField(blank=True, verbose_name='Описание')
    # Дата создания комнаты — заполняется автоматически
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='Создана')
    # Флаг активности: False — комната скрыта от пользователей
    is_active = models.BooleanField(default=True, verbose_name='Активна')

    class Meta:
        verbose_name = 'Комната чата'
        verbose_name_plural = 'Комнаты чата'
        ordering = ['name']

    def __str__(self):
        # Строковое представление для панели администратора
        return f'Комната: {self.name}'


class ChatMessage(models.Model):
    """
    Одно сообщение в чате.
    Хранит автора, текст и время отправки.
    """
    # Ссылка на комнату — при удалении комнаты удаляются все сообщения
    room = models.ForeignKey(
        ChatRoom,
        on_delete=models.CASCADE,
        related_name='messages',
        verbose_name='Комната'
    )
    # Ссылка на пользователя — автор сообщения
    user = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='chat_messages',
        verbose_name='Пользователь'
    )
    # Текст самого сообщения
    content = models.TextField(verbose_name='Сообщение')
    # Время отправки — заполняется автоматически при создании
    timestamp = models.DateTimeField(auto_now_add=True, verbose_name='Время')

    class Meta:
        verbose_name = 'Сообщение чата'
        verbose_name_plural = 'Сообщения чата'
        # Сортировка по времени: сначала старые сообщения
        ordering = ['timestamp']

    def __str__(self):
        # Укороченное представление для читаемости в админке
        return f'{self.user.username}: {self.content[:50]}'
