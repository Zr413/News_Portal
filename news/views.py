# Представления (views) для приложения новостей
# Каждый класс или функция отвечает за одну страницу или действие
import logging
from datetime import datetime

import django_filters
import pytz
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.contrib.auth.mixins import (LoginRequiredMixin,
                                        PermissionRequiredMixin,
                                        UserPassesTestMixin)
from django.core.cache import cache
from django.http import HttpResponseRedirect, JsonResponse
from django.shortcuts import redirect, render, get_object_or_404
from django.urls import reverse_lazy
from django.utils import timezone
from django.views.generic import (ListView, DetailView,
                                  CreateView, UpdateView,
                                  DeleteView)
from rest_framework import viewsets, status, permissions
from rest_framework.response import Response
from rest_framework.views import APIView
from drf_yasg.utils import swagger_auto_schema
from drf_yasg.views import get_schema_view
from drf_yasg import openapi

from .filters import NewsFilter
from .forms import NewsForm, CommentForm
from .models import News, Author, Categories, Comment

# Логгер для записи событий этого модуля
logger = logging.getLogger(__name__)

from news.serializers import *


# ==================== НОВОСТИ ====================

class NewsList(ListView):
    """Главная страница: список всех новостей и статей с фильтрацией."""
    model = News
    ordering = '-time'
    template_name = 'news.html'
    context_object_name = 'articleviews'
    # Количество новостей на одной странице
    paginate_by = 4

    def get_queryset(self):
        # Применяем фильтры из GET-параметров запроса
        queryset = super().get_queryset()
        self.filterset = NewsFilter(self.request.GET, queryset)
        return self.filterset.qs

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['filterset'] = self.filterset
        context['next_sale'] = None
        # Передаём текущее время с учётом часового пояса пользователя
        context['current_time'] = timezone.localtime(timezone.now())
        # Список всех часовых поясов для выпадающего меню
        context['timezones'] = pytz.common_timezones
        return context

    def post(self, request):
        # Сохраняем выбранный пользователем часовой пояс в сессии
        request.session['django_timezone'] = request.POST.get('timezone', 'UTC')
        return redirect('/')


class NewsDetail(DetailView):
    """Страница одной новости или статьи с комментариями."""
    model = News
    template_name = 'new.html'
    context_object_name = 'art_views'

    def get_object(self, *args, **kwargs):
        # Пытаемся получить объект из кэша, чтобы не делать запрос к БД
        obj = cache.get(f'product-{self.kwargs["pk"]}', None)
        if not obj:
            # Если в кэше нет — запрашиваем из БД и сохраняем в кэш
            obj = super().get_object(queryset=self.queryset)
            cache.set(f'product-{self.kwargs["pk"]}', obj)
        return obj

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['current_time'] = timezone.localtime(timezone.now())
        context['timezones'] = pytz.common_timezones
        # Передаём все комментарии к данной новости
        context['comments'] = Comment.objects.filter(
            news=self.object
        ).select_related('user').order_by('time')
        # Форма для добавления нового комментария
        context['comment_form'] = CommentForm()
        return context

    def post(self, request, pk=None):
        # Обработка POST-запроса: смена часового пояса или добавление комментария
        if 'timezone' in request.POST:
            request.session['django_timezone'] = request.POST['timezone']
            return redirect('/')
        return redirect('news-details', pk=pk)


class NewsCreate(LoginRequiredMixin, PermissionRequiredMixin, CreateView):
    """Создание новости. Требует авторизации и права news.add_news."""
    permission_required = ('news.add_news',)
    raise_exception = True
    form_class = NewsForm
    model = News
    template_name = 'news_create.html'

    def form_valid(self, form):
        # Автоматически назначаем текущего пользователя автором
        form.instance.author = self.request.user.author
        logger.info(f"Создана новость: {form.instance.title} пользователем {self.request.user}")
        return super().form_valid(form) and HttpResponseRedirect('/')

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['current_time'] = timezone.localtime(timezone.now())
        context['timezones'] = pytz.common_timezones
        return context


class NewsUpdate(LoginRequiredMixin, UserPassesTestMixin, UpdateView):
    """Редактирование новости. Доступно только автору публикации."""
    form_class = NewsForm
    model = News
    template_name = 'news_edit.html'

    def form_valid(self, form):
        # Сбрасываем кэш для этой новости после изменения
        cache.delete(f'product-{self.kwargs["pk"]}')
        form.instance.author = self.request.user.author
        return super().form_valid(form) and HttpResponseRedirect('/')

    def test_func(self):
        # Проверяем, что редактирует именно автор, а не другой пользователь
        post = self.get_object()
        return self.request.user.author == post.author

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['current_time'] = timezone.localtime(timezone.now())
        context['timezones'] = pytz.common_timezones
        return context


