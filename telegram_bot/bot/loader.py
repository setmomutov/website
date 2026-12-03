"""Bot va Dispatcher yaratish moduli."""

import hashlib
import os

from aiogram import Bot, Dispatcher
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode

from .handlers import academic, contact_appeal, faculty, news_science, start, students

_dispatcher: Dispatcher | None = None


def create_bot(token: str) -> Bot:
    return Bot(
        token=token,
        default=DefaultBotProperties(parse_mode=ParseMode.HTML),
    )


def create_dispatcher() -> Dispatcher:
    dp = Dispatcher()
    dp.include_router(faculty.router)
    dp.include_router(academic.router)
    dp.include_router(students.router)
    dp.include_router(news_science.router)
    dp.include_router(contact_appeal.router)
    dp.include_router(start.router)
    return dp


def get_dispatcher() -> Dispatcher:
    """Webhook va polling uchun yagona Dispatcher nusxasini qaytaradi."""
    global _dispatcher
    if _dispatcher is None:
        _dispatcher = create_dispatcher()
    return _dispatcher


def get_webhook_secret() -> str:
    """Telegram webhook so'rovlarini tekshirish uchun maxfiy kalit."""
    explicit = os.getenv('TELEGRAM_WEBHOOK_SECRET', '').strip()
    if explicit:
        return explicit
    raw = f"{os.getenv('SECRET_KEY', 'faculty-portal')}:{os.getenv('TELEGRAM_BOT_TOKEN', '')}"
    return hashlib.sha256(raw.encode('utf-8')).hexdigest()[:32]
