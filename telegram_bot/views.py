"""Telegram bot webhook va health-check view'lari (Render / production uchun)."""

import asyncio
import concurrent.futures
import hmac
import json
import logging
import os
import threading

from aiogram import Bot
from aiogram.types import Update
from django.core.cache import cache
from django.http import HttpRequest, HttpResponse, JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_POST, require_safe

from .bot.loader import create_bot, get_dispatcher, get_webhook_secret

logger = logging.getLogger(__name__)

UPDATE_DEDUP_TTL_SECONDS = 60 * 60 * 24  # 24 soat
# Gunicorn --timeout (odatda 60s-120s) dan kichik bo'lishi kerak, aks holda worker o'ldiriladi.
WEBHOOK_FEED_TIMEOUT_SECONDS = 50

_worker_lock = threading.Lock()
_worker_pid: int | None = None
_worker_loop: asyncio.AbstractEventLoop | None = None
_worker_thread: threading.Thread | None = None
_worker_bot: Bot | None = None
_worker_bot_token: str | None = None


def _cleanup_worker_runtime(
    old_pid: int | None,
    current_pid: int,
    old_loop: asyncio.AbstractEventLoop | None,
    old_thread: threading.Thread | None,
    old_bot: Bot | None,
) -> None:
    """Eski event loop, thread va Bot HTTP sessiyasini xavfsiz yopadi."""
    if old_loop is None or old_loop.is_closed():
        return

    # Agar jarayon fork bo'lmagan bo'lsa (masalan, token o'zgarganida), eski thread shu jarayonda ishlaydi.
    # Shu sababli avval Bot sessiyasini yopib, keyin loop'ni xavfsiz to'xtatamiz.
    if old_pid == current_pid and old_loop.is_running():
        if old_bot is not None:
            try:
                asyncio.run_coroutine_threadsafe(old_bot.session.close(), old_loop).result(timeout=3)
            except Exception:
                logger.warning('Eski Telegram Bot sessiyasini yopishda xatolik', exc_info=True)
        try:
            old_loop.call_soon_threadsafe(old_loop.stop)
        except RuntimeError:
            pass
        if old_thread is not None and old_thread.is_alive():
            old_thread.join(timeout=2)

    # Fork'dan keyin yangi worker'da eski thread mavjud bo'lmaydi; loop faqat yopilmagan bo'lsa close qilinadi.
    if not old_loop.is_running() and not old_loop.is_closed():
        try:
            old_loop.close()
        except Exception:
            logger.warning('Eski event loopni yopishda xatolik', exc_info=True)


def _get_worker_runtime(token: str) -> tuple[asyncio.AbstractEventLoop, Bot]:
    """Har bir Gunicorn worker ichida yagona event loop va keep-alive Bot sessiyasini saqlaydi."""
    global _worker_pid, _worker_loop, _worker_thread, _worker_bot, _worker_bot_token

    pid = os.getpid()
    with _worker_lock:
        if (
            _worker_pid != pid
            or _worker_loop is None
            or _worker_loop.is_closed()
            or not _worker_loop.is_running()
            or _worker_bot is None
            or _worker_bot_token != token
        ):
            old_pid = _worker_pid
            old_loop = _worker_loop
            old_thread = _worker_thread
            old_bot = _worker_bot

            _cleanup_worker_runtime(old_pid, pid, old_loop, old_thread, old_bot)

            loop = asyncio.new_event_loop()
            thread = threading.Thread(target=loop.run_forever, daemon=True, name='tg-bot-loop')
            thread.start()
            bot = asyncio.run_coroutine_threadsafe(_create_bot_async(token), loop).result(timeout=5)
            _worker_pid = pid
            _worker_loop = loop
            _worker_thread = thread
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
    future.result(timeout=WEBHOOK_FEED_TIMEOUT_SECONDS)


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

    if not isinstance(payload, dict):
        return JsonResponse({'ok': False, 'error': 'Invalid payload'}, status=400)

    update_id = payload.get('update_id')
    if isinstance(update_id, int) and not isinstance(update_id, bool) and update_id >= 0:
        dedup_key = f'tg_webhook_update:{update_id}'
        if not cache.add(dedup_key, 1, timeout=UPDATE_DEDUP_TTL_SECONDS):
            logger.info('Takroriy Telegram update_id=%s o\'tkazib yuborildi', update_id)
            return JsonResponse({'ok': True})

    try:
        _feed_update(token, payload)
    except concurrent.futures.TimeoutError:
        logger.error(
            'Telegram webhook update qayta ishlashda timeout (%ss), update_id=%s',
            WEBHOOK_FEED_TIMEOUT_SECONDS,
            update_id,
        )
        return JsonResponse({'ok': False}, status=500)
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
