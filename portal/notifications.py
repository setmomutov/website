"""Dekanat Telegram botiga onlayn murojaatlar haqida xabarnoma yuborish xizmati."""

import json
import logging
import os
from urllib import error, request

from django.utils.html import escape

logger = logging.getLogger(__name__)


def send_appeal_to_telegram(appeal) -> bool:
    """
    Yangi StudentAppeal yozuvini dekanat Telegram botiga yuborish uchun tayyor hook.

    Muhit o'zgaruvchilari (.env):
        TELEGRAM_BOT_TOKEN: Telegram Bot API tokeni
        TELEGRAM_DEAN_CHAT_ID: Dekanat guruhi yoki mas'ul xodim chat ID raqami
    """
    bot_token = os.getenv('TELEGRAM_BOT_TOKEN', '').strip()
    chat_id = os.getenv('TELEGRAM_DEAN_CHAT_ID', '').strip()
    if not bot_token or not chat_id:
        return False

    text = (
        "<b>Yangi onlayn murojaat</b>\n"
        f"<b>F.I.Sh.:</b> {escape(appeal.full_name)}\n"
        f"<b>Maqomi / Guruhi:</b> {escape(appeal.status_or_group)}\n"
        f"<b>Aloqa:</b> {escape(appeal.contact)}\n"
        f"<b>Mavzu:</b> {escape(appeal.get_topic_display())}\n"
        f"<b>Xabar:</b> {escape(appeal.message)}"
    )
    payload = json.dumps({
        'chat_id': chat_id,
        'text': text,
        'parse_mode': 'HTML',
    }).encode('utf-8')

    req = request.Request(
        f'https://api.telegram.org/bot{bot_token}/sendMessage',
        data=payload,
        headers={'Content-Type': 'application/json'},
        method='POST',
    )
    try:
        with request.urlopen(req, timeout=5) as resp:
            return 200 <= resp.status < 300
    except (error.URLError, TimeoutError, OSError) as exc:
        logger.warning('Telegramga murojaat xabarnomasi yuborilmadi: %s', exc)
        return False
