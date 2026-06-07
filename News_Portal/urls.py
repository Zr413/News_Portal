# Главный файл URL-маршрутизации проекта News_Portal
# Здесь подключаются маршруты всех приложений
from django.contrib import admin
from django.urls import path, include
from drf_yasg import openapi
from drf_yasg.views import get_schema_view
from rest_framework import routers

from news import views

# Регистрируем ViewSet-ы DRF — они автоматически создают URL для CRUD-операций
router = routers.DefaultRouter()
router.register(r'news', views.NewsViewset)        # /api/news/
router.register(r'user', views.UserViewset)        # /api/user/
router.register(r'author', views.AuthorViewset)    # /api/author/
router.register(r'categories', views.CategoriesViewset)  # /api/categories/

# Конфигурация Swagger UI для документации API
schema_view = get_schema_view(
    openapi.Info(
        title="News Portal API",
        default_version='v1',
        description="REST API для Новостного портала",
        terms_of_service="https://www.google.com/policies/terms/",
        contact=openapi.Contact(email="admin@news-portal.ru"),
        license=openapi.License(name="BSD License"),
    ),
    public=True,
    permission_classes=(),
)

urlpatterns = [
    # Интернационализация — смена языка интерфейса
    path('i18n/', include('django.conf.urls.i18n')),
    # Панель администратора Django
    path('admin/', admin.site.urls),
    # Плоские страницы (About, Contact и т.д.)
    path('pages/', include('django.contrib.flatpages.urls')),
    # Основные маршруты новостей (список, детали, CRUD)
    path('', include('news.urls')),
    # Маршруты для статей (создание/редактирование статей)
    path('article/', include('news.urls')),
    # Аутентификация через django-allauth (вход, регистрация, OAuth)
    path("accounts/", include("allauth.urls")),
    # Чат в реальном времени для подписчиков
    path('chat/', include('chat.urls')),
    # Swagger — интерактивная документация API
    path('swagger/', schema_view.with_ui('swagger', cache_timeout=0), name='schema-swagger-ui'),
    # REST API маршруты
    path('api/', include(router.urls), name='api'),
]
