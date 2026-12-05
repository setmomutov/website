"""/start, til tanlash va bosh menyu handlerlari."""

from aiogram import F, Router
from aiogram.filters import CommandStart, StateFilter
from aiogram.fsm.context import FSMContext
from aiogram.types import Message
from django.utils.html import escape

from portal.models import FacultySettings

from ..db import db_sync_to_async

from ..keyboards import LANG_BUTTONS, language_keyboard, main_menu_keyboard
from ..services import get_or_create_user, set_user_language
from ..texts import all_button_texts, t

router = Router(name='start')


@db_sync_to_async
def _get_faculty_name(lang: str) -> str:
    settings_obj = FacultySettings.objects.first()
    if not settings_obj:
        return 'Fakultet portali'
    return settings_obj.get_localized('faculty_name', lang)


@router.message(StateFilter('*'), CommandStart())
async def cmd_start(message: Message, state: FSMContext) -> None:
    if not message.from_user:
        return
    await state.clear()
    await get_or_create_user(
        telegram_id=message.from_user.id,
        username=message.from_user.username,
        full_name=message.from_user.full_name,
    )
    await message.answer(
        t('uz', 'choose_lang'),
        reply_markup=language_keyboard(),
    )


@router.message(StateFilter('*'), F.text.in_(all_button_texts('btn_language')))
async def choose_language_menu(message: Message, state: FSMContext) -> None:
    if not message.from_user:
        return
    await state.clear()
    await message.answer(
        t('uz', 'choose_lang'),
        reply_markup=language_keyboard(),
    )


@router.message(StateFilter('*'), F.text.in_(list(LANG_BUTTONS.keys())))
async def on_language_selected(message: Message, state: FSMContext) -> None:
    if not message.from_user or not message.text:
        return
    await state.clear()
    lang = LANG_BUTTONS[message.text]
    await get_or_create_user(
        telegram_id=message.from_user.id,
        username=message.from_user.username,
        full_name=message.from_user.full_name,
    )
    lang = await set_user_language(message.from_user.id, lang)
    faculty_name = await _get_faculty_name(lang)

    await message.answer(t(lang, 'lang_saved'))
    await message.answer(
        t(
            lang,
            'welcome',
            name=escape(message.from_user.full_name),
            faculty=escape(faculty_name),
        ),
        reply_markup=main_menu_keyboard(lang),
    )
