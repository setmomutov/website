"""Telegram bot webhook va health-check view'lari (Render / production uchun)."""

import asyncio
import hmac
import json
import logging
import os

from aiogram.types import Update
from django.http import HttpRequest, HttpResponse, JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_GET, require_POST

from .bot.loader import create_bot, get_dispatcher, get_webhook_secret

logger = logging.getLogger(__name__)


async def _feed_update(token: str, payload: dict) -> None:
    bot = create_bot(token)
    dp = get_dispatcher()
    try:
        update = Update.model_validate(payload, context={'bot': bot})
        await dp.feed_update(bot, update)
    finally:
        await bot.session.close()


@csrf_exempt
@require_POST
def telegram_webhook(request: HttpRequest) -> HttpResponse:
    """Telegram serveridan keladigan webhook yangilanishlarini qabul qiladi."""
    token = os.getenv('TELEGRAM_BOT_TOKEN', '').strip()
    if not token:
        return JsonResponse({'ok': False, 'error': 'Bot token not configured'}, status=503)

    expected_secret = get_webhook_secret()
    received_secret = request.headers.get('X-Telegram-Bot-Api-Secret-Token', '')
    if not hmac.compare_digest(received_secret, expected_secret):
        return JsonResponse({'ok': False, 'error': 'Invalid secret token'}, status=403)

    try:
        payload = json.loads(request.body.decode('utf-8'))
    except (UnicodeDecodeError, json.JSONDecodeError):
        return JsonResponse({'ok': False, 'error': 'Invalid JSON'}, status=400)

    try:
        asyncio.run(_feed_update(token, payload))
    except Exception:
        logger.exception('Telegram webhook update qayta ishlashda xatolik')
        return JsonResponse({'ok': False}, status=500)

    return JsonResponse({'ok': True})


@require_GET
def telegram_health(request: HttpRequest) -> JsonResponse:
    """Render va UptimeRobot uchun health-check endpoint."""
    return JsonResponse({
        'status': 'ok',
        'bot_configured': bool(os.getenv('TELEGRAM_BOT_TOKEN', '').strip()),
    })
