"""Fakultet haqida ma'lumot, statistika va dekanat tarkibi handlerlari."""

from aiogram import F, Router
from aiogram.filters import StateFilter
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import Message
from django.utils.html import escape

from ..keyboards import faculty_menu_keyboard, main_menu_keyboard
from ..services import (
    get_dean_office_members,
    get_faculty_overview,
    get_faculty_stats_data,
    get_user_language,
)
from ..texts import all_button_texts, t
from ..utils import format_bounded_list

router = Router(name='faculty')


class FacultyMenu(StatesGroup):
    menu = State()


@router.message(StateFilter('*'), F.text.in_(all_button_texts('btn_faculty')))
async def show_faculty_overview(message: Message, state: FSMContext) -> None:
    if not message.from_user:
        return
    lang = await get_user_language(message.from_user.id)
    text, website_url = await get_faculty_overview(lang)
    if not text:
        await state.clear()
        await message.answer(t(lang, 'no_data'))
        return
    await state.set_state(FacultyMenu.menu)
    await state.update_data(website_url=website_url)
    await message.answer(
        text,
        reply_markup=faculty_menu_keyboard(lang, has_website=bool(website_url)),
    )


@router.message(FacultyMenu.menu, F.text.in_(all_button_texts('faculty_stats_btn')))
async def show_faculty_stats(message: Message) -> None:
    if not message.from_user:
        return
    lang = await get_user_language(message.from_user.id)
    stats = await get_faculty_stats_data(lang)
    if not stats:
        await message.answer(t(lang, 'no_data'))
        return

    lines = [t(lang, 'stats_header')]
    for item in stats:
        lines.append(f"• <b>{escape(item['value'])}</b> — {escape(item['label'])}")

    await message.answer("\n".join(lines))


@router.message(FacultyMenu.menu, F.text.in_(all_button_texts('faculty_dean_btn')))
async def show_dean_office(message: Message) -> None:
    if not message.from_user:
        return
    lang = await get_user_language(message.from_user.id)
    members = await get_dean_office_members(lang)
    if not members:
        await message.answer(t(lang, 'no_data'))
        return

    entries = [
        (
            f"👤 <b>{escape(m['full_name'])}</b>\n"
            f"   {escape(m['position'])}\n"
            f"   🎓 {escape(m['degree'])}\n"
            f"   🕒 {t(lang, 'reception')}: {escape(m['reception'])}\n"
            f"   🚪 {t(lang, 'room')}: {escape(m['room'])} | 📞 {t(lang, 'phone')}: {escape(m['phone'])}\n"
        )
        for m in members
    ]

    await message.answer(format_bounded_list(t(lang, 'dean_header'), entries, lang))


@router.message(FacultyMenu.menu, F.text.in_(all_button_texts('faculty_website_btn')))
async def show_faculty_website(message: Message, state: FSMContext) -> None:
    if not message.from_user:
        return
    lang = await get_user_language(message.from_user.id)
    data = await state.get_data()
    website_url = data.get('website_url')
    if not website_url:
        await message.answer(t(lang, 'no_data'))
        return
    await message.answer(f"🌐 <a href=\"{escape(website_url)}\">{escape(website_url)}</a>")


@router.message(FacultyMenu.menu, F.text.in_(all_button_texts('back_btn')))
async def back_from_faculty(message: Message, state: FSMContext) -> None:
    if not message.from_user:
        return
    await state.clear()
    lang = await get_user_language(message.from_user.id)
    await message.answer(
        t(lang, 'main_menu_msg'),
        reply_markup=main_menu_keyboard(lang),
    )


@router.message(FacultyMenu.menu, F.text)
async def faculty_invalid_choice(message: Message) -> None:
    if not message.from_user:
        return
    lang = await get_user_language(message.from_user.id)
    await message.answer(t(lang, 'invalid_choice'))
