# URL-маршруты приложения новостей и статей
from django.urls import path
from .views import (NewsList, NewsDetail,
                    NewsCreate, NewsUpdate,
                    NewsDelete, NewsSearch,
                    ArticleCreate, ArticleUpdate,
                    ArticleDelete, CategoriListView,
                    subscrib, add_comment,
                    news_like, news_dislike,
                    comment_like, comment_dislike)

urlpatterns = [
    # Главная страница — список всех новостей с пагинацией
    path('', NewsList.as_view(), name='news_list'),
    # Детальная страница одной новости/статьи
    path('<int:pk>/', NewsDetail.as_view(), name='news-details'),
    # Создание новой новости (требует прав news.add_news)
    path('create/', NewsCreate.as_view(), name='news_create'),
    # Редактирование новости (только автором)
    path('<int:pk>/edit/', NewsUpdate.as_view(), name='news_edit'),
    # Удаление новости (только автором)
    path('<int:pk>/delete/', NewsDelete.as_view(), name='news_delete'),
    # Страница поиска и фильтрации
    path('search/', NewsSearch.as_view(), name='news_search'),
    # Создание статьи (тип контента — ARTICLE)
    path('cre/', ArticleCreate.as_view(), name='article_create'),
    # Редактирование статьи
    path('<int:pk>/article-edit/', ArticleUpdate.as_view(), name='article_edit'),
    # Удаление статьи
    path('<int:pk>/article-del/', ArticleDelete.as_view(), name='article_delete'),
    # Список новостей выбранной категории
    path('categories/<int:pk>/', CategoriListView.as_view(), name='categori_list'),
    # Подписка на категорию (требует авторизации)
    path('categories/<int:pk>/subscribe/', subscrib, name='subscribe'),
    # Добавление комментария к новости
    path('<int:pk>/comment/', add_comment, name='add_comment'),
    # Лайк/дизлайк новости
    path('<int:pk>/like/', news_like, name='news_like'),
    path('<int:pk>/dislike/', news_dislike, name='news_dislike'),
    # Лайк/дизлайк комментария
    path('comment/<int:pk>/like/', comment_like, name='comment_like'),
    path('comment/<int:pk>/dislike/', comment_dislike, name='comment_dislike'),
]
