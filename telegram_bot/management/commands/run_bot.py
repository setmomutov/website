"""Telegram botni polling rejimida ishga tushirish uchun Django management buyrug'i."""

import asyncio
import logging
import os

from django.core.management.base import BaseCommand, CommandError

from telegram_bot.bot.loader import create_bot, get_dispatcher


class Command(BaseCommand):
    help = "Fakultet portali Telegram botini lokal polling rejimida ishga tushiradi."

    def add_arguments(self, parser) -> None:
        parser.add_argument(
            '--delete-webhook',
            action='store_true',
            help="Avval faol webhookni o'chirib, keyin lokal pollingni boshlaydi.",
        )

    def handle(self, *args, **options) -> None:
        token = os.getenv('TELEGRAM_BOT_TOKEN', '').strip()
        if not token:
            raise CommandError(
                "TELEGRAM_BOT_TOKEN topilmadi. .env fayliga TELEGRAM_BOT_TOKEN=<token> qo'shing."
            )

        logging.basicConfig(
            level=logging.INFO,
            format='%(asctime)s [%(levelname)s] %(name)s: %(message)s',
        )
        self.stdout.write(self.style.SUCCESS('Telegram bot ishga tushirilmoqda...'))
        try:
            asyncio.run(self._run(token, delete_webhook=bool(options.get('delete_webhook'))))
        except KeyboardInterrupt:
            self.stdout.write(self.style.WARNING("\nTelegram bot to'xtatildi."))

    async def _run(self, token: str, delete_webhook: bool = False) -> None:
        bot = create_bot(token)
        dp = get_dispatcher()
        try:
            info = await bot.get_webhook_info()
            if info.url:
                if delete_webhook:
                    await bot.delete_webhook(drop_pending_updates=False)
                    self.stdout.write(
                        self.style.WARNING(f"Oldingi webhook o'chirildi: {info.url}")
                    )
                else:
                    raise CommandError(
                        f"Botda hozir webhook faol ({info.url}). "
                        "Lokal pollingda ishlatish uchun: py manage.py run_bot --delete-webhook"
                    )
            await dp.start_polling(bot)
        finally:
            await bot.session.close()
