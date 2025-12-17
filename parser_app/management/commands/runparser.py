from django.core.management.base import BaseCommand, CommandError
from django.utils import timezone
from parser_app.services.parser import run_parser
from parser_app.models import ParseTask


class Command(BaseCommand):
    help = 'Запускает парсер новостей с Hacker News'

    def add_arguments(self, parser):
        parser.add_argument(
            '--task-id',
            type=int,
            help='ID конкретной задачи парсинга для выполнения'
        )
        parser.add_argument(
            '--create-default-task',
            action='store_true',
            help='Создать задачу парсинга по умолчанию если её нет'
        )

    def handle(self, *args, **options):
        task_id = options.get('task_id')
        create_default = options.get('create_default_task')
        
        self.stdout.write(
            self.style.SUCCESS('🚀 Запуск парсера новостей...')
        )
        
        # Если указан ID задачи
        if task_id:
            try:
                task = ParseTask.objects.get(id=task_id, is_active=True)
                self.stdout.write(f"📋 Выполняем задачу: {task.name}")
                result = run_parser(task_id)
            except ParseTask.DoesNotExist:
                raise CommandError(f'Задача с ID {task_id} не найдена или неактивна')
        else:
            # Проверяем есть ли активные задачи
            active_tasks = ParseTask.objects.filter(is_active=True)
            
            if not active_tasks.exists():
                if create_default:
                    # Создаем задачу по умолчанию
                    task = ParseTask.objects.create(
                        name='Hacker News Парсинг',
                        url='https://news.ycombinator.com/',
                        depth=1,
                        max_articles=30
                    )
                    self.stdout.write(
                        self.style.SUCCESS(f'✅ Создана задача по умолчанию: {task.name}')
                    )
                else:
                    self.stdout.write(
                        self.style.WARNING('⚠️  Активные задачи парсинга не найдены')
                    )
                    self.stdout.write(
                        self.style.WARNING('💡 Используйте --create-default-task для создания задачи по умолчанию')

            
            # Вы                    )
                    returnполняем все активные задачи
            for task in active_tasks:
                self.stdout.write(f"\n📋 Выполняем задачу: {task.name}")
                result = run_parser(task.id)
                
                if result['success']:
                    self.stdout.write(
                        self.style.SUCCESS(f"✅ {result['message']}")
                    )
                    self.stdout.write(
                        self.style.SUCCESS(f"⏱️  Время выполнения: {result['execution_time']:.2f} сек")
                    )
                else:
                    self.stdout.write(
                        self.style.ERROR(f"❌ {result['message']}")
                    )
        
        # Если выполняли конкретную задачу
        if task_id and 'result' in locals():
            result = locals()['result']
            
            if result['success']:
                self.stdout.write(
                    self.style.SUCCESS(f"\n🎉 Парсинг завершен успешно!")
                )
                self.stdout.write(
                    self.style.SUCCESS(f"📊 Найдено статей: {result['articles_found']}")
                )
                self.stdout.write(
                    self.style.SUCCESS(f"💾 Сохранено новых: {result['articles_saved']}")
                )
            else:
                self.stdout.write(
                    self.style.ERROR(f"\n💥 Ошибка при парсинге: {result['error']}")
                )
        
        self.stdout.write(
            self.style.SUCCESS('\n🏁 Работа парсера завершена')
        )
