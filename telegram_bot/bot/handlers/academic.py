"""Kafedralar, professor-o'qituvchilar, ta'lim yo'nalishlari va o'quv hujjatlari (PDF) handlerlari."""

from aiogram import F, Router
from aiogram.filters import StateFilter
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import Message
from django.utils.html import escape

from ..keyboards import (
    department_detail_keyboard,
    departments_root_keyboard,
    doc_types_keyboard,
    items_reply_keyboard,
    main_menu_keyboard,
    program_detail_keyboard,
    program_levels_keyboard,
    staff_detail_keyboard,
)
from ..services import (
    get_department_detail,
    get_department_teachers,
    get_departments,
    get_document_file,
    get_documents_page,
    get_program_detail,
    get_program_pdf_file,
    get_programs_by_level,
    get_staff_cv_file,
    get_staff_detail,
    get_staff_page,
    get_user_language,
)
from ..texts import all_button_texts, t
from ..utils import build_unique_label_map, format_bounded_list, send_pdf_document

router = Router(name='academic')

DEGREE_KEYS = {
    'deg_bachelor': 'bachelor',
    'deg_master': 'master',
    'deg_phd': 'phd',
}

DOC_TYPE_KEYS = {
    'doc_schedule': 'schedule',
    'doc_syllabus': 'syllabus',
    'doc_regulation': 'regulation',
    'doc_methodical': 'methodical',
}


class AcademicMenu(StatesGroup):
    root = State()
    dept_list = State()
    dept_detail = State()
    staff_list = State()
    staff_detail = State()
    prog_levels = State()
    prog_list = State()
    prog_detail = State()
    doc_types = State()
    doc_list = State()


def _match_key(text: str, mapping: dict[str, str]) -> str | None:
    for btn_key, value in mapping.items():
        if text in all_button_texts(btn_key):
            return value
    return None


async def _show_academic_root(message: Message, state: FSMContext, lang: str) -> None:
    await state.set_state(AcademicMenu.root)
    await message.answer(
        t(lang, 'dept_menu_title'),
        reply_markup=departments_root_keyboard(lang),
    )


@router.message(StateFilter('*'), F.text.in_(all_button_texts('btn_departments')))
async def show_academic_menu(message: Message, state: FSMContext) -> None:
    if not message.from_user:
        return
    lang = await get_user_language(message.from_user.id)
    await _show_academic_root(message, state, lang)


@router.message(AcademicMenu.root, F.text.in_(all_button_texts('back_btn')))
async def back_from_academic_root(message: Message, state: FSMContext) -> None:
    if not message.from_user:
        return
    await state.clear()
    lang = await get_user_language(message.from_user.id)
    await message.answer(t(lang, 'main_menu_msg'), reply_markup=main_menu_keyboard(lang))


# --- Kafedralar ---

async def _show_departments_list(message: Message, state: FSMContext, lang: str) -> None:
    depts = await get_departments(lang)
    if not depts:
        await message.answer(t(lang, 'no_data'))
        return
    dept_map = build_unique_label_map(depts, 'name')
    await state.set_state(AcademicMenu.dept_list)
    await state.update_data(dept_map=dept_map)
    await message.answer(
        t(lang, 'choose_department'),
        reply_markup=items_reply_keyboard(list(dept_map.keys()), lang),
    )


@router.message(AcademicMenu.root, F.text.in_(all_button_texts('sub_departments')))
async def menu_departments_list(message: Message, state: FSMContext) -> None:
    if not message.from_user:
        return
    lang = await get_user_language(message.from_user.id)
    await _show_departments_list(message, state, lang)


@router.message(AcademicMenu.dept_list, F.text.in_(all_button_texts('back_btn')))
async def back_from_dept_list(message: Message, state: FSMContext) -> None:
    if not message.from_user:
        return
    lang = await get_user_language(message.from_user.id)
    await _show_academic_root(message, state, lang)