class NewsDelete(LoginRequiredMixin, PermissionRequiredMixin, UserPassesTestMixin, DeleteView):
    """Удаление новости. Доступно только автору с правом news.delete_news."""
    permission_required = ('news.delete_news',)
    model = News
    template_name = 'news_delete.html'
    success_url = reverse_lazy('news_list')

    def test_func(self):
        # Только автор может удалить свою публикацию
        post = self.get_object()
        return self.request.user.author == post.author

    def form_valid(self, form):
        # Удаляем запись из кэша при удалении новости
        cache.delete(f'product-{self.kwargs["pk"]}')
        return super().form_valid(form)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['current_time'] = timezone.localtime(timezone.now())
        context['timezones'] = pytz.common_timezones
        return context


class NewsSearch(ListView):
    """Поиск и фильтрация новостей по заголовку, автору, дате."""
    model = News
    template_name = 'news_search.html'
    context_object_name = 'articlesearch'
    ordering = ['-time']
    paginate_by = 4

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['filterset'] = self.filterset
        # Текущее время в UTC для отображения в шаблоне
        context['time_now'] = datetime.utcnow()
        context['current_time'] = timezone.localtime(timezone.now())
        context['timezones'] = pytz.common_timezones
        return context

    def get_queryset(self):
        queryset = super().get_queryset()
        self.filterset = NewsFilter(self.request.GET, queryset)
        return self.filterset.qs

    def post(self, request):
        request.session['django_timezone'] = request.POST.get('timezone', 'UTC')
        return redirect('/')


# ==================== СТАТЬИ ====================

class ArticleCreate(LoginRequiredMixin, PermissionRequiredMixin, CreateView):
    """Создание статьи. Тип контента автоматически устанавливается как ARTICLE."""
    permission_required = ('news.add_news',)
    raise_exception = True
    form_class = NewsForm
    model = News
    template_name = 'article_create.html'

    def form_valid(self, form):
        form.instance.author = self.request.user.author
        # Принудительно устанавливаем тип "Статья"
        form.instance.article_or_news = News.ARTICLE
        return super().form_valid(form) and HttpResponseRedirect('/')

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['current_time'] = timezone.localtime(timezone.now())
        context['timezones'] = pytz.common_timezones
        return context


class ArticleUpdate(LoginRequiredMixin, PermissionRequiredMixin, UserPassesTestMixin, UpdateView):
    """Редактирование статьи. Только автор может вносить изменения."""
    permission_required = ('news.change_news',)
    form_class = NewsForm
    model = News
    template_name = 'article_edit.html'

    def form_valid(self, form):
        cache.delete(f'product-{self.kwargs["pk"]}')
        form.instance.author = self.request.user.author
        return super().form_valid(form) and HttpResponseRedirect('/')

    def test_func(self):
        post = self.get_object()
        return self.request.user.author == post.author

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['current_time'] = timezone.localtime(timezone.now())
        context['timezones'] = pytz.common_timezones
        return context


class ArticleDelete(LoginRequiredMixin, PermissionRequiredMixin, UserPassesTestMixin, DeleteView):
    """Удаление статьи."""
    permission_required = ('news.delete_news',)
    model = News
    template_name = 'article_delete.html'
    success_url = reverse_lazy('news_list')

    def test_func(self):
        post = self.get_object()
        return self.request.user.author == post.author

    def form_valid(self, form):
        cache.delete(f'product-{self.kwargs["pk"]}')
        return super().form_valid(form)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['current_time'] = timezone.localtime(timezone.now())
        context['timezones'] = pytz.common_timezones
        return context


# ==================== КАТЕГОРИИ ====================

class CategoriListView(ListView):
    """Список новостей выбранной категории."""
    model = News
    template_name = 'categori_list.html'
    context_object_name = 'categori_news_list'

    def get_queryset(self):
        # Получаем категорию по ID из URL или возвращаем 404
        self.new_cat = get_object_or_404(Categories, id=self.kwargs['pk'])
        return News.objects.filter(new_cat=self.new_cat).order_by('-time')

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        # Проверяем, подписан ли текущий пользователь на эту категорию
        context['is_not_subscriber'] = self.request.user not in self.new_cat.subscribes.all()
        context['new_cat'] = self.new_cat
        context['current_time'] = timezone.localtime(timezone.now())
        context['timezones'] = pytz.common_timezones
        return context

    def post(self, request, pk=None):
        request.session['django_timezone'] = request.POST.get('timezone', 'UTC')
        return redirect('/')


