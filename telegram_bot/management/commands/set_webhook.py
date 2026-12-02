"""Telegram webhook manzilini avtomatik o'rnatish buyrug'i (Render / production uchun)."""

import asyncio
import os

from django.core.management.base import BaseCommand, CommandError

from telegram_bot.bot.loader import create_bot, get_webhook_secret


class Command(BaseCommand):
    help = "Telegram bot webhook manzilini o'rnatadi."

    def add_arguments(self, parser) -> None:
        parser.add_argument(
            '--url',
            type=str,
            default='',
            help="To'liq webhook URL (masalan: https://example.onrender.com/telegram/webhook/)",
        )
        parser.add_argument(
            '--if-configured',
            action='store_true',
            help="Token yoki host bo'lmasa xato bermasdan ogohlantirish chiqarib o'tib ketadi.",
        )

    def handle(self, *args, **options) -> None:
        token = os.getenv('TELEGRAM_BOT_TOKEN', '').strip()
        webhook_url = (options.get('url') or '').strip()
        if not webhook_url:
            explicit_url = os.getenv('TELEGRAM_WEBHOOK_URL', '').strip()
            render_host = os.getenv('RENDER_EXTERNAL_HOSTNAME', '').strip()
            if explicit_url:
                webhook_url = explicit_url
            elif render_host:
                webhook_url = f'https://{render_host}/telegram/webhook/'

        if not token or not webhook_url:
            msg = (
                "TELEGRAM_BOT_TOKEN yoki webhook URL (RENDER_EXTERNAL_HOSTNAME / --url) "
                "topilmadi."
            )
            if options.get('if_configured'):
                self.stdout.write(self.style.WARNING(f'Ogohlantirish: {msg}'))
                return
            raise CommandError(msg)

        try:
            asyncio.run(self._set_webhook(token, webhook_url))
        except Exception as exc:
            if options.get('if_configured'):
                self.stdout.write(self.style.WARNING(f"Webhook o'rnatishda xatolik: {exc}"))
                return
            raise CommandError(f"Webhook o'rnatilmadi: {exc}") from exc

        self.stdout.write(self.style.SUCCESS(f'Webhook muvaffaqiyatli ornatildi: {webhook_url}'))

    async def _set_webhook(self, token: str, webhook_url: str) -> None:
        bot = create_bot(token)
        try:
            await bot.set_webhook(
                url=webhook_url,
                secret_token=get_webhook_secret(),
                drop_pending_updates=True,
            )
        finally:
            await bot.session.close()
