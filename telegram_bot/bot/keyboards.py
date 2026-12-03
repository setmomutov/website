"""Bot klaviaturalari (barchasi ReplyKeyboardMarkup — pastki menyu orqali boshqariladi)."""

from aiogram.types import KeyboardButton, ReplyKeyboardMarkup

from .texts import t

LANG_BUTTONS = {
    "🇺🇿 O'zbekcha": 'uz',
    '🇷🇺 Русский': 'ru',
    '🇬🇧 English': 'en',
}


def _reply_kb(rows: list[list[str]]) -> ReplyKeyboardMarkup:
    return ReplyKeyboardMarkup(
        keyboard=[[KeyboardButton(text=label) for label in row] for row in rows],
        resize_keyboard=True,
    )


def language_keyboard() -> ReplyKeyboardMarkup:
    return _reply_kb([list(LANG_BUTTONS.keys())])


def main_menu_keyboard(lang: str = 'uz') -> ReplyKeyboardMarkup:
    return _reply_kb([
        [t(lang, 'btn_faculty'), t(lang, 'btn_departments')],
        [t(lang, 'btn_students'), t(lang, 'btn_appeal')],
        [t(lang, 'btn_contact'), t(lang, 'btn_language')],
    ])


def faculty_menu_keyboard(lang: str = 'uz', has_website: bool = False) -> ReplyKeyboardMarkup:
    rows = [[t(lang, 'faculty_stats_btn'), t(lang, 'faculty_dean_btn')]]
    if has_website:
        rows.append([t(lang, 'faculty_website_btn')])
    rows.append([t(lang, 'back_btn')])
    return _reply_kb(rows)


def departments_root_keyboard(lang: str = 'uz') -> ReplyKeyboardMarkup:
    return _reply_kb([
        [t(lang, 'sub_departments'), t(lang, 'sub_staff')],
        [t(lang, 'sub_programs'), t(lang, 'sub_documents')],
        [t(lang, 'back_btn')],
    ])


def items_reply_keyboard(
    labels: list[str],
    lang: str = 'uz',
    has_prev: bool = False,
    has_next: bool = False,
) -> ReplyKeyboardMarkup:
    """Ro'yxat elementlari, sahifalash va orqaga tugmasidan iborat Reply klaviatura."""
    rows = [[label] for label in labels]
    nav_row = []
    if has_prev:
        nav_row.append(t(lang, 'prev_btn'))
    if has_next:
        nav_row.append(t(lang, 'next_btn'))
    if nav_row:
        rows.append(nav_row)
    rows.append([t(lang, 'back_btn')])
    return _reply_kb(rows)


def department_detail_keyboard(lang: str = 'uz') -> ReplyKeyboardMarkup:
    return _reply_kb([
        [t(lang, 'dept_teachers_btn')],
        [t(lang, 'back_btn')],
    ])


def staff_detail_keyboard(has_cv: bool, lang: str = 'uz') -> ReplyKeyboardMarkup:
    rows = []
    if has_cv:
        rows.append([t(lang, 'staff_cv_btn')])
    rows.append([t(lang, 'back_btn')])
    return _reply_kb(rows)


def program_levels_keyboard(lang: str = 'uz') -> ReplyKeyboardMarkup:
    return _reply_kb([
        [t(lang, 'deg_bachelor')],
        [t(lang, 'deg_master')],
        [t(lang, 'deg_phd')],
        [t(lang, 'back_btn')],
    ])


def program_detail_keyboard(has_pdf: bool, lang: str = 'uz') -> ReplyKeyboardMarkup:
    rows = []
    if has_pdf:
        rows.append([t(lang, 'prog_curriculum_btn')])
    rows.append([t(lang, 'back_btn')])
    return _reply_kb(rows)


def doc_types_keyboard(lang: str = 'uz') -> ReplyKeyboardMarkup:
    return _reply_kb([
        [t(lang, 'doc_schedule'), t(lang, 'doc_syllabus')],
        [t(lang, 'doc_regulation'), t(lang, 'doc_methodical')],
        [t(lang, 'back_btn')],
    ])


def students_root_keyboard(lang: str = 'uz', has_hemis: bool = False) -> ReplyKeyboardMarkup:
    rows = [
        [t(lang, 'stu_schedules'), t(lang, 'stu_exams')],
        [t(lang, 'stu_tutors'), t(lang, 'stu_life')],
    ]
    if has_hemis:
        rows.append([t(lang, 'stu_hemis')])
    rows.append([t(lang, 'back_btn')])
    return _reply_kb(rows)


def schedule_courses_keyboard(lang: str = 'uz') -> ReplyKeyboardMarkup:
    return _reply_kb([
        [t(lang, 'course_n', n=1), t(lang, 'course_n', n=2)],
        [t(lang, 'course_n', n=3), t(lang, 'course_n', n=4)],
        [t(lang, 'back_btn')],
    ])


def exams_nav_keyboard(has_prev: bool, has_next: bool, lang: str = 'uz') -> ReplyKeyboardMarkup:
    rows = []
    nav_row = []
    if has_prev:
        nav_row.append(t(lang, 'prev_btn'))
    if has_next:
        nav_row.append(t(lang, 'next_btn'))
    if nav_row:
        rows.append(nav_row)
    rows.append([t(lang, 'back_btn')])
    return _reply_kb(rows)


def life_detail_keyboard(has_pdf: bool, lang: str = 'uz') -> ReplyKeyboardMarkup:
    rows = []
    if has_pdf:
        rows.append([t(lang, 'stu_pdf_btn')])
    rows.append([t(lang, 'back_btn')])
    return _reply_kb(rows)


def cancel_keyboard(lang: str = 'uz') -> ReplyKeyboardMarkup:
    return _reply_kb([[t(lang, 'cancel_btn')]])


def appeal_topics_keyboard(lang: str = 'uz') -> ReplyKeyboardMarkup:
    topics = [
        'schedule',
        'scholarship_contract',
        'academic_reference',
        'dean_reception',
        'suggestion_complaint',
    ]
    rows = [[t(lang, f'topic_{key}')] for key in topics]
    rows.append([t(lang, 'cancel_btn')])
    return _reply_kb(rows)
