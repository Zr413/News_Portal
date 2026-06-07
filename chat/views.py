# Представления (views) для отображения страниц чата
from django.contrib.auth.decorators import login_required
from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth.mixins import LoginRequiredMixin
from django.views.generic import ListView
from .models import ChatRoom, ChatMessage


class ChatRoomListView(LoginRequiredMixin, ListView):
    """
    Список всех активных комнат чата.
    Доступен только авторизованным пользователям.
    """
    model = ChatRoom
    template_name = 'chat/chat_list.html'
    context_object_name = 'rooms'

    def get_queryset(self):
        # Показываем только активные комнаты, отсортированные по имени
        return ChatRoom.objects.filter(is_active=True).order_by('name')


@login_required
def chat_room(request, room_name):
    """
    Страница конкретной комнаты чата.
    Создаёт комнату автоматически, если она ещё не существует.
    """
    # Получаем или создаём комнату по имени
    room, created = ChatRoom.objects.get_or_create(
        name=room_name,
        defaults={'description': f'Комната чата: {room_name}'}
    )

    # Если комната неактивна — перенаправляем на список комнат
    if not room.is_active:
        return redirect('chat_list')

    return render(request, 'chat/chat_room.html', {
        'room': room,
        'room_name': room_name,
    })


@login_required
def general_chat(request):
    """
    Перенаправление в общую комнату чата 'general'.
    Это главная точка входа для чата на сайте.
    """
    return chat_room(request, 'general')