@router.message(AcademicMenu.dept_list, F.text)
async def show_department_detail(message: Message, state: FSMContext) -> None:
    if not message.from_user or not message.text:
        return
    lang = await get_user_language(message.from_user.id)
    data = await state.get_data()
    dept_id = data.get('dept_map', {}).get(message.text)
    if not dept_id:
        await message.answer(t(lang, 'invalid_choice'))
        return
    dept = await get_department_detail(dept_id, lang)
    if not dept:
        await message.answer(t(lang, 'no_data'))
        return

    lines = [f"🏫 <b>{escape(dept['name'])}</b>"]
    if dept['code']:
        lines[0] += f" ({escape(dept['code'])})"
    if dept['short_description']:
        lines.extend(['', escape(dept['short_description'])])
    lines.extend([
        '',
        f"👤 <b>{t(lang, 'dept_head')}:</b> {escape(dept['head_name'])} ({escape(dept['head_degree'])})",
    ])
    if dept['head_reception']:
        lines.append(f"🕒 {t(lang, 'reception')}: {escape(dept['head_reception'])}")
    if dept['room']:
        lines.append(f"🚪 {t(lang, 'room')}: {escape(dept['room'])}")
    if dept['phone']:
        lines.append(f"📞 {t(lang, 'phone')}: {escape(dept['phone'])}")
    if dept['email']:
        lines.append(f"📧 {escape(dept['email'])}")
    if dept['research']:
        lines.append(f"\n🔬 <b>{t(lang, 'dept_research')}:</b>")
        for area in dept['research'][:6]:
            lines.append(f"  • {escape(area)}")

    await state.set_state(AcademicMenu.dept_detail)
    await state.update_data(current_dept_id=dept_id)
    await message.answer('\n'.join(lines), reply_markup=department_detail_keyboard(lang))


@router.message(AcademicMenu.dept_detail, F.text.in_(all_button_texts('dept_teachers_btn')))
async def show_department_teachers(message: Message, state: FSMContext) -> None:
    if not message.from_user:
        return
    lang = await get_user_language(message.from_user.id)
    dept_id = (await state.get_data()).get('current_dept_id')
    if not dept_id:
        return
    teachers = await get_department_teachers(dept_id, lang)
    if not teachers:
        await message.answer(t(lang, 'no_data'))
        return

    entries = [
        f"{idx}. <b>{escape(item['full_name'])}</b>\n"
        f"   {escape(item['position'])} — {escape(item['degree'])}"
        for idx, item in enumerate(teachers, start=1)
    ]
    await message.answer(
        format_bounded_list(f"👨‍🏫 <b>{t(lang, 'dept_teachers_btn')}</b>\n", entries, lang)
    )


@router.message(AcademicMenu.dept_detail, F.text.in_(all_button_texts('back_btn')))
async def back_from_dept_detail(message: Message, state: FSMContext) -> None:
    if not message.from_user:
        return
    lang = await get_user_language(message.from_user.id)
    await _show_departments_list(message, state, lang)


# --- Professor-o'qituvchilar ---

async def _show_staff_page(message: Message, state: FSMContext, lang: str, page: int) -> None:
    items, has_prev, has_next = await get_staff_page(page=page, lang=lang)
    if not items:
        await message.answer(t(lang, 'no_data'))
        return
    staff_map = build_unique_label_map(items, 'label')
    await state.set_state(AcademicMenu.staff_list)
    await state.update_data(staff_page=page, staff_map=staff_map)
    await message.answer(
        t(lang, 'choose_staff'),
        reply_markup=items_reply_keyboard(list(staff_map.keys()), lang, has_prev, has_next),
    )


@router.message(AcademicMenu.root, F.text.in_(all_button_texts('sub_staff')))
async def menu_staff_list(message: Message, state: FSMContext) -> None:
    if not message.from_user:
        return
    lang = await get_user_language(message.from_user.id)
    await _show_staff_page(message, state, lang, 0)


