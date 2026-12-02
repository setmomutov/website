"""Telegram botni polling rejimida ishga tushirish uchun Django management buyrug'i."""

import asyncio
import logging
import os

from django.core.management.base import BaseCommand, CommandError

from telegram_bot.bot.loader import create_bot, get_dispatcher


class Command(BaseCommand):
    help = "Fakultet portali Telegram botini ishga tushiradi."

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
        asyncio.run(self._run(token))

    async def _run(self, token: str) -> None:
        bot = create_bot(token)
        dp = get_dispatcher()
        try:
            await dp.start_polling(bot)
        finally:
            await bot.session.close()
