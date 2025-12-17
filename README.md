# HN News Parser

Веб-парсер для автоматического сбора и анализа новостей с платформы Hacker News

[![Django](https://img.shields.io/badge/Django-4.2.7-092E20?style=flat-square&logo=django)](https://www.djangoproject.com/)
[![DRF](https://img.shields.io/badge/Django%20Rest%20Framework-3.14.0-FF1709?style=flat-square&logo=django)](https://www.django-rest-framework.org/)
[![Python](https://img.shields.io/badge/Python-3.8+-3776AB?style=flat-square&logo=python)](https://www.python.org/)
[![License](https://img.shields.io/badge/License-MIT-green.svg?style=flat-square)](LICENSE)
---

### Установка

```bash
# Клонирование репозитория
git clone <repository-url>
cd parserPractic

# Установка зависимостей
pip install -r requirements.txt

# Инициализация базы данных
python manage.py makemigrations
python manage.py migrate

# Создание администратора
python manage.py createsuperuser
```

### Запуск

```bash
# Запуск development сервера
python manage.py runserver

# Открыть в браузере
open http://127.0.0.1:8000
```
---
### Параметры запросов

```bash
# Фильтрация и поиск
?search=python&date_from=2024-01-01&date_to=2024-01-31
?ordering=-published_date&page=2
```

---
###  Командная строка

```bash
# Создание и запуск задачи по умолчанию
python manage.py runparser --create-default-task

# Запуск конкретной задачи
python manage.py runparser --task-id 1

# Запуск всех активных задач
python manage.py runparser

# Просмотр статистики
python manage.py runparser --stats
```
### REST API примеры

```bash
# Получение последних статей
curl -X GET "http://127.0.0.1:8000/api/v1/articles/latest/" \
     -H "Accept: application/json"

# Запуск парсинга
curl -X POST "http://127.0.0.1:8000/api/v1/parse-tasks/1/run/" \
     -H "Content-Type: application/json"

# Поиск статей
curl -X GET "http://127.0.0.1:8000/api/v1/articles/?search=AI"
```
---
###  **Парсер**
```python
class HackerNewsParser:
    """Основной класс для парсинга Hacker News"""
    
    def __init__(self):
        self.session = requests.Session()
        self.parser = BeautifulSoup()
    
    def parse_articles(self, task_config):
        """Парсинг статей согласно конфигурации"""
        pass
    
    def save_articles(self, articles):
        """Сохранение через Django ORM"""
        pass
```
```bash
# Запуск тестов
python manage.py test

# Проверка кода
flake8 .

# Форматирование кода
black .

# Создание миграций
python manage.py makemigrations
```