@router.message(AcademicMenu.staff_list, F.text.in_(all_button_texts('prev_btn')))
async def staff_prev_page(message: Message, state: FSMContext) -> None:
    if not message.from_user:
        return
    lang = await get_user_language(message.from_user.id)
    page = max((await state.get_data()).get('staff_page', 0) - 1, 0)
    await _show_staff_page(message, state, lang, page)


@router.message(AcademicMenu.staff_list, F.text.in_(all_button_texts('next_btn')))
async def staff_next_page(message: Message, state: FSMContext) -> None:
    if not message.from_user:
        return
    lang = await get_user_language(message.from_user.id)
    page = (await state.get_data()).get('staff_page', 0) + 1
    await _show_staff_page(message, state, lang, page)


@router.message(AcademicMenu.staff_list, F.text.in_(all_button_texts('back_btn')))
async def back_from_staff_list(message: Message, state: FSMContext) -> None:
    if not message.from_user:
        return
    lang = await get_user_language(message.from_user.id)
    await _show_academic_root(message, state, lang)


@router.message(AcademicMenu.staff_list, F.text)
async def show_staff_detail(message: Message, state: FSMContext) -> None:
    if not message.from_user or not message.text:
        return
    lang = await get_user_language(message.from_user.id)
    staff_id = (await state.get_data()).get('staff_map', {}).get(message.text)
    if not staff_id:
        await message.answer(t(lang, 'invalid_choice'))
        return
    member = await get_staff_detail(staff_id, lang)
    if not member:
        await message.answer(t(lang, 'no_data'))
        return

    lines = [
        f"👨‍🏫 <b>{escape(member['full_name'])}</b>",
        f"💼 {escape(member['position'])}",
        f"🎓 {escape(member['degree'])}",
    ]
    if member['department']:
        lines.append(f"🏫 {escape(member['department'])}")
    if member['research']:
        lines.append(f"🔬 {escape(member['research'])}")
    if member['reception']:
        lines.append(f"🕒 {t(lang, 'reception')}: {escape(member['reception'])}")
    if member['phone']:
        lines.append(f"📞 {t(lang, 'phone')}: {escape(member['phone'])}")
    if member['email']:
        lines.append(f"📧 {escape(member['email'])}")

    await state.set_state(AcademicMenu.staff_detail)
    await state.update_data(current_staff_id=staff_id)
    await message.answer('\n'.join(lines), reply_markup=staff_detail_keyboard(member['has_cv'], lang))


@router.message(AcademicMenu.staff_detail, F.text.in_(all_button_texts('staff_cv_btn')))
async def send_staff_cv(message: Message, state: FSMContext) -> None:
    if not message.from_user:
        return
    lang = await get_user_language(message.from_user.id)
    staff_id = (await state.get_data()).get('current_staff_id')
    if not staff_id:
        return
    path, caption, filename = await get_staff_cv_file(staff_id)
    await send_pdf_document(message, path, caption, lang, filename=filename)


@router.message(AcademicMenu.staff_detail, F.text.in_(all_button_texts('back_btn')))
async def back_from_staff_detail(message: Message, state: FSMContext) -> None:
    if not message.from_user:
        return
    lang = await get_user_language(message.from_user.id)
    page = (await state.get_data()).get('staff_page', 0)
    await _show_staff_page(message, state, lang, page)


# --- Ta'lim yo'nalishlari ---

async def _show_program_levels(message: Message, state: FSMContext, lang: str) -> None:
    await state.set_state(AcademicMenu.prog_levels)
    await message.answer(t(lang, 'choose_degree'), reply_markup=program_levels_keyboard(lang))


async def _show_programs_list(message: Message, state: FSMContext, lang: str, level: str) -> None:
    progs = await get_programs_by_level(level, lang)
    if not progs:
        await message.answer(t(lang, 'no_data'))
        return
    prog_map = build_unique_label_map(
        [{'label': f"{p['code']} — {p['name']}", 'id': p['id']} for p in progs],
        'label',
    )
    await state.set_state(AcademicMenu.prog_list)
    await state.update_data(prog_level=level, prog_map=prog_map)
    await message.answer(
        t(lang, 'choose_program'),
        reply_markup=items_reply_keyboard(list(prog_map.keys()), lang),
    )


