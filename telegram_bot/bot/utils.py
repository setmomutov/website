"""Bot handlerlari uchun umumiy yordamchi funksiyalar."""

import os

from aiogram.types import CallbackQuery, FSInputFile, URLInputFile

from .texts import t


async def send_pdf_document(
    callback: CallbackQuery,
    file_ref: str | None,
    caption: str,
    lang: str,
) -> None:
    """Serverdagi (lokal) yoki S3/URL dagi PDF faylni Telegram orqali yuboradi."""
    if not file_ref:
        await callback.answer(t(lang, 'file_not_found'), show_alert=True)
        return

    if file_ref.startswith(('http://', 'https://')):
        document = URLInputFile(file_ref)
    elif os.path.exists(file_ref):
        document = FSInputFile(file_ref)
    else:
        await callback.answer(t(lang, 'file_not_found'), show_alert=True)
        return

    if callback.message:
        await callback.message.answer_document(
            document=document,
            caption=caption,
        )
    await callback.answer()
