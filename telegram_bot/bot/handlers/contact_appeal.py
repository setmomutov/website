"""Aloqa ma'lumotlari va FSM orqali onlayn murojaat yuborish handlerlari."""

from aiogram import F, Router
from aiogram.filters import StateFilter
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import Message
from django.utils.html import escape

from ..keyboards import (
    appeal_topics_keyboard,
    cancel_keyboard,
    main_menu_keyboard,
)
from ..services import create_student_appeal, get_contact_info, get_user_language
from ..texts import all_button_texts, t

router = Router(name='contact_appeal')

TOPIC_KEYS = [
    'schedule',
    'scholarship_contract',
    'academic_reference',
    'dean_reception',
    'suggestion_complaint',
]


def _resolve_topic_key(text: str) -> str | None:
    for key in TOPIC_KEYS:
        if text in all_button_texts(f'topic_{key}'):
            return key
    return None


class AppealForm(StatesGroup):
    full_name = State()
    status_or_group = State()
    contact = State()
    topic = State()
    message = State()


APPEAL_STATES = (
    AppealForm.full_name,
    AppealForm.status_or_group,
    AppealForm.contact,
    AppealForm.topic,
    AppealForm.message,
)


@router.message(StateFilter('*'), F.text.in_(all_button_texts('btn_contact')))
async def show_contact_info(message: Message, state: FSMContext) -> None:
    if not message.from_user:
        return
    await state.clear()
    lang = await get_user_language(message.from_user.id)
    info = await get_contact_info(lang)
    if not info:
        await message.answer(t(lang, 'no_data'), reply_markup=main_menu_keyboard(lang))
        return

    lines = [t(lang, 'contact_header')]
    if info['address']:
        lines.append(f"📍 <b>{t(lang, 'contact_address')}:</b> {escape(info['address'])}")
    if info['landmark']:
        lines.append(f"🧭 <b>{t(lang, 'contact_landmark')}:</b> {escape(info['landmark'])}")
    if info['transport']:
        lines.append(f"🚇 <b>{t(lang, 'contact_transport')}:</b> {escape(info['transport'])}")
    if info['phones']:
        lines.append(f"📞 <b>{t(lang, 'phone')}:</b> {escape(info['phones'])}")
    if info['email']:
        lines.append(f"📧 {escape(info['email'])}")
    if info['hours']:
        lines.append(f"🕒 <b>{t(lang, 'contact_hours')}:</b> {escape(info['hours'])}")
    if info['channel_url']:
        lines.append(
            f"\n📢 <a href=\"{escape(info['channel_url'])}\">{t(lang, 'contact_channel_btn')}</a>"
        )

    await message.answer('\n'.join(lines), reply_markup=main_menu_keyboard(lang))


@router.message(StateFilter(*APPEAL_STATES), F.text.in_(all_button_texts('cancel_btn')))
async def cancel_appeal(message: Message, state: FSMContext) -> None:
    if not message.from_user:
        return
    await state.clear()
    lang = await get_user_language(message.from_user.id)
    await message.answer(
        t(lang, 'appeal_cancelled'),
        reply_markup=main_menu_keyboard(lang),
    )


@router.message(StateFilter('*'), F.text.in_(all_button_texts('btn_appeal')))
async def start_appeal(message: Message, state: FSMContext) -> None:
    if not message.from_user:
        return
    await state.clear()
    lang = await get_user_language(message.from_user.id)
    await state.set_state(AppealForm.full_name)
    await message.answer(
        t(lang, 'appeal_step_name'),
        reply_markup=cancel_keyboard(lang),
    )


@router.message(AppealForm.full_name, F.text)
async def process_appeal_name(message: Message, state: FSMContext) -> None:
    if not message.from_user or not message.text:
        return
    await state.update_data(full_name=message.text.strip())
    await state.set_state(AppealForm.status_or_group)
    lang = await get_user_language(message.from_user.id)
    await message.answer(t(lang, 'appeal_step_group'))


@router.message(AppealForm.status_or_group, F.text)
async def process_appeal_group(message: Message, state: FSMContext) -> None:
    if not message.from_user or not message.text:
        return
    await state.update_data(status_or_group=message.text.strip())
    await state.set_state(AppealForm.contact)
    lang = await get_user_language(message.from_user.id)
    await message.answer(t(lang, 'appeal_step_contact'))


@router.message(AppealForm.contact, F.text)
async def process_appeal_contact(message: Message, state: FSMContext) -> None:
    if not message.from_user or not message.text:
        return
    await state.update_data(contact=message.text.strip())
    await state.set_state(AppealForm.topic)
    lang = await get_user_language(message.from_user.id)
    await message.answer(
        t(lang, 'appeal_step_topic'),
        reply_markup=appeal_topics_keyboard(lang),
    )


@router.message(AppealForm.topic, F.text)
async def process_appeal_topic(message: Message, state: FSMContext) -> None:
    if not message.from_user or not message.text:
        return
    lang = await get_user_language(message.from_user.id)
    topic = _resolve_topic_key(message.text.strip())
    if not topic:
        await message.answer(
            t(lang, 'appeal_step_topic'),
            reply_markup=appeal_topics_keyboard(lang),
        )
        return
    await state.update_data(topic=topic)
    await state.set_state(AppealForm.message)
    await message.answer(
        t(lang, 'appeal_step_message'),
        reply_markup=cancel_keyboard(lang),
    )


@router.message(AppealForm.message, F.text)
async def process_appeal_message(message: Message, state: FSMContext) -> None:
    if not message.from_user or not message.text:
        return
    data = await state.get_data()
    appeal_id = await create_student_appeal(
        full_name=data.get('full_name', ''),
        status_or_group=data.get('status_or_group', ''),
        contact=data.get('contact', ''),
        topic=data.get('topic', 'schedule'),
        message=message.text.strip(),
    )
    await state.clear()
    lang = await get_user_language(message.from_user.id)
    await message.answer(
        t(lang, 'appeal_saved', id=appeal_id),
        reply_markup=main_menu_keyboard(lang),
    )


@router.message(StateFilter(*APPEAL_STATES), ~F.text)
async def appeal_non_text_message(message: Message, state: FSMContext) -> None:
    if not message.from_user:
        return
    lang = await get_user_language(message.from_user.id)
    current_state = await state.get_state()
    markup = (
        appeal_topics_keyboard(lang)
        if current_state == AppealForm.topic.state
        else cancel_keyboard(lang)
    )
    await message.answer(
        t(lang, 'appeal_text_only'),
        reply_markup=markup,
    )
