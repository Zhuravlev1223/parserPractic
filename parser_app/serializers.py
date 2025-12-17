from rest_framework import serializers
from django.utils import timezone
from .models import Article, ParseTask


class ArticleSerializer(serializers.ModelSerializer):
    """Сериализатор для статей"""
    
    class Meta:
        model = Article
        fields = [
            'id',
            'title', 
            'url',
            'description',
            'published_date',
            'created_at',
            'updated_at'
        ]
        read_only_fields = ['id', 'created_at', 'updated_at']
    
    def validate_url(self, value):
        """Валидация URL"""
        if not value.startswith(('http://', 'https://')):
            raise serializers.ValidationError(
                "URL должен начинаться с http:// или https://"
            )
        return value
    
    def validate_title(self, value):
        """Валидация заголовка"""
        if len(value.strip()) < 5:
            raise serializers.ValidationError(
                "Заголовок должен содержать минимум 5 символов"
            )
        return value.strip()


class ParseTaskSerializer(serializers.ModelSerializer):
    """Сериализатор для задач парсинга"""
    
    class Meta:
        model = ParseTask
        fields = [
            'id',
            'name',
            'url', 
            'is_active',
            'status',
            'depth',
            'max_articles',
            'last_run',
            'created_at'
        ]
        read_only_fields = ['id', 'status', 'last_run', 'created_at']
    
    def validate_url(self, value):
        """Валидация URL"""
        if not value.startswith(('http://', 'https://')):
            raise serializers.ValidationError(
                "URL должен начинаться с http:// или https://"
            )
        return value
    
    def validate_depth(self, value):
        """Валидация глубины обхода"""
        if value < 1 or value > 10:
            raise serializers.ValidationError(
                "Глубина обхода должна быть от 1 до 10"
            )
        return value
    
    def validate_max_articles(self, value):
        """Валидация максимального количества статей"""
        if value < 1 or value > 100:
            raise serializers.ValidationError(
                "Максимальное количество статей должно быть от 1 до 100"
            )
        return value
