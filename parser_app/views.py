from rest_framework import viewsets, status
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticatedOrReadOnly
from django_filters.rest_framework import DjangoFilterBackend
from django.utils import timezone
from django.db.models import Q

from .models import Article, ParseTask
from .serializers import ArticleSerializer, ParseTaskSerializer
from .services.parser import run_parser


class ArticleViewSet(viewsets.ModelViewSet):
    """
    API endpoint для работы со статьями.
    
    list: Получить список статей
    create: Создать новую статью  
    retrieve: Получить конкретную статью
    update: Обновить статью
    destroy: Удалить статью
    """
    queryset = Article.objects.all()
    serializer_class = ArticleSerializer
    permission_classes = [IsAuthenticatedOrReadOnly]
    filter_backends = [DjangoFilterBackend]
    filterset_fields = ['published_date']
    search_fields = ['title', 'description']
    ordering_fields = ['published_date', 'created_at', 'title']
    ordering = ['-published_date']
    
    def get_queryset(self):
        """
        Настраиваем queryset с оптимизацией запросов
        """
        queryset = super().get_queryset()
        
        # Фильтрация по дате публикации
        date_from = self.request.query_params.get('date_from')
        date_to = self.request.query_params.get('date_to')
        
        if date_from:
            try:
                from datetime import datetime
                date_from = datetime.strptime(date_from, '%Y-%m-%d')
                queryset = queryset.filter(published_date__date__gte=date_from)
            except ValueError:
                pass
        
        if date_to:
            try:
                from datetime import datetime
                date_to = datetime.strptime(date_to, '%Y-%m-%d')
                queryset = queryset.filter(published_date__date__lte=date_to)
            except ValueError:
                pass
        
        # Поиск по заголовку и описанию
        search = self.request.query_params.get('search')
        if search:
            queryset = queryset.filter(
                Q(title__icontains=search) | 
                Q(description__icontains=search)
            )
        
        return queryset.select_related()
    
    @action(detail=False, methods=['get'])
    def latest(self, request):
        """Получить последние 10 статей"""
        latest_articles = self.get_queryset()[:10]
        serializer = self.get_serializer(latest_articles, many=True)
        return Response(serializer.data)
    
    @action(detail=False, methods=['get'])
    def stats(self, request):
        """Получить статистику по статьям"""
        total_articles = Article.objects.count()
        today_articles = Article.objects.filter(
            published_date__date=timezone.now().date()
        ).count()
        week_articles = Article.objects.filter(
            published_date__date__gte=timezone.now().date() - timezone.timedelta(days=7)
        ).count()
        
        return Response({
            'total': total_articles,
            'today': today_articles,
            'this_week': week_articles,
            'last_updated': timezone.now()
        })


class ParseTaskViewSet(viewsets.ModelViewSet):
    """
    API endpoint для работы с задачами парсинга.
    
    list: Получить список задач
    create: Создать новую задачу
    retrieve: Получить конкретную задачу
    update: Обновить задачу
    destroy: Удалить задачу
    """
    queryset = ParseTask.objects.all()
    serializer_class = ParseTaskSerializer
    permission_classes = [IsAuthenticatedOrReadOnly]
    filter_backends = [DjangoFilterBackend]
    filterset_fields = ['status', 'is_active']
    search_fields = ['name', 'url']
    ordering_fields = ['created_at', 'last_run', 'name']
    ordering = ['-created_at']
    
    def get_queryset(self):
        """Настраиваем queryset с оптимизацией"""
        return super().get_queryset()
    
    @action(detail=True, methods=['post'])
    def run(self, request, pk=None):
        """Запустить парсинг для конкретной задачи"""
        try:
            task = self.get_object()
            if not task.is_active:
                return Response(
                    {'error': 'Задача неактивна'},
                    status=status.HTTP_400_BAD_REQUEST
                )
            
            result = run_parser(task.id)
            
            if result['success']:
                return Response({
                    'message': result['message'],
                    'articles_found': result['articles_found'],
                    'articles_saved': result['articles_saved'],
                    'execution_time': result['execution_time']
                })
            else:
                return Response(
                    {'error': result.get('error', result['message'])},
                    status=status.HTTP_500_INTERNAL_SERVER_ERROR
                )
                
        except Exception as e:
            return Response(
                {'error': f'Ошибка при запуске парсинга: {str(e)}'},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )
    
    @action(detail=False, methods=['post'])
    def run_all(self, request):
        """Запустить все активные задачи парсинга"""
        active_tasks = self.get_queryset().filter(is_active=True)
        results = []
        
        for task in active_tasks:
            try:
                result = run_parser(task.id)
                results.append({
                    'task_id': task.id,
                    'task_name': task.name,
                    'success': result['success'],
                    'message': result['message']
                })
            except Exception as e:
                results.append({
                    'task_id': task.id,
                    'task_name': task.name,
                    'success': False,
                    'message': f'Ошибка: {str(e)}'
                })
        
        successful = len([r for r in results if r['success']])
        failed = len(results) - successful
        
        return Response({
            'total_tasks': len(results),
            'successful': successful,
            'failed': failed,
            'results': results
        })
    
    @action(detail=False, methods=['get'])
    def stats(self, request):
        """Получить статистику по задачам"""
        total_tasks = ParseTask.objects.count()
        active_tasks = ParseTask.objects.filter(is_active=True).count()
        pending_tasks = ParseTask.objects.filter(status='pending').count()
        running_tasks = ParseTask.objects.filter(status='running').count()
        completed_tasks = ParseTask.objects.filter(status='completed').count()
        failed_tasks = ParseTask.objects.filter(status='failed').count()
        

        return Response({
            'total': total_tasks,
            'active': active_tasks,
            'status_breakdown': {
                'pending': pending_tasks,
                'running': running_tasks,
                'completed': completed_tasks,
                'failed': failed_tasks
            },
            'last_updated': timezone.now()
        })


# HTML Views для веб-интерфейса

from django.shortcuts import render, get_object_or_404
from django.core.paginator import Paginator
from django.http import Http404


def home_view(request):
    """Главная страница с статистикой и последними статьями"""
    # Получаем статистику
    total_articles = Article.objects.count()
    today_articles = Article.objects.filter(
        published_date__date=timezone.now().date()
    ).count()
    week_articles = Article.objects.filter(
        published_date__date__gte=timezone.now().date() - timezone.timedelta(days=7)
    ).count()
    total_tasks = ParseTask.objects.count()
    
    # Получаем последние 10 статей
    latest_articles = Article.objects.all()[:10]
    
    # Получаем активные задачи
    active_tasks = ParseTask.objects.filter(is_active=True)[:5]
    
    context = {
        'total_articles': total_articles,
        'today_articles': today_articles,
        'week_articles': week_articles,
        'total_tasks': total_tasks,
        'latest_articles': latest_articles,
        'active_tasks': active_tasks,
    }
    
    return render(request, 'home.html', context)


def articles_list_view(request):
    """Список всех статей с пагинацией"""
    articles_list = Article.objects.all()
    
    # Пагинация
    paginator = Paginator(articles_list, 10)  # 10 статей на страницу
    page_number = request.GET.get('page')
    articles = paginator.get_page(page_number)
    
    context = {
        'articles': articles,
    }
    
    return render(request, 'articles_list.html', context)


def article_detail_view(request, pk):
    """Детальный просмотр статьи"""
    article = get_object_or_404(Article, pk=pk)
    
    context = {
        'article': article,
    }
    
    return render(request, 'article_detail.html', context)
