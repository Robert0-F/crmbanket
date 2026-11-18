from django.core.management.base import BaseCommand


class Command(BaseCommand):
    help = "Запускает Telegram-бота (long polling)."

    def handle(self, *args, **options):
        from telegram_bot.bot import run_polling

        self.stdout.write("Запуск Telegram long polling…")
        run_polling()
