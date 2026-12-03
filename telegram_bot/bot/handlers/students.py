"""Talabalar bo'limi handlerlari (dars va imtihon jadvallari, tyutorlar, to'garaklar, HEMIS)."""

from aiogram import F, Router
from aiogram.types import CallbackQuery, InlineKeyboardButton, InlineKeyboardMarkup, Message
from django.utils.html import escape

from ..keyboards import (
    life_detail_keyboard,
    paginated_list_keyboard,
    schedule_courses_keyboard,
    students_root_keyboard,
)
from ..services import (
    get_class_schedule_file,
    get_class_schedules_page,
    get_exam_schedules_page,
    get_hemis_url,
    get_student_life_detail,
    get_student_life_page,
    get_student_life_pdf_file,
    get_tutors,
    get_user_language,
)
from ..texts import all_button_texts, t
from ..utils import send_pdf_document

router = Router(name='students')


@router.message(F.text.in_(all_button_texts('btn_students')))
async def show_students_menu(message: Message) -> None:
    if not message.from_user:
        return
    lang = await get_user_language(message.from_user.id)
    hemis_url = await get_hemis_url()
    await message.answer(
        t(lang, 'stu_menu_title'),
        reply_markup=students_root_keyboard(lang, hemis_url=hemis_url),
    )


@router.callback_query(F.data == 'stu:menu')
async def cb_students_menu(callback: CallbackQuery) -> None:
    if not callback.from_user or not callback.message:
        return
    lang = await get_user_language(callback.from_user.id)
    hemis_url = await get_hemis_url()
    await callback.message.edit_text(
        t(lang, 'stu_menu_title'),
        reply_markup=students_root_keyboard(lang, hemis_url=hemis_url),
    )
    await callback.answer()


# --- Dars jadvallari (PDF) ---

@router.callback_query(F.data == 'stu:sched_courses')
async def cb_schedule_courses(callback: CallbackQuery) -> None:
    if not callback.from_user or not callback.message:
        return
    lang = await get_user_language(callback.from_user.id)
    await callback.message.edit_text(
        t(lang, 'choose_course'),
        reply_markup=schedule_courses_keyboard(lang),
    )
    await callback.answer()


@router.callback_query(F.data.startswith('stu:sched_course:'))
async def cb_schedule_list(callback: CallbackQuery) -> None:
    if not callback.from_user or not callback.data or not callback.message:
        return
    lang = await get_user_language(callback.from_user.id)
    _, _, course_str, page_str = callback.data.split(':')
    course_year = int(course_str)
    page = int(page_str)
    items, has_prev, has_next = await get_class_schedules_page(course_year=course_year, page=page)
    if not items:
        await callback.answer(t(lang, 'no_data'), show_alert=True)
        return

    kb = paginated_list_keyboard(
        items=[(item['label'], f"stu:sched_send:{item['id']}") for item in items],
        page=page,
        has_prev=has_prev,
        has_next=has_next,
        page_prefix=f'stu:sched_course:{course_year}',
        back_cb='stu:sched_courses',
        lang=lang,
    )
    await callback.message.edit_text(t(lang, 'choose_group_schedule'), reply_markup=kb)
    await callback.answer()


@router.callback_query(F.data.startswith('stu:sched_send:'))
async def cb_schedule_send(callback: CallbackQuery) -> None:
    if not callback.from_user or not callback.data:
        return
    lang = await get_user_language(callback.from_user.id)
    sched_id = int(callback.data.split(':')[2])
    path, caption, filename = await get_class_schedule_file(sched_id)
    await send_pdf_document(callback, path, caption, lang, filename=filename)


# --- Imtihon grafiklari ---

@router.callback_query(F.data.startswith('stu:exams:'))
async def cb_exams_list(callback: CallbackQuery) -> None:
    if not callback.from_user or not callback.data or not callback.message:
        return
    lang = await get_user_language(callback.from_user.id)
    page = int(callback.data.split(':')[2])
    items, has_prev, has_next = await get_exam_schedules_page(page=page, lang=lang)
    if not items:
        await callback.answer(t(lang, 'no_data'), show_alert=True)
        return

    lines = [t(lang, 'exams_header')]
    for e in items:
        lines.append(
            f"📌 <b>{escape(e['group'])}</b> — {escape(e['subject'])} ({escape(e['type'])})\n"
            f"   🗓 {e['date']} ⏰ {e['time']} | 🚪 {escape(e['room'])}\n"
            f"   👤 {escape(e['examiner'])}\n"
        )

    nav_row = []
    if has_prev:
        nav_row.append(InlineKeyboardButton(text=t(lang, 'prev_btn'), callback_data=f'stu:exams:{page - 1}'))
    if has_next:
        nav_row.append(InlineKeyboardButton(text=t(lang, 'next_btn'), callback_data=f'stu:exams:{page + 1}'))
    rows = [nav_row] if nav_row else []
    rows.append([InlineKeyboardButton(text=t(lang, 'back_btn'), callback_data='stu:menu')])

    await callback.message.edit_text(
        '\n'.join(lines),
        reply_markup=InlineKeyboardMarkup(inline_keyboard=rows),
    )
    await callback.answer()


