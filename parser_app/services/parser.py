import requests
from bs4 import BeautifulSoup
from django.utils import timezone
from django.core.exceptions import ValidationError
import logging
from typing import List, Dict, Optional
import time
from urllib.parse import urljoin, urlparse

from ..models import Article, ParseTask

# Настройка логгера
logger = logging.getLogger(__name__)


class HackerNewsParser:
    """Класс для парсинга новостей с Hacker News"""
    
    BASE_URL = "https://news.ycombinator.com/"
    
    def __init__(self):
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'
        })
    
    def parse_page(self, url: str = None) -> List[Dict]:
        """Парсит одну страницу Hacker News"""
        if url is None:
            url = self.BASE_URL
        
        try:
            logger.info(f"Начинаем парсинг страницы: {url}")
            response = self.session.get(url, timeout=10)
            response.raise_for_status()
            
            soup = BeautifulSoup(response.content, 'html.parser')
            articles = []
            
            # Ищем все элементы новостей
            story_links = soup.find_all('tr', class_='athing')
            
            for story in story_links[:30]:  # Берем максимум 30 статей
                try:
                    article_data = self._extract_article_data(story)
                    if article_data:
                        articles.append(article_data)
                except Exception as e:
                    logger.warning(f"Ошибка при извлечении данных статьи: {e}")
                    continue
            
            logger.info(f"Успешно извлечено {len(articles)} статей")
            return articles
            
        except requests.RequestException as e:
            logger.error(f"Ошибка при запросе к {url}: {e}")
            raise
        except Exception as e:
            logger.error(f"Неожиданная ошибка при парсинге: {e}")
            raise
    
    def _extract_article_data(self, story_element) -> Optional[Dict]:
        """Извлекает данные статьи из HTML элемента"""
        try:
            # Извлекаем заголовок и ссылку
            title_element = story_element.find('span', class_='titleline')
            if not title_element:
                return None
                
            link_element = title_element.find('a')
            if not link_element:
                return None
                
            title = link_element.get_text(strip=True)
            url = link_element.get('href', '')
            
            # Если ссылка относительная, делаем абсолютной
            if url and not url.startswith('http'):
                url = urljoin(self.BASE_URL, url)
            
            # Извлекаем метаданные (очки, автор, дата)
            subtext = story_element.find_next_sibling()
            if not subtext:
                return None
                
            # Поиск количества очков
            score_element = subtext.find('span', class_='score')
            score = 0
            if score_element:
                try:
                    score_text = score_element.get_text()
                    score = int(score_text.split()[0])
                except (ValueError, IndexError):
                    score = 0
            
            # Поиск автора
            author_element = subtext.find('a', href='/user?id=')
            author = 'Unknown'
            if author_element:
                author = author_element.get_text(strip=True)
            
            # Поиск времени публикации
            age_element = subtext.find('span', class_='age')
            published_date = timezone.now()  # По умолчанию текущее время
            if age_element:
                age_text = age_element.get_text(strip=True)
                published_date = self._parse_age(age_text)
            
            # Извлекаем количество комментариев
            comment_element = subtext.find('a', string=lambda text: text and 'коммент' in text.lower())
            comments_count = 0
            if comment_element:
                try:
                    comment_text = comment_element.get_text()
                    # Извлекаем число из текста типа "12 комментариев"
                    import re
                    match = re.search(r'(\d+)', comment_text)
                    if match:
                        comments_count = int(match.group(1))
                except (ValueError, AttributeError):
                    comments_count = 0
            
            return {
                'title': title,
                'url': url,
                'description': f"Автор: {author} | Очки: {score} | Комментарии: {comments_count}",
                'published_date': published_date,
                'author': author,
                'score': score,
                'comments_count': comments_count
            }
            
        except Exception as e:
            logger.warning(f"Ошибка при извлечении данных статьи: {e}")
            return None
    
    def _parse_age(self, age_text: str):
        """Парсит время публикации из текста типа '2 hours ago'"""
        try:
            import re
            from datetime import timedelta
            
            # Простой парсинг для демонстрации
            # В реальном приложении нужен более точный парсер
            now = timezone.now()
            
            if 'hour' in age_text:
                match = re.search(r'(\d+)', age_text)
                if match:
                    hours = int(match.group(1))
                    return now - timedelta(hours=hours)
            elif 'day' in age_text:
                match = re.search(r'(\d+)', age_text)
                if match:
                    days = int(match.group(1))
                    return now - timedelta(days=days)
            elif 'minute' in age_text:
                match = re.search(r'(\d+)', age_text)
                if match:
                    minutes = int(match.group(1))
                    return now - timedelta(minutes=minutes)
            
            return now
            
        except Exception:
            return timezone.now()
    
    def save_articles(self, articles_data: List[Dict]) -> int:
        """Сохраняет статьи в базу данных"""
        saved_count = 0
        for article_data in articles_data:
            try:
                # Проверяем, не существует ли уже такая статья
                if Article.objects.filter(url=article_data['url']).exists():
                    logger.debug(f"Статья уже существует: {article_data['title'][:30]}...")
                    continue
                
                # Создаем новую статью
                article = Article.objects.create(
                    title=article_data['title'],
                    url=article_data['url'],
                    description=article_data.get('description', ''),
                    published_date=article_data['published_date']
                )
                saved_count += 1
                logger.debug(f"Сохранена статья: {article.title[:30]}...")
                
            except Exception as e:
                logger.error(f"Ошибка при сохранении статьи: {e}")
                continue
        
        return saved_count
    
    def run_parsing(self, task: ParseTask = None) -> Dict:
        """Запускает процесс парсинга"""
        start_time = time.time()
        
        try:
            # Обновляем статус задачи
            if task:
                task.status = 'running'
                task.last_run = timezone.now()
                task.save()
            
            logger.info("Начинаем парсинг новостей")
            
            # Парсим страницу
            articles_data = self.parse_page()
            
            # Ограничиваем количество статей
            if task and task.max_articles:
                articles_data = articles_data[:task.max_articles]
            
            # Сохраняем в базу данных
            saved_count = self.save_articles(articles_data)
            
            execution_time = time.time() - start_time
            
            # Обновляем статус задачи
            if task:
                task.status = 'completed'
                task.save()
            
            logger.info(f"Парсинг завершен. Сохранено {saved_count} статей за {execution_time:.2f} сек")
            
            return {
                'success': True,
                'articles_found': len(articles_data),
                'articles_saved': saved_count,
                'execution_time': execution_time,
                'message': f'Успешно сохранено {saved_count} новых статей'
            }
            
        except Exception as e:
            execution_time = time.time() - start_time
            
            # Обновляем статус задачи при ошибке
            if task:
                task.status = 'failed'
                task.save()
            
            logger.error(f"Ошибка при парсинге: {e}")
            
            return {
                'success': False,
                'error': str(e),
                'execution_time': execution_time,
                'message': f'Ошибка при парсинге: {e}'
            }


def run_parser(task_id: int = None):
    """Функция для запуска парсера"""
    parser = HackerNewsParser()
    
    if task_id:
        try:
            task = ParseTask.objects.get(id=task_id, is_active=True)
            return parser.run_parsing(task)
        except ParseTask.DoesNotExist:
            return {
                'success': False,
                'message': f'Задача с ID {task_id} не найдена или неактивна'
            }
    else:
        # Запускаем без конкретной задачи
        return parser.run_parsing()
