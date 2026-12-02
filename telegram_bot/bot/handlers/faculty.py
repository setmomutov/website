"""Fakultet haqida ma'lumot, statistika va dekanat tarkibi handlerlari."""

from aiogram import F, Router
from aiogram.types import CallbackQuery, Message
from django.utils.html import escape

from ..keyboards import faculty_inline_keyboard
from ..services import (
    get_dean_office_members,
    get_faculty_overview,
    get_faculty_stats_data,
    get_user_language,
)
from ..texts import all_button_texts, t

router = Router(name='faculty')


@router.message(F.text.in_(all_button_texts('btn_faculty')))
async def show_faculty_overview(message: Message) -> None:
    if not message.from_user:
        return
    lang = await get_user_language(message.from_user.id)
    text, website_url = await get_faculty_overview(lang)
    if not text:
        await message.answer(t(lang, 'no_data'))
        return
    await message.answer(
        text,
        reply_markup=faculty_inline_keyboard(lang, website_url=website_url),
    )


@router.callback_query(F.data == 'faculty:stats')
async def show_faculty_stats(callback: CallbackQuery) -> None:
    if not callback.from_user:
        return
    lang = await get_user_language(callback.from_user.id)
    stats = await get_faculty_stats_data(lang)
    if not stats:
        await callback.answer(t(lang, 'no_data'), show_alert=True)
        return

    lines = [t(lang, 'stats_header')]
    for item in stats:
        lines.append(f"• <b>{escape(item['value'])}</b> — {escape(item['label'])}")

    if callback.message:
        await callback.message.answer("\n".join(lines))
    await callback.answer()


@router.callback_query(F.data == 'faculty:dean')
async def show_dean_office(callback: CallbackQuery) -> None:
    if not callback.from_user:
        return
    lang = await get_user_language(callback.from_user.id)
    members = await get_dean_office_members(lang)
    if not members:
        await callback.answer(t(lang, 'no_data'), show_alert=True)
        return

    lines = [t(lang, 'dean_header')]
    for m in members:
        lines.append(
            f"👤 <b>{escape(m['full_name'])}</b>\n"
            f"   {escape(m['position'])}\n"
            f"   🎓 {escape(m['degree'])}\n"
            f"   🕒 {t(lang, 'reception')}: {escape(m['reception'])}\n"
            f"   🚪 {t(lang, 'room')}: {escape(m['room'])} | 📞 {t(lang, 'phone')}: {escape(m['phone'])}\n"
        )

    if callback.message:
        await callback.message.answer("\n".join(lines))
    await callback.answer()
