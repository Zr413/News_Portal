# URL-маршруты для приложения чата
from django.urls import path
from . import views

urlpatterns = [
    # Главная страница чата — список всех комнат
    path('', views.ChatRoomListView.as_view(), name='chat_list'),
    # Общая комната чата — точка входа для всех пользователей
    path('general/', views.general_chat, name='general_chat'),
    # Конкретная комната по её имени
    path('<str:room_name>/', views.chat_room, name='chat_room'),
]
