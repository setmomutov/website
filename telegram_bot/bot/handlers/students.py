"""Talabalar bo'limi handlerlari (dars va imtihon jadvallari, tyutorlar, to'garaklar, HEMIS)."""

from aiogram import F, Router
from aiogram.filters import StateFilter
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import Message
from django.utils.html import escape

from ..keyboards import (
    exams_nav_keyboard,
    items_reply_keyboard,
    life_detail_keyboard,
    main_menu_keyboard,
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
from ..utils import build_unique_label_map, format_bounded_list, send_pdf_document

router = Router(name='students')


class StudentsMenu(StatesGroup):
    root = State()
    sched_courses = State()
    sched_list = State()
    exams = State()
    life_list = State()
    life_detail = State()


def _resolve_course_year(text: str, lang: str) -> int | None:
    for n in (1, 2, 3, 4):
        if text == t(lang, 'course_n', n=n):
            return n
    return None


async def _show_students_root(message: Message, state: FSMContext, lang: str) -> None:
    hemis_url = await get_hemis_url()
    await state.set_state(StudentsMenu.root)
    await state.update_data(hemis_url=hemis_url)
    await message.answer(
        t(lang, 'stu_menu_title'),
        reply_markup=students_root_keyboard(lang, has_hemis=bool(hemis_url)),
    )


@router.message(StateFilter('*'), F.text.in_(all_button_texts('btn_students')))
async def show_students_menu(message: Message, state: FSMContext) -> None:
    if not message.from_user:
        return
    lang = await get_user_language(message.from_user.id)
    await _show_students_root(message, state, lang)


@router.message(StudentsMenu.root, F.text.in_(all_button_texts('back_btn')))
async def back_from_students_root(message: Message, state: FSMContext) -> None:
    if not message.from_user:
        return
    await state.clear()
    lang = await get_user_language(message.from_user.id)
    await message.answer(t(lang, 'main_menu_msg'), reply_markup=main_menu_keyboard(lang))


@router.message(StudentsMenu.root, F.text.in_(all_button_texts('stu_hemis')))
async def show_hemis_link(message: Message, state: FSMContext) -> None:
    if not message.from_user:
        return
    lang = await get_user_language(message.from_user.id)
    hemis_url = (await state.get_data()).get('hemis_url') or await get_hemis_url()
    if not hemis_url:
        await message.answer(t(lang, 'no_data'))
        return
    await message.answer(f"🔗 <a href=\"{escape(hemis_url)}\">{escape(hemis_url)}</a>")


# --- Dars jadvallari (PDF) ---

async def _show_schedule_courses(message: Message, state: FSMContext, lang: str) -> None:
    await state.set_state(StudentsMenu.sched_courses)
    await message.answer(t(lang, 'choose_course'), reply_markup=schedule_courses_keyboard(lang))


async def _show_schedule_page(
    message: Message,
    state: FSMContext,
    lang: str,
    course_year: int,
    page: int,
) -> None:
    items, has_prev, has_next = await get_class_schedules_page(course_year=course_year, page=page)
    if not items:
        await message.answer(t(lang, 'no_data'))
        return
    sched_map = build_unique_label_map(items, 'label')
    await state.set_state(StudentsMenu.sched_list)
    await state.update_data(sched_course=course_year, sched_page=page, sched_map=sched_map)
    await message.answer(
        t(lang, 'choose_group_schedule'),
        reply_markup=items_reply_keyboard(list(sched_map.keys()), lang, has_prev, has_next),
    )


@router.message(StudentsMenu.root, F.text.in_(all_button_texts('stu_schedules')))
async def menu_schedule_courses(message: Message, state: FSMContext) -> None:
    if not message.from_user:
        return
    lang = await get_user_language(message.from_user.id)
    await _show_schedule_courses(message, state, lang)


@router.message(StudentsMenu.sched_courses, F.text.in_(all_button_texts('back_btn')))
async def back_from_sched_courses(message: Message, state: FSMContext) -> None:
    if not message.from_user:
        return
    lang = await get_user_language(message.from_user.id)
    await _show_students_root(message, state, lang)


@router.message(StudentsMenu.sched_courses, F.text)
async def select_schedule_course(message: Message, state: FSMContext) -> None:
    if not message.from_user or not message.text:
        return
    lang = await get_user_language(message.from_user.id)
    course_year = _resolve_course_year(message.text, lang)
    if not course_year:
        await message.answer(t(lang, 'invalid_choice'))
        return
    await _show_schedule_page(message, state, lang, course_year, 0)


@router.message(StudentsMenu.sched_list, F.text.in_(all_button_texts('prev_btn')))
async def sched_prev_page(message: Message, state: FSMContext) -> None:
    if not message.from_user:
        return
    lang = await get_user_language(message.from_user.id)
    data = await state.get_data()
    page = max(data.get('sched_page', 0) - 1, 0)
    await _show_schedule_page(message, state, lang, data.get('sched_course', 1), page)


@router.message(StudentsMenu.sched_list, F.text.in_(all_button_texts('next_btn')))
async def sched_next_page(message: Message, state: FSMContext) -> None:
    if not message.from_user:
        return
    lang = await get_user_language(message.from_user.id)
    data = await state.get_data()
    page = data.get('sched_page', 0) + 1
    await _show_schedule_page(message, state, lang, data.get('sched_course', 1), page)


@router.message(StudentsMenu.sched_list, F.text.in_(all_button_texts('back_btn')))
async def back_from_sched_list(message: Message, state: FSMContext) -> None:
    if not message.from_user:
        return
    lang = await get_user_language(message.from_user.id)
    await _show_schedule_courses(message, state, lang)


@router.message(StudentsMenu.sched_list, F.text)
async def send_schedule_file(message: Message, state: FSMContext) -> None:
    if not message.from_user or not message.text:
        return
    lang = await get_user_language(message.from_user.id)
    sched_id = (await state.get_data()).get('sched_map', {}).get(message.text)
    if not sched_id:
        await message.answer(t(lang, 'invalid_choice'))
        return
    path, caption, filename = await get_class_schedule_file(sched_id)
    await send_pdf_document(message, path, caption, lang, filename=filename, raw_html=True)


# --- Imtihon grafiklari ---

async def _show_exams_page(message: Message, state: FSMContext, lang: str, page: int) -> None:
    items, has_prev, has_next = await get_exam_schedules_page(page=page, lang=lang)
    if not items:
        await message.answer(t(lang, 'no_data'))
        return

    entries = [
        (
            f"📌 <b>{escape(e['group'])}</b> — {escape(e['subject'])} ({escape(e['type'])})\n"
            f"   🗓 {e['date']} ⏰ {e['time']} | 🚪 {escape(e['room'])}\n"
            f"   👤 {escape(e['examiner'])}\n"
        )
        for e in items
    ]

    await state.set_state(StudentsMenu.exams)
    await state.update_data(exams_page=page)
    await message.answer(
        format_bounded_list(t(lang, 'exams_header'), entries, lang),
        reply_markup=exams_nav_keyboard(has_prev, has_next, lang),
    )


@router.message(StudentsMenu.root, F.text.in_(all_button_texts('stu_exams')))
async def menu_exams_list(message: Message, state: FSMContext) -> None:
    if not message.from_user:
        return
    lang = await get_user_language(message.from_user.id)
    await _show_exams_page(message, state, lang, 0)


@router.message(StudentsMenu.exams, F.text.in_(all_button_texts('prev_btn')))
async def exams_prev_page(message: Message, state: FSMContext) -> None:
    if not message.from_user:
        return
    lang = await get_user_language(message.from_user.id)
    page = max((await state.get_data()).get('exams_page', 0) - 1, 0)
    await _show_exams_page(message, state, lang, page)


@router.message(StudentsMenu.exams, F.text.in_(all_button_texts('next_btn')))
async def exams_next_page(message: Message, state: FSMContext) -> None:
    if not message.from_user:
        return
    lang = await get_user_language(message.from_user.id)
    page = (await state.get_data()).get('exams_page', 0) + 1
    await _show_exams_page(message, state, lang, page)


@router.message(StudentsMenu.exams, F.text.in_(all_button_texts('back_btn')))
async def back_from_exams(message: Message, state: FSMContext) -> None:
    if not message.from_user:
        return
    lang = await get_user_language(message.from_user.id)
    await _show_students_root(message, state, lang)


# --- Tyutorlar ---

@router.message(StudentsMenu.root, F.text.in_(all_button_texts('stu_tutors')))
async def show_tutors_list(message: Message) -> None:
    if not message.from_user:
        return
    lang = await get_user_language(message.from_user.id)
    tutors = await get_tutors()
    if not tutors:
        await message.answer(t(lang, 'no_data'))
        return

    entries = []
    for idx, item in enumerate(tutors, start=1):
        tg_part = f" | @{escape(item['tg_username'])}" if item['tg_username'] else ''
        entries.append(
            f"{idx}. <b>{escape(item['full_name'])}</b>\n"
            f"   🎓 {t(lang, 'groups_label')}: {escape(item['groups'])}\n"
            f"   📞 {escape(item['phone'])}{tg_part}\n"
        )
    await message.answer(format_bounded_list(t(lang, 'tutors_header'), entries, lang))


# --- To'garaklar va talabalar hayoti ---

async def _show_life_page(message: Message, state: FSMContext, lang: str, page: int) -> None:
    items, has_prev, has_next = await get_student_life_page(page=page, lang=lang)
    if not items:
        await message.answer(t(lang, 'no_data'))
        return
    life_map = build_unique_label_map(items, 'label')
    await state.set_state(StudentsMenu.life_list)
    await state.update_data(life_page=page, life_map=life_map)
    await message.answer(
        t(lang, 'choose_life_item'),
        reply_markup=items_reply_keyboard(list(life_map.keys()), lang, has_prev, has_next),
    )


@router.message(StudentsMenu.root, F.text.in_(all_button_texts('stu_life')))
async def menu_student_life_list(message: Message, state: FSMContext) -> None:
    if not message.from_user:
        return
    lang = await get_user_language(message.from_user.id)
    await _show_life_page(message, state, lang, 0)


@router.message(StudentsMenu.life_list, F.text.in_(all_button_texts('prev_btn')))
async def life_prev_page(message: Message, state: FSMContext) -> None:
    if not message.from_user:
        return
    lang = await get_user_language(message.from_user.id)
    page = max((await state.get_data()).get('life_page', 0) - 1, 0)
    await _show_life_page(message, state, lang, page)


@router.message(StudentsMenu.life_list, F.text.in_(all_button_texts('next_btn')))
async def life_next_page(message: Message, state: FSMContext) -> None:
    if not message.from_user:
        return
    lang = await get_user_language(message.from_user.id)
    page = (await state.get_data()).get('life_page', 0) + 1
    await _show_life_page(message, state, lang, page)


@router.message(StudentsMenu.life_list, F.text.in_(all_button_texts('back_btn')))
async def back_from_life_list(message: Message, state: FSMContext) -> None:
    if not message.from_user:
        return
    lang = await get_user_language(message.from_user.id)
    await _show_students_root(message, state, lang)


@router.message(StudentsMenu.life_list, F.text)
async def show_student_life_detail(message: Message, state: FSMContext) -> None:
    if not message.from_user or not message.text:
        return
    lang = await get_user_language(message.from_user.id)
    item_id = (await state.get_data()).get('life_map', {}).get(message.text)
    if not item_id:
        await message.answer(t(lang, 'invalid_choice'))
        return
    item = await get_student_life_detail(item_id, lang)
    if not item:
        await message.answer(t(lang, 'no_data'))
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

    await state.set_state(StudentsMenu.life_detail)
    await state.update_data(current_life_id=item_id)
    await message.answer('\n'.join(lines), reply_markup=life_detail_keyboard(item['has_pdf'], lang))


@router.message(StudentsMenu.life_detail, F.text.in_(all_button_texts('stu_pdf_btn')))
async def send_student_life_pdf(message: Message, state: FSMContext) -> None:
    if not message.from_user:
        return
    lang = await get_user_language(message.from_user.id)
    item_id = (await state.get_data()).get('current_life_id')
    if not item_id:
        return
    path, caption, filename = await get_student_life_pdf_file(item_id, lang)
    await send_pdf_document(message, path, caption, lang, filename=filename)


@router.message(StudentsMenu.life_detail, F.text.in_(all_button_texts('back_btn')))
async def back_from_life_detail(message: Message, state: FSMContext) -> None:
    if not message.from_user:
        return
    lang = await get_user_language(message.from_user.id)
    page = (await state.get_data()).get('life_page', 0)
    await _show_life_page(message, state, lang, page)


@router.message(
    StateFilter(
        StudentsMenu.root,
        StudentsMenu.exams,
        StudentsMenu.life_detail,
    ),
    F.text,
)
async def students_invalid_choice(message: Message) -> None:
    if not message.from_user:
        return
    lang = await get_user_language(message.from_user.id)
    await message.answer(t(lang, 'invalid_choice'))
