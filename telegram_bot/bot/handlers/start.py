"""/start, til tanlash va bosh menyu handlerlari."""

from aiogram import F, Router
from aiogram.filters import CommandStart
from aiogram.types import CallbackQuery, Message
from asgiref.sync import sync_to_async
from django.utils.html import escape

from portal.models import FacultySettings

from ..keyboards import language_keyboard, main_menu_keyboard
from ..services import get_or_create_user, get_user_language, set_user_language
from ..texts import all_button_texts, t

router = Router(name='start')


@sync_to_async
def _get_faculty_name(lang: str) -> str:
    settings_obj = FacultySettings.objects.first()
    if not settings_obj:
        return 'Fakultet portali'
    return settings_obj.get_localized('faculty_name', lang)


@router.message(CommandStart())
async def cmd_start(message: Message) -> None:
    if not message.from_user:
        return
    await get_or_create_user(
        telegram_id=message.from_user.id,
        username=message.from_user.username,
        full_name=message.from_user.full_name,
    )
    await message.answer(
        t('uz', 'choose_lang'),
        reply_markup=language_keyboard(),
    )


@router.message(F.text.in_(all_button_texts('btn_language')))
async def choose_language_menu(message: Message) -> None:
    await message.answer(
        t('uz', 'choose_lang'),
        reply_markup=language_keyboard(),
    )


@router.callback_query(F.data.startswith('lang:'))
async def on_language_selected(callback: CallbackQuery) -> None:
    if not callback.from_user or not callback.data:
        return
    lang = callback.data.split(':', 1)[1]
    await get_or_create_user(
        telegram_id=callback.from_user.id,
        username=callback.from_user.username,
        full_name=callback.from_user.full_name,
    )
    lang = await set_user_language(callback.from_user.id, lang)
    faculty_name = await _get_faculty_name(lang)

    if callback.message:
        await callback.message.edit_text(t(lang, 'lang_saved'))
        await callback.message.answer(
            t(
                lang,
                'welcome',
                name=escape(callback.from_user.full_name),
                faculty=escape(faculty_name),
            ),
            reply_markup=main_menu_keyboard(lang),
        )
    await callback.answer()


@router.message(
    F.text.in_(
        all_button_texts('btn_science')
        + all_button_texts('btn_news')
        + all_button_texts('btn_appeal')
        + all_button_texts('btn_contact')
    )
)
async def coming_soon_sections(message: Message) -> None:
    if not message.from_user:
        return
    lang = await get_user_language(message.from_user.id)
    await message.answer(t(lang, 'coming_soon'))
