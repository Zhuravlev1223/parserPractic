from django.db import models
from django.utils import timezone


class Article(models.Model):
    """Модель для хранения статей с новостного сайта"""
    title = models.CharField(max_length=500, verbose_name='Заголовок')
    url = models.URLField(verbose_name='Ссылка на статью')
    description = models.TextField(blank=True, null=True, verbose_name='Описание')
    published_date = models.DateTimeField(default=timezone.now, verbose_name='Дата публикации')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='Дата создания')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='Дата обновления')
    
    class Meta:
        verbose_name = 'Статья'
        verbose_name_plural = 'Статьи'
        ordering = ['-published_date']
        indexes = [
            models.Index(fields=['-published_date']),
            models.Index(fields=['title']),
        ]
    
    def __str__(self):
        return f"{self.title[:50]}..." if len(self.title) > 50 else self.title


class ParseTask(models.Model):
    """Модель для хранения конфигураций парсинга"""
    STATUS_CHOICES = [
        ('pending', 'В ожидании'),
        ('running', 'Выполняется'),
        ('completed', 'Завершено'),
        ('failed', 'Ошибка'),
    ]
    
    name = models.CharField(max_length=100, verbose_name='Название задачи')
    url = models.URLField(verbose_name='URL для парсинга')
    is_active = models.BooleanField(default=True, verbose_name='Активна')
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending', verbose_name='Статус')
    depth = models.PositiveIntegerField(default=1, verbose_name='Глубина обхода')
    max_articles = models.PositiveIntegerField(default=30, verbose_name='Максимум статей')
    last_run = models.DateTimeField(null=True, blank=True, verbose_name='Последний запуск')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='Дата создания')
    
    class Meta:
        verbose_name = 'Задача парсинга'
        verbose_name_plural = 'Задачи парсинга'
        ordering = ['-created_at']
    
    def __str__(self):
        return f"{self.name} ({self.get_status_display()})"