@login_required
def subscrib(request, pk):
    """Подписка на категорию. Только для авторизованных пользователей."""
    user = request.user
    subscribes = get_object_or_404(Categories, id=pk)
    subscribes.subscribes.add(user)

    message = 'Вы успешно подписались на категорию'
    return render(request, 'subscribe.html', {'categori': subscribes, 'message': message})


# ==================== КОММЕНТАРИИ ====================

@login_required
def add_comment(request, pk):
    """Добавление комментария к новости. POST-запрос от формы на странице новости."""
    # Получаем новость или возвращаем 404
    news_item = get_object_or_404(News, pk=pk)

    if request.method == 'POST':
        form = CommentForm(request.POST)
        if form.is_valid():
            # Создаём комментарий, но не сохраняем — нужно добавить связи
            comment = form.save(commit=False)
            comment.news = news_item
            comment.user = request.user
            comment.save()
            # Сбрасываем кэш страницы новости, чтобы показать новый комментарий
            cache.delete(f'product-{pk}')
            messages.success(request, 'Комментарий добавлен.')
        else:
            messages.error(request, 'Ошибка при добавлении комментария.')

    # После добавления возвращаем на страницу новости
    return redirect('news-details', pk=pk)


# ==================== ЛАЙКИ / ДИЗЛАЙКИ ====================

@login_required
def news_like(request, pk):
    """Лайк новости — увеличивает рейтинг на 1."""
    news_item = get_object_or_404(News, pk=pk)
    news_item.like()
    # Сбрасываем кэш, чтобы обновлённый рейтинг был виден сразу
    cache.delete(f'product-{pk}')
    return redirect('news-details', pk=pk)


@login_required
def news_dislike(request, pk):
    """Дизлайк новости — уменьшает рейтинг на 1."""
    news_item = get_object_or_404(News, pk=pk)
    news_item.dislike()
    cache.delete(f'product-{pk}')
    return redirect('news-details', pk=pk)


@login_required
def comment_like(request, pk):
    """Лайк комментария."""
    comment = get_object_or_404(Comment, pk=pk)
    comment.like()
    return redirect('news-details', pk=comment.news.pk)


@login_required
def comment_dislike(request, pk):
    """Дизлайк комментария."""
    comment = get_object_or_404(Comment, pk=pk)
    comment.dislike()
    return redirect('news-details', pk=comment.news.pk)


# ==================== REST API ====================

class NewsViewset(viewsets.ModelViewSet):
    """API для работы с новостями. Поддерживает фильтрацию по автору и категории."""
    queryset = News.objects.all()
    serializer_class = NewsSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        queryset = News.objects.all()
        # Фильтр по ID автора: /api/news/?auth_id=1
        auth_id = self.request.query_params.get('auth_id', None)
        # Фильтр по ID категории: /api/news/?news_categories=2
        news_id = self.request.query_params.get('news_categories', None)
        if auth_id is not None:
            queryset = queryset.filter(author_id=auth_id)
        if news_id is not None:
            queryset = queryset.filter(new_cat=news_id)
        return queryset


class UserViewset(viewsets.ModelViewSet):
    """API для управления пользователями."""
    queryset = User.objects.all().filter(is_active=True)
    serializer_class = UserSerializer
    filter_backends = [django_filters.rest_framework.DjangoFilterBackend]
    filterset_fields = ["username", "email"]


class AuthorViewset(viewsets.ModelViewSet):
    """API для управления авторами. Удаление — мягкое (is_active=False)."""
    queryset = Author.objects.all().filter(is_active=True)
    serializer_class = AuthorSerializer
    filter_backends = [django_filters.rest_framework.DjangoFilterBackend]
    filterset_fields = ["full_name"]

    def destroy(self, request, pk, format=None):
        # Мягкое удаление: не удаляем из БД, а помечаем как неактивного
        instance = self.get_object()
        instance.is_active = False
        instance.save()
        return Response(status=status.HTTP_204_NO_CONTENT)


class CategoriesViewset(viewsets.ModelViewSet):
    """API для управления категориями. Удаление — мягкое."""
    queryset = Categories.objects.all().filter(is_active=True)
    serializer_class = CategoriesSerializer
    filter_backends = [django_filters.rest_framework.DjangoFilterBackend]
    filterset_fields = ["title"]

    def destroy(self, request, pk, format=None):
        instance = self.get_object()
        instance.is_active = False
        instance.save()
        return Response(status=status.HTTP_204_NO_CONTENT)
