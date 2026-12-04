"""Telegram bot uchun xavfsiz asinxron Django ORM wrapper."""

import functools
import logging

from asgiref.sync import sync_to_async
from django.db import OperationalError, connections

logger = logging.getLogger(__name__)


def _close_stale_connections() -> None:
    """Faol tranzaksiya tashqarisidagi eskirgan yoki yaroqsiz DB ulanishlarini yopadi."""
    for conn in connections.all(initialized_only=True):
        if conn.in_atomic_block:
            continue
        try:
            conn.close_if_unusable_or_obsolete()
        except Exception:
            try:
                conn.close()
            except Exception:
                conn.connection = None


def _close_non_atomic_connections() -> None:
    """Faol tranzaksiya tashqarisidagi barcha DB ulanishlarini majburan yopadi."""
    for conn in connections.all(initialized_only=True):
        if not conn.in_atomic_block:
            try:
                conn.close()
            except Exception:
                conn.connection = None


def db_sync_to_async(func):
    """Django ORM funksiyasini sog'lom DB ulanishi va bitta retry bilan asyncga o'giradi."""

    @functools.wraps(func)
    def wrapped(*args, **kwargs):
        _close_stale_connections()
        try:
            return func(*args, **kwargs)
        except OperationalError:
            if any(c.in_atomic_block for c in connections.all(initialized_only=True)):
                raise
            logger.warning(
                "DB ulanishi uzildi (%s), ulanish yangilanib qayta urinib ko'rilmoqda.",
                func.__name__,
            )
            _close_non_atomic_connections()
            return func(*args, **kwargs)
        finally:
            _close_stale_connections()

    return sync_to_async(wrapped)
