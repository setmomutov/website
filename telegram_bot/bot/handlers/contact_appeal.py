"""Aloqa ma'lumotlari va FSM orqali onlayn murojaat yuborish handlerlari."""

from aiogram import F, Router
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import CallbackQuery, Message
from django.utils.html import escape

from ..keyboards import (
    appeal_topics_keyboard,
    cancel_keyboard,
    contact_keyboard,
    main_menu_keyboard,
)
from ..services import create_student_appeal, get_contact_info, get_user_language
from ..texts import all_button_texts, t

router = Router(name='contact_appeal')


class AppealForm(StatesGroup):
    full_name = State()
    status_or_group = State()
    contact = State()
    topic = State()
    message = State()


@router.message(F.text.in_(all_button_texts('btn_contact')))
async def show_contact_info(message: Message) -> None:
    if not message.from_user:
        return
    lang = await get_user_language(message.from_user.id)
    info = await get_contact_info(lang)
    if not info:
        await message.answer(t(lang, 'no_data'))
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

    await message.answer(
        '\n'.join(lines),
        reply_markup=contact_keyboard(info['channel_url'], lang),
    )


@router.message(F.text.in_(all_button_texts('cancel_btn')))
async def cancel_appeal(message: Message, state: FSMContext) -> None:
    if not message.from_user:
        return
    current = await state.get_state()
    if current is None:
        return
    await state.clear()
    lang = await get_user_language(message.from_user.id)
    await message.answer(
        t(lang, 'appeal_cancelled'),
        reply_markup=main_menu_keyboard(lang),
    )


@router.message(F.text.in_(all_button_texts('btn_appeal')))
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


@router.callback_query(AppealForm.topic, F.data.startswith('appeal:topic:'))
async def process_appeal_topic(callback: CallbackQuery, state: FSMContext) -> None:
    if not callback.from_user or not callback.data:
        return
    topic = callback.data.split(':')[2]
    await state.update_data(topic=topic)
    await state.set_state(AppealForm.message)
    lang = await get_user_language(callback.from_user.id)
    if callback.message:
        await callback.message.answer(t(lang, 'appeal_step_message'))
    await callback.answer()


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
