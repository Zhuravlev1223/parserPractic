from django.contrib import admin
from django.utils.html import format_html
from django.urls import reverse
from django.utils.safestring import mark_safe
from django.contrib import messages
from django.http import HttpResponse
from django.shortcuts import redirect

from .models import Article, ParseTask
from .services.parser import run_parser


@admin.register(Article)
class ArticleAdmin(admin.ModelAdmin):
    list_display = [
        'title_preview', 
        'published_date', 
        'created_at',
        'view_link'
    ]
    list_filter = ['published_date', 'created_at']
    search_fields = ['title', 'description', 'url']
    readonly_fields = ['created_at', 'updated_at']
    date_hierarchy = 'published_date'
    
    fieldsets = (
        ('Основная информация', {
            'fields': ('title', 'url', 'description')
        }),
        ('Даты', {
            'fields': ('published_date', 'created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )
    
    def title_preview(self, obj):
        """Превью заголовка"""
        if len(obj.title) > 50:
            return f"{obj.title[:50]}..."
        return obj.title
    title_preview.short_description = 'Заголовок'
    
    def view_link(self, obj):
        """Ссылка на просмотр статьи"""
        return format_html(
            '<a href="{}" target="_blank">🔗 Открыть</a>',
            obj.url
        )
    view_link.short_description = 'Ссылка'
    
    def get_queryset(self, request):
        """Оптимизация запросов"""
        return super().get_queryset(request).select_related()


@admin.register(ParseTask)
class ParseTaskAdmin(admin.ModelAdmin):
    list_display = [
        'name', 
        'status_display', 
        'is_active',
        'last_run',
        'created_at',
        'run_button'
    ]
    list_filter = ['status', 'is_active', 'created_at', 'last_run']
    search_fields = ['name', 'url']
    readonly_fields = ['created_at']
    
    fieldsets = (
        ('Основная информация', {
            'fields': ('name', 'url', 'is_active')
        }),
        ('Настройки парсинга', {
            'fields': ('depth', 'max_articles')
        }),
        ('Статус выполнения', {
            'fields': ('status', 'last_run', 'created_at'),
            'classes': ('collapse',)
        }),
    )
    
    def status_display(self, obj):
        """Цветной статус"""
        colors = {
            'pending': 'orange',
            'running': 'blue', 
            'completed': 'green',
            'failed': 'red'
        }
        color = colors.get(obj.status, 'gray')
        return format_html(
            '<span style="color: {}; font-weight: bold;">● {}</span>',
            color,
            obj.get_status_display()
        )
    status_display.short_description = 'Статус'
    status_display.admin_order_field = 'status'
    
    def run_button(self, obj):
        """Кнопка запуска парсинга"""
        if obj.is_active:
            return format_html(
                '<a class="button" href="{}" style="background: #417690; color: white; padding: 5px 10px; text-decoration: none; border-radius: 3px;">▶️ Запустить</a>',
                reverse('run_parser_task', args=[obj.id])
            )
        return "Неактивна"
    run_button.short_description = 'Действия'
    
    def run_parser_task(self, request, task_id):
        """Запуск парсинга для конкретной задачи"""
        try:
            result = run_parser(task_id)
            if result['success']:
                messages.success(
                    request, 
                    f"✅ {result['message']} "
                    f"(Найдено: {result['articles_found']}, "
                    f"Сохранено: {result['articles_saved']})"
                )
            else:
                messages.error(request, f"❌ {result['message']}")
        except Exception as e:
            messages.error(request, f"💥 Ошибка: {str(e)}")
        
        return redirect('admin:parser_app_parsetask_changelist')
    
    # Регистрируем действие для массового запуска
    actions = ['run_selected_tasks']
    
    def run_selected_tasks(self, request, queryset):
        """Массовый запуск выбранных задач"""
        successful = 0
        failed = 0
        
        for task in queryset:
            if task.is_active:
                try:
                    result = run_parser(task.id)
                    if result['success']:
                        successful += 1
                    else:
                        failed += 1
                except Exception:
                    failed += 1
            else:
                failed += 1
        
        if successful > 0:
            messages.success(request, f"✅ Успешно выполнено задач: {successful}")
        if failed > 0:
            messages.warning(request, f"⚠️ Задач с ошибками: {failed}")
    
    run_selected_tasks.short_description = "▶️ Запустить выбранные задачи парсинга"
    
    # Добавляем URL для запуска
    def get_urls(self):
        """Добавляем кастомные URL"""
        from django.urls import path
        urls = super().get_urls()
        custom_urls = [
            path(
                '<int:task_id>/run/',
                self.admin_site.admin_view(self.run_parser_task),
                name='run_parser_task',
            ),
        ]
        return custom_urls + urls
