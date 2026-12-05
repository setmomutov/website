"""Bot handlerlari uchun umumiy yordamchi funksiyalar."""

import html
import logging
import os
from urllib.parse import urlsplit

from aiogram.types import CallbackQuery, FSInputFile, Message, URLInputFile
from django.utils.html import escape, strip_tags

from .texts import t

logger = logging.getLogger(__name__)

TELEGRAM_MESSAGE_SAFE_LIMIT = 4000
TELEGRAM_CAPTION_LIMIT = 1024


def _truncate_caption(text: str, limit: int = TELEGRAM_CAPTION_LIMIT, raw_html: bool = False) -> str:
    if len(text) <= limit:
        return text
    if raw_html:
        plain = html.unescape(strip_tags(text))
        text = escape(plain)
        if len(text) <= limit:
            return text
    truncated = text[: limit - 3]
    # Kesish natijasida HTML entity (&amp; kabi) o'rtasidan uzilib qolmasligi uchun
    if '&' in truncated[max(0, len(truncated) - 8):]:
        amp_idx = truncated.rfind('&')
        if ';' not in truncated[amp_idx:]:
            truncated = truncated[:amp_idx]
    return truncated + '...'


def format_bounded_list(
    header: str,
    entries: list[str],
    lang: str,
    limit: int = TELEGRAM_MESSAGE_SAFE_LIMIT,
) -> str:
    """Ro'yxat xabarini 4000 belgi chegarasida shakllantiradi va qolganlar sonini qo'shadi."""
    lines = [header]
    current_len = len(header)
    total = len(entries)

    for idx, entry in enumerate(entries):
        remaining_after = total - idx - 1
        footer = f"\n{t(lang, 'and_more_n', count=remaining_after)}" if remaining_after > 0 else ''
        added_len = 1 + len(entry)  # '\n' + entry
        if current_len + added_len + len(footer) > limit:
            remaining_from_here = total - idx
            lines.append(t(lang, 'and_more_n', count=remaining_from_here))
            break
        lines.append(entry)
        current_len += added_len

    return '\n'.join(lines)


def build_unique_label_map(items: list[dict], label_key: str, id_key: str = 'id') -> dict[str, int]:
    """Takrorlangan tugma nomlarida ID yo'qolmasligi uchun unikal label -> id xaritasini tuzadi."""
    label_map: dict[str, int] = {}
    for item in items:
        base_label = str(item[label_key])
        item_id = int(item[id_key])
        label = base_label
        if label in label_map:
            label = f'{base_label} (#{item_id})'
        label_map[label] = item_id
    return label_map


def _resolve_document_filename(file_ref: str, filename: str | None) -> str:
    """Fayl nomini asl kengaytmasi bilan (bo'lmasa .pdf qo'shib) qaytaradi."""
    name = os.path.basename(filename or '')
    if not name:
        path = urlsplit(file_ref).path if file_ref.startswith(('http://', 'https://')) else file_ref
        name = os.path.basename(path)
    if not name:
        return 'document.pdf'
    if not os.path.splitext(name)[1]:
        return f'{name}.pdf'
    return name


async def _reply_file_not_found(target: Message | CallbackQuery, lang: str) -> None:
    if isinstance(target, CallbackQuery):
        await target.answer(t(lang, 'file_not_found'), show_alert=True)
    else:
        await target.answer(t(lang, 'file_not_found'))


async def send_pdf_document(
    target: Message | CallbackQuery,
    file_ref: str | None,
    caption: str,
    lang: str,
    filename: str | None = None,
    raw_html: bool = False,
) -> None:
    """Serverdagi (lokal) yoki S3/URL dagi PDF faylni asl nomi bilan Telegram orqali yuboradi.

    Chaqiruvchilar odatda xom matn uzatadi — funksiya uni o'zi ``escape()`` qiladi.
    Agar caption ichida ``<b>`` kabi HTML teglar ataylab ishlatilgan bo'lsa,
    ``raw_html=True`` uzating (yoki ``parse_mode`` ni moslang).
    """
    if not file_ref:
        await _reply_file_not_found(target, lang)
        return

    resolved_name = _resolve_document_filename(file_ref, filename)

    if file_ref.startswith(('http://', 'https://')):
        document = URLInputFile(file_ref, filename=resolved_name)
    elif os.path.exists(file_ref):
        document = FSInputFile(file_ref, filename=resolved_name)
    else:
        await _reply_file_not_found(target, lang)
        return

    safe_caption = caption if raw_html else escape(caption or '')
    safe_caption = _truncate_caption(safe_caption, TELEGRAM_CAPTION_LIMIT, raw_html=raw_html)

    msg = target.message if isinstance(target, CallbackQuery) else target
    try:
        if msg:
            await msg.answer_document(
                document=document,
                caption=safe_caption,
            )
    except Exception:
        logger.warning('Telegramga hujjat yuborishda xatolik (file_ref=%s)', file_ref, exc_info=True)
        await _reply_file_not_found(target, lang)
        return
    if isinstance(target, CallbackQuery):
        await target.answer()
