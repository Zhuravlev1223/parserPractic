from django.urls import path, include
from rest_framework.routers import DefaultRouter
from . import views

# Создаем роутер и регистрируем ViewSets
router = DefaultRouter()
router.register(r'articles', views.ArticleViewSet, basename='article')
router.register(r'parse-tasks', views.ParseTaskViewSet, basename='parsetask')

urlpatterns = [
    # API URLs
    path('api/v1/', include(router.urls)),
    
    # HTML страницы
    path('', views.home_view, name='home'),
    path('articles/', views.articles_list_view, name='articles_list'),
    path('articles/<int:pk>/', views.article_detail_view, name='article_detail'),
]