@router.message(AcademicMenu.root, F.text.in_(all_button_texts('sub_programs')))
async def menu_program_levels(message: Message, state: FSMContext) -> None:
    if not message.from_user:
        return
    lang = await get_user_language(message.from_user.id)
    await _show_program_levels(message, state, lang)


@router.message(AcademicMenu.prog_levels, F.text.in_(all_button_texts('back_btn')))
async def back_from_prog_levels(message: Message, state: FSMContext) -> None:
    if not message.from_user:
        return
    lang = await get_user_language(message.from_user.id)
    await _show_academic_root(message, state, lang)


@router.message(AcademicMenu.prog_levels, F.text)
async def select_program_level(message: Message, state: FSMContext) -> None:
    if not message.from_user or not message.text:
        return
    lang = await get_user_language(message.from_user.id)
    level = _match_key(message.text, DEGREE_KEYS)
    if not level:
        await message.answer(t(lang, 'invalid_choice'))
        return
    await _show_programs_list(message, state, lang, level)


@router.message(AcademicMenu.prog_list, F.text.in_(all_button_texts('back_btn')))
async def back_from_prog_list(message: Message, state: FSMContext) -> None:
    if not message.from_user:
        return
    lang = await get_user_language(message.from_user.id)
    await _show_program_levels(message, state, lang)


@router.message(AcademicMenu.prog_list, F.text)
async def show_program_detail(message: Message, state: FSMContext) -> None:
    if not message.from_user or not message.text:
        return
    lang = await get_user_language(message.from_user.id)
    prog_id = (await state.get_data()).get('prog_map', {}).get(message.text)
    if not prog_id:
        await message.answer(t(lang, 'invalid_choice'))
        return
    prog = await get_program_detail(prog_id, lang)
    if not prog:
        await message.answer(t(lang, 'no_data'))
        return

    lines = [
        f"📚 <b>{escape(prog['code'])} — {escape(prog['name'])}</b>",
        f"🎓 {escape(prog['level_display'])} · {escape(prog['mode_display'])}",
        f"⏱ <b>{t(lang, 'prog_duration')}:</b> {prog['duration']} {t(lang, 'prog_years')}",
        f"🗣 <b>{t(lang, 'prog_lang')}:</b> {escape(prog['language'])}",
        f"🎯 <b>{t(lang, 'prog_quota')}:</b> {prog['quota_grant']} / {prog['quota_contract']}",
    ]
    if prog['department']:
        lines.append(f"🏫 {escape(prog['department'])}")
    if prog['description']:
        desc = prog['description'][:600] + ('...' if len(prog['description']) > 600 else '')
        lines.extend(['', escape(desc)])

    await state.set_state(AcademicMenu.prog_detail)
    await state.update_data(current_prog_id=prog_id)
    await message.answer('\n'.join(lines), reply_markup=program_detail_keyboard(prog['has_pdf'], lang))


@router.message(AcademicMenu.prog_detail, F.text.in_(all_button_texts('prog_curriculum_btn')))
async def send_program_pdf(message: Message, state: FSMContext) -> None:
    if not message.from_user:
        return
    lang = await get_user_language(message.from_user.id)
    prog_id = (await state.get_data()).get('current_prog_id')
    if not prog_id:
        return
    path, caption, filename = await get_program_pdf_file(prog_id, lang)
    await send_pdf_document(message, path, caption, lang, filename=filename)


@router.message(AcademicMenu.prog_detail, F.text.in_(all_button_texts('back_btn')))
async def back_from_prog_detail(message: Message, state: FSMContext) -> None:
    if not message.from_user:
        return
    lang = await get_user_language(message.from_user.id)
    level = (await state.get_data()).get('prog_level', 'bachelor')
    await _show_programs_list(message, state, lang, level)


# --- O'quv hujjatlari (PDF) ---

