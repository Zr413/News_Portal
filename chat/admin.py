# Регистрация моделей чата в панели администратора
from django.contrib import admin
from .models import ChatRoom, ChatMessage


@admin.register(ChatRoom)
class ChatRoomAdmin(admin.ModelAdmin):
    """Настройка отображения комнат чата в админке."""
    # Поля, отображаемые в списке комнат
    list_display = ('name', 'description', 'is_active', 'created_at')
    # Фильтр по статусу активности
    list_filter = ('is_active',)
    # Поиск по имени и описанию
    search_fields = ('name', 'description')
    # Возможность переключить активность прямо из списка
    list_editable = ('is_active',)


@admin.register(ChatMessage)
class ChatMessageAdmin(admin.ModelAdmin):
    """Настройка отображения сообщений чата в админке."""
    # Поля для списка сообщений
    list_display = ('room', 'user', 'content', 'timestamp')
    # Фильтр по комнате и пользователю
    list_filter = ('room', 'user')
    # Поиск по тексту сообщения
    search_fields = ('content', 'user__username')
    # Сортировка по времени — новые сначала
    ordering = ('-timestamp',)
