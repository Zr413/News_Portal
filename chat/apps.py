# Конфигурация приложения чата
from django.apps import AppConfig


class ChatConfig(AppConfig):
    # Тип поля по умолчанию для первичного ключа
    default_auto_field = 'django.db.models.BigAutoField'
    # Имя приложения
    name = 'chat'
    # Человекочитаемое имя для панели администратора
    verbose_name = 'Чат'
