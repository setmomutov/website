"""Bot va Dispatcher yaratish moduli."""

import hashlib
import os
import threading
from collections.abc import Mapping
from typing import Any

from aiogram import Bot, Dispatcher
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode
from aiogram.fsm.state import State
from aiogram.fsm.storage.base import BaseStorage, StateType, StorageKey
from asgiref.sync import sync_to_async
from django.conf import settings
from django.core.cache import caches

from .handlers import academic, contact_appeal, faculty, start, students

_dispatcher: Dispatcher | None = None
_dispatcher_lock = threading.Lock()

FSM_CACHE_TTL_SECONDS = 60 * 60 * 24  # 24 soat


class DjangoCacheStorage(BaseStorage):
    """Django cache backend (Redis / DatabaseCache / LocMemCache) asosidagi FSM storage."""

    def __init__(
        self,
        cache_alias: str = 'default',
        prefix: str = 'tg_fsm',
        ttl: int | None = FSM_CACHE_TTL_SECONDS,
    ) -> None:
        self.cache_alias = cache_alias if cache_alias in settings.CACHES else 'default'
        self.prefix = prefix
        self.ttl = ttl

    def _get_cache(self):
        return caches[self.cache_alias]

    def _build_key(self, key: StorageKey, part: str) -> str:
        return (
            f'{self.prefix}:{key.bot_id}:{key.chat_id}:{key.user_id}:'
            f'{key.thread_id or ""}:{key.business_connection_id or ""}:'
            f'{key.destiny}:{int(key.is_guest)}:{part}'
        )

    def _set_state_sync(self, cache_key: str, state: StateType = None) -> None:
        backend = self._get_cache()
        if state is None:
            backend.delete(cache_key)
            return
        state_value = state.state if isinstance(state, State) else state
        backend.set(cache_key, state_value, timeout=self.ttl)

    def _get_state_sync(self, cache_key: str) -> str | None:
        return self._get_cache().get(cache_key)

    def _set_data_sync(self, cache_key: str, data: Mapping[str, Any]) -> None:
        backend = self._get_cache()
        if not data:
            backend.delete(cache_key)
            return
        backend.set(cache_key, dict(data), timeout=self.ttl)

    def _get_data_sync(self, cache_key: str) -> dict[str, Any]:
        value = self._get_cache().get(cache_key)
        return dict(value) if isinstance(value, Mapping) else {}

    async def set_state(self, key: StorageKey, state: StateType = None) -> None:
        await sync_to_async(self._set_state_sync)(self._build_key(key, 'state'), state)

    async def get_state(self, key: StorageKey) -> str | None:
        return await sync_to_async(self._get_state_sync)(self._build_key(key, 'state'))

    async def set_data(self, key: StorageKey, data: Mapping[str, Any]) -> None:
        await sync_to_async(self._set_data_sync)(self._build_key(key, 'data'), data)

    async def get_data(self, key: StorageKey) -> dict[str, Any]:
        return await sync_to_async(self._get_data_sync)(self._build_key(key, 'data'))

    async def close(self) -> None:
        return None


def create_bot(token: str) -> Bot:
    return Bot(
        token=token,
        default=DefaultBotProperties(parse_mode=ParseMode.HTML),
    )


def create_dispatcher() -> Dispatcher:
    dp = Dispatcher(storage=DjangoCacheStorage())
    dp.include_router(faculty.router)
    dp.include_router(academic.router)
    dp.include_router(students.router)
    dp.include_router(contact_appeal.router)
    dp.include_router(start.router)
    return dp


def get_dispatcher() -> Dispatcher:
    """Webhook va polling uchun yagona Dispatcher nusxasini qaytaradi."""
    global _dispatcher
    if _dispatcher is None:
        with _dispatcher_lock:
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
