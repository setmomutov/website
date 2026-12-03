"""Kafedralar, professor-o'qituvchilar, ta'lim yo'nalishlari va o'quv hujjatlari (PDF) handlerlari."""

from aiogram import F, Router
from aiogram.types import CallbackQuery, Message
from django.utils.html import escape

from ..keyboards import (
    department_detail_keyboard,
    departments_list_keyboard,
    departments_root_keyboard,
    doc_types_keyboard,
    paginated_list_keyboard,
    program_detail_keyboard,
    program_levels_keyboard,
    programs_list_keyboard,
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
from ..utils import send_pdf_document

router = Router(name='academic')


@router.message(F.text.in_(all_button_texts('btn_departments')))
async def show_academic_menu(message: Message) -> None:
    if not message.from_user:
        return
    lang = await get_user_language(message.from_user.id)
    await message.answer(
        t(lang, 'dept_menu_title'),
        reply_markup=departments_root_keyboard(lang),
    )


@router.callback_query(F.data == 'dept:menu')
async def cb_academic_menu(callback: CallbackQuery) -> None:
    if not callback.from_user or not callback.message:
        return
    lang = await get_user_language(callback.from_user.id)
    await callback.message.edit_text(
        t(lang, 'dept_menu_title'),
        reply_markup=departments_root_keyboard(lang),
    )
    await callback.answer()


# --- Kafedralar ---

@router.callback_query(F.data == 'dept:list')
async def cb_departments_list(callback: CallbackQuery) -> None:
    if not callback.from_user or not callback.message:
        return
    lang = await get_user_language(callback.from_user.id)
    depts = await get_departments(lang)
    if not depts:
        await callback.answer(t(lang, 'no_data'), show_alert=True)
        return
    await callback.message.edit_text(
        t(lang, 'choose_department'),
        reply_markup=departments_list_keyboard(depts, lang),
    )
    await callback.answer()


@router.callback_query(F.data.startswith('dept:detail:'))
async def cb_department_detail(callback: CallbackQuery) -> None:
    if not callback.from_user or not callback.data or not callback.message:
        return
    lang = await get_user_language(callback.from_user.id)
    dept_id = int(callback.data.split(':')[2])
    dept = await get_department_detail(dept_id, lang)
    if not dept:
        await callback.answer(t(lang, 'no_data'), show_alert=True)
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

    await callback.message.edit_text(
        '\n'.join(lines),
        reply_markup=department_detail_keyboard(dept_id, lang),
    )
    await callback.answer()


@router.callback_query(F.data.startswith('dept:teachers:'))
async def cb_department_teachers(callback: CallbackQuery) -> None:
    if not callback.from_user or not callback.data or not callback.message:
        return
    lang = await get_user_language(callback.from_user.id)
    dept_id = int(callback.data.split(':')[2])
    teachers = await get_department_teachers(dept_id, lang)
    if not teachers:
        await callback.answer(t(lang, 'no_data'), show_alert=True)
        return

    lines = [f"👨‍🏫 <b>{t(lang, 'dept_teachers_btn')}</b>\n"]
    for idx, item in enumerate(teachers, start=1):
        lines.append(
            f"{idx}. <b>{escape(item['full_name'])}</b>\n"
            f"   {escape(item['position'])} — {escape(item['degree'])}"
        )
    await callback.message.answer('\n'.join(lines))
    await callback.answer()


# --- Professor-o'qituvchilar ---

@router.callback_query(F.data.startswith('staff:list:'))
async def cb_staff_list(callback: CallbackQuery) -> None:
    if not callback.from_user or not callback.data or not callback.message:
        return
    lang = await get_user_language(callback.from_user.id)
    page = int(callback.data.split(':')[2])
    items, has_prev, has_next = await get_staff_page(page=page, lang=lang)
    if not items:
        await callback.answer(t(lang, 'no_data'), show_alert=True)
        return

    kb = paginated_list_keyboard(
        items=[(item['label'], f"staff:detail:{item['id']}") for item in items],
        page=page,
        has_prev=has_prev,
        has_next=has_next,
        page_prefix='staff:list',
        back_cb='dept:menu',
        lang=lang,
    )
    await callback.message.edit_text(t(lang, 'choose_staff'), reply_markup=kb)
    await callback.answer()


@router.callback_query(F.data.startswith('staff:detail:'))
async def cb_staff_detail(callback: CallbackQuery) -> None:
    if not callback.from_user or not callback.data or not callback.message:
        return
    lang = await get_user_language(callback.from_user.id)
    staff_id = int(callback.data.split(':')[2])
    member = await get_staff_detail(staff_id, lang)
    if not member:
        await callback.answer(t(lang, 'no_data'), show_alert=True)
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

    await callback.message.edit_text(
        '\n'.join(lines),
        reply_markup=staff_detail_keyboard(staff_id, member['has_cv'], lang),
    )
    await callback.answer()


@router.callback_query(F.data.startswith('staff:cv:'))
async def cb_staff_cv(callback: CallbackQuery) -> None:
    if not callback.from_user or not callback.data:
        return
    lang = await get_user_language(callback.from_user.id)
    staff_id = int(callback.data.split(':')[2])
    path, caption, filename = await get_staff_cv_file(staff_id)
    await send_pdf_document(callback, path, escape(caption), lang, filename=filename)


# --- Ta'lim yo'nalishlari ---

@router.callback_query(F.data == 'prog:levels')
async def cb_program_levels(callback: CallbackQuery) -> None:
    if not callback.from_user or not callback.message:
        return
    lang = await get_user_language(callback.from_user.id)
    await callback.message.edit_text(
        t(lang, 'choose_degree'),
        reply_markup=program_levels_keyboard(lang),
    )
    await callback.answer()


@router.callback_query(F.data.startswith('prog:level:'))
async def cb_programs_by_level(callback: CallbackQuery) -> None:
    if not callback.from_user or not callback.data or not callback.message:
        return
    lang = await get_user_language(callback.from_user.id)
    level = callback.data.split(':')[2]
    progs = await get_programs_by_level(level, lang)
    if not progs:
        await callback.answer(t(lang, 'no_data'), show_alert=True)
        return
    await callback.message.edit_text(
        t(lang, 'choose_program'),
        reply_markup=programs_list_keyboard(progs, lang),
    )
    await callback.answer()


@router.callback_query(F.data.startswith('prog:detail:'))
async def cb_program_detail(callback: CallbackQuery) -> None:
    if not callback.from_user or not callback.data or not callback.message:
        return
    lang = await get_user_language(callback.from_user.id)
    prog_id = int(callback.data.split(':')[2])
    prog = await get_program_detail(prog_id, lang)
    if not prog:
        await callback.answer(t(lang, 'no_data'), show_alert=True)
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

    await callback.message.edit_text(
        '\n'.join(lines),
        reply_markup=program_detail_keyboard(prog_id, prog['level'], prog['has_pdf'], lang),
    )
    await callback.answer()


@router.callback_query(F.data.startswith('prog:pdf:'))
async def cb_program_pdf(callback: CallbackQuery) -> None:
    if not callback.from_user or not callback.data:
        return
    lang = await get_user_language(callback.from_user.id)
    prog_id = int(callback.data.split(':')[2])
    path, caption, filename = await get_program_pdf_file(prog_id, lang)
    await send_pdf_document(callback, path, escape(caption), lang, filename=filename)


# --- O'quv hujjatlari (PDF) ---

@router.callback_query(F.data == 'doc:types')
async def cb_doc_types(callback: CallbackQuery) -> None:
    if not callback.from_user or not callback.message:
        return
    lang = await get_user_language(callback.from_user.id)
    await callback.message.edit_text(
        t(lang, 'choose_doc_type'),
        reply_markup=doc_types_keyboard(lang),
    )
    await callback.answer()


@router.callback_query(F.data.startswith('doc:type:'))
async def cb_doc_list(callback: CallbackQuery) -> None:
    if not callback.from_user or not callback.data or not callback.message:
        return
    lang = await get_user_language(callback.from_user.id)
    _, _, doc_type, page_str = callback.data.split(':')
    page = int(page_str)
    items, has_prev, has_next = await get_documents_page(doc_type=doc_type, page=page, lang=lang)
    if not items:
        await callback.answer(t(lang, 'no_data'), show_alert=True)
        return

    kb = paginated_list_keyboard(
        items=[(item['label'], f"doc:send:{item['id']}") for item in items],
        page=page,
        has_prev=has_prev,
        has_next=has_next,
        page_prefix=f'doc:type:{doc_type}',
        back_cb='doc:types',
        lang=lang,
    )
    await callback.message.edit_text(t(lang, 'choose_doc'), reply_markup=kb)
    await callback.answer()


@router.callback_query(F.data.startswith('doc:send:'))
async def cb_doc_send(callback: CallbackQuery) -> None:
    if not callback.from_user or not callback.data:
        return
    lang = await get_user_language(callback.from_user.id)
    doc_id = int(callback.data.split(':')[2])
    path, caption, filename = await get_document_file(doc_id, lang)
    await send_pdf_document(callback, path, caption, lang, filename=filename)
