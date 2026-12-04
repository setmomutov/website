"""Telegram bot webhook va health-check view'lari (Render / production uchun)."""

import asyncio
import hmac
import json
import logging
import os
import threading

from aiogram import Bot
from aiogram.types import Update
from django.http import HttpRequest, HttpResponse, JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_POST, require_safe

from .bot.loader import create_bot, get_dispatcher, get_webhook_secret

logger = logging.getLogger(__name__)

_worker_lock = threading.Lock()
_worker_pid: int | None = None
_worker_loop: asyncio.AbstractEventLoop | None = None
_worker_bot: Bot | None = None
_worker_bot_token: str | None = None


def _get_worker_runtime(token: str) -> tuple[asyncio.AbstractEventLoop, Bot]:
    """Har bir Gunicorn worker ichida yagona event loop va keep-alive Bot sessiyasini saqlaydi."""
    global _worker_pid, _worker_loop, _worker_bot, _worker_bot_token

    pid = os.getpid()
    with _worker_lock:
        if (
            _worker_pid != pid
            or _worker_loop is None
            or not _worker_loop.is_running()
            or _worker_bot is None
            or _worker_bot_token != token
        ):
            loop = asyncio.new_event_loop()
            thread = threading.Thread(target=loop.run_forever, daemon=True, name='tg-bot-loop')
            thread.start()
            bot = asyncio.run_coroutine_threadsafe(_create_bot_async(token), loop).result(timeout=5)
            _worker_pid = pid
            _worker_loop = loop
            _worker_bot = bot
            _worker_bot_token = token
        return _worker_loop, _worker_bot


async def _create_bot_async(token: str) -> Bot:
    return create_bot(token)


async def _process_update(bot: Bot, payload: dict) -> None:
    dp = get_dispatcher()
    update = Update.model_validate(payload, context={'bot': bot})
    await dp.feed_update(bot, update)


def _feed_update(token: str, payload: dict) -> None:
    loop, bot = _get_worker_runtime(token)
    future = asyncio.run_coroutine_threadsafe(_process_update(bot, payload), loop)
    future.result(timeout=25)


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
        _feed_update(token, payload)
    except Exception:
        logger.exception('Telegram webhook update qayta ishlashda xatolik')
        return JsonResponse({'ok': False}, status=500)

    return JsonResponse({'ok': True})


@require_safe
def telegram_health(request: HttpRequest) -> JsonResponse:
    """Render va UptimeRobot uchun health-check endpoint."""
    return JsonResponse({
        'status': 'ok',
        'bot_configured': bool(os.getenv('TELEGRAM_BOT_TOKEN', '').strip()),
    })
