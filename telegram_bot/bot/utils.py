"""Bot handlerlari uchun umumiy yordamchi funksiyalar."""

import os
from urllib.parse import urlsplit

from aiogram.types import CallbackQuery, FSInputFile, Message, URLInputFile

from .texts import t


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
) -> None:
    """Serverdagi (lokal) yoki S3/URL dagi PDF faylni asl nomi bilan Telegram orqali yuboradi."""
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

    msg = target.message if isinstance(target, CallbackQuery) else target
    if msg:
        await msg.answer_document(
            document=document,
            caption=caption,
        )
    if isinstance(target, CallbackQuery):
        await target.answer()