async def _show_doc_types(message: Message, state: FSMContext, lang: str) -> None:
    await state.set_state(AcademicMenu.doc_types)
    await message.answer(t(lang, 'choose_doc_type'), reply_markup=doc_types_keyboard(lang))


async def _show_doc_page(
    message: Message,
    state: FSMContext,
    lang: str,
    doc_type: str,
    page: int,
) -> None:
    items, has_prev, has_next = await get_documents_page(doc_type=doc_type, page=page, lang=lang)
    if not items:
        await message.answer(t(lang, 'no_data'))
        return
    doc_map = build_unique_label_map(items, 'label')
    await state.set_state(AcademicMenu.doc_list)
    await state.update_data(doc_type=doc_type, doc_page=page, doc_map=doc_map)
    await message.answer(
        t(lang, 'choose_doc'),
        reply_markup=items_reply_keyboard(list(doc_map.keys()), lang, has_prev, has_next),
    )


@router.message(AcademicMenu.root, F.text.in_(all_button_texts('sub_documents')))
async def menu_doc_types(message: Message, state: FSMContext) -> None:
    if not message.from_user:
        return
    lang = await get_user_language(message.from_user.id)
    await _show_doc_types(message, state, lang)


@router.message(AcademicMenu.doc_types, F.text.in_(all_button_texts('back_btn')))
async def back_from_doc_types(message: Message, state: FSMContext) -> None:
    if not message.from_user:
        return
    lang = await get_user_language(message.from_user.id)
    await _show_academic_root(message, state, lang)


@router.message(AcademicMenu.doc_types, F.text)
async def select_doc_type(message: Message, state: FSMContext) -> None:
    if not message.from_user or not message.text:
        return
    lang = await get_user_language(message.from_user.id)
    doc_type = _match_key(message.text, DOC_TYPE_KEYS)
    if not doc_type:
        await message.answer(t(lang, 'invalid_choice'))
        return
    await _show_doc_page(message, state, lang, doc_type, 0)


@router.message(AcademicMenu.doc_list, F.text.in_(all_button_texts('prev_btn')))
async def doc_prev_page(message: Message, state: FSMContext) -> None:
    if not message.from_user:
        return
    lang = await get_user_language(message.from_user.id)
    data = await state.get_data()
    page = max(data.get('doc_page', 0) - 1, 0)
    await _show_doc_page(message, state, lang, data.get('doc_type', 'schedule'), page)


@router.message(AcademicMenu.doc_list, F.text.in_(all_button_texts('next_btn')))
async def doc_next_page(message: Message, state: FSMContext) -> None:
    if not message.from_user:
        return
    lang = await get_user_language(message.from_user.id)
    data = await state.get_data()
    page = data.get('doc_page', 0) + 1
    await _show_doc_page(message, state, lang, data.get('doc_type', 'schedule'), page)


@router.message(AcademicMenu.doc_list, F.text.in_(all_button_texts('back_btn')))
async def back_from_doc_list(message: Message, state: FSMContext) -> None:
    if not message.from_user:
        return
    lang = await get_user_language(message.from_user.id)
    await _show_doc_types(message, state, lang)


@router.message(AcademicMenu.doc_list, F.text)
async def send_doc_file(message: Message, state: FSMContext) -> None:
    if not message.from_user or not message.text:
        return
    lang = await get_user_language(message.from_user.id)
    doc_id = (await state.get_data()).get('doc_map', {}).get(message.text)
    if not doc_id:
        await message.answer(t(lang, 'invalid_choice'))
        return
    path, caption, filename = await get_document_file(doc_id, lang)
    await send_pdf_document(message, path, caption, lang, filename=filename, raw_html=True)


@router.message(
    StateFilter(
        AcademicMenu.root,
        AcademicMenu.dept_detail,
        AcademicMenu.staff_detail,
        AcademicMenu.prog_detail,
    ),
    F.text,
)
async def academic_invalid_choice(message: Message) -> None:
    if not message.from_user:
        return
    lang = await get_user_language(message.from_user.id)
    await message.answer(t(lang, 'invalid_choice'))
