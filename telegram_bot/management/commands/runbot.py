from django.core.management.base import BaseCommand
from telegram_bot.bot import main as run_bot

class Command(BaseCommand):
    help = 'Запускает Telegram бота для учета финансовых активов'

    def handle(self, *args, **options):
        self.stdout.write(
            self.style.SUCCESS('🚀 Запуск Telegram бота...')
        )
        try:
            run_bot()
        except KeyboardInterrupt:
            self.stdout.write(
                self.style.WARNING('⏹️ Бот остановлен')
            )
        except Exception as e:
            self.stdout.write(
                self.style.ERROR(f'❌ Ошибка: {e}')
            )