# --- Tyutorlar ---

@router.callback_query(F.data == 'stu:tutors')
async def cb_tutors_list(callback: CallbackQuery) -> None:
    if not callback.from_user or not callback.message:
        return
    lang = await get_user_language(callback.from_user.id)
    tutors = await get_tutors()
    if not tutors:
        await callback.answer(t(lang, 'no_data'), show_alert=True)
        return

    lines = [t(lang, 'tutors_header')]
    for idx, item in enumerate(tutors, start=1):
        tg_part = f" | @{escape(item['tg_username'])}" if item['tg_username'] else ''
        lines.append(
            f"{idx}. <b>{escape(item['full_name'])}</b>\n"
            f"   🎓 {t(lang, 'groups_label')}: {escape(item['groups'])}\n"
            f"   📞 {escape(item['phone'])}{tg_part}\n"
        )
    await callback.message.edit_text(
        '\n'.join(lines),
        reply_markup=InlineKeyboardMarkup(
            inline_keyboard=[[InlineKeyboardButton(text=t(lang, 'back_btn'), callback_data='stu:menu')]]
        ),
    )
    await callback.answer()


# --- To'garaklar va talabalar hayoti ---

@router.callback_query(F.data.startswith('stu:life:'))
async def cb_student_life_list(callback: CallbackQuery) -> None:
    if not callback.from_user or not callback.data or not callback.message:
        return
    lang = await get_user_language(callback.from_user.id)
    page = int(callback.data.split(':')[2])
    items, has_prev, has_next = await get_student_life_page(page=page, lang=lang)
    if not items:
        await callback.answer(t(lang, 'no_data'), show_alert=True)
        return

    kb = paginated_list_keyboard(
        items=[(item['label'], f"stu:life_detail:{item['id']}") for item in items],
        page=page,
        has_prev=has_prev,
        has_next=has_next,
        page_prefix='stu:life',
        back_cb='stu:menu',
        lang=lang,
    )
    await callback.message.edit_text(t(lang, 'choose_life_item'), reply_markup=kb)
    await callback.answer()


@router.callback_query(F.data.startswith('stu:life_detail:'))
async def cb_student_life_detail(callback: CallbackQuery) -> None:
    if not callback.from_user or not callback.data or not callback.message:
        return
    lang = await get_user_language(callback.from_user.id)
    item_id = int(callback.data.split(':')[2])
    item = await get_student_life_detail(item_id, lang)
    if not item:
        await callback.answer(t(lang, 'no_data'), show_alert=True)
        return

    lines = [
        f"🎭 <b>{escape(item['title'])}</b>",
        f"🏷 <i>{escape(item['category'])}</i>",
    ]
    if item['schedule']:
        lines.append(f"🕒 {escape(item['schedule'])}")
    if item['coordinator']:
        lines.append(f"👤 {escape(item['coordinator'])}")
    if item['location']:
        lines.append(f"📍 {escape(item['location'])}")
    if item['content']:
        content = item['content'][:700] + ('...' if len(item['content']) > 700 else '')
        lines.extend(['', escape(content)])

    await callback.message.edit_text(
        '\n'.join(lines),
        reply_markup=life_detail_keyboard(item_id, item['has_pdf'], lang),
    )
    await callback.answer()


@router.callback_query(F.data.startswith('stu:life_pdf:'))
async def cb_student_life_pdf(callback: CallbackQuery) -> None:
    if not callback.from_user or not callback.data:
        return
    lang = await get_user_language(callback.from_user.id)
    item_id = int(callback.data.split(':')[2])
    path, caption, filename = await get_student_life_pdf_file(item_id, lang)
    await send_pdf_document(callback, path, caption, lang, filename=filename)
