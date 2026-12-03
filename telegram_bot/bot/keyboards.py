"""Bot klaviaturalari (Reply va Inline)."""

from aiogram.types import (
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    KeyboardButton,
    ReplyKeyboardMarkup,
)

from .texts import t


def language_keyboard() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(text="🇺🇿 O'zbekcha", callback_data='lang:uz'),
                InlineKeyboardButton(text='🇷🇺 Русский', callback_data='lang:ru'),
                InlineKeyboardButton(text='🇬🇧 English', callback_data='lang:en'),
            ]
        ]
    )


def main_menu_keyboard(lang: str = 'uz') -> ReplyKeyboardMarkup:
    return ReplyKeyboardMarkup(
        keyboard=[
            [
                KeyboardButton(text=t(lang, 'btn_faculty')),
                KeyboardButton(text=t(lang, 'btn_departments')),
            ],
            [
                KeyboardButton(text=t(lang, 'btn_students')),
                KeyboardButton(text=t(lang, 'btn_science')),
            ],
            [
                KeyboardButton(text=t(lang, 'btn_news')),
                KeyboardButton(text=t(lang, 'btn_appeal')),
            ],
            [
                KeyboardButton(text=t(lang, 'btn_contact')),
                KeyboardButton(text=t(lang, 'btn_language')),
            ],
        ],
        resize_keyboard=True,
    )


def faculty_inline_keyboard(lang: str = 'uz', website_url: str | None = None) -> InlineKeyboardMarkup:
    rows = [
        [
            InlineKeyboardButton(
                text=t(lang, 'faculty_stats_btn'),
                callback_data='faculty:stats',
            ),
            InlineKeyboardButton(
                text=t(lang, 'faculty_dean_btn'),
                callback_data='faculty:dean',
            ),
        ]
    ]
    if website_url:
        rows.append([
            InlineKeyboardButton(text=t(lang, 'faculty_website_btn'), url=website_url)
        ])
    return InlineKeyboardMarkup(inline_keyboard=rows)


def departments_root_keyboard(lang: str = 'uz') -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text=t(lang, 'sub_departments'), callback_data='dept:list')],
            [InlineKeyboardButton(text=t(lang, 'sub_staff'), callback_data='staff:list:0')],
            [InlineKeyboardButton(text=t(lang, 'sub_programs'), callback_data='prog:levels')],
            [InlineKeyboardButton(text=t(lang, 'sub_documents'), callback_data='doc:types')],
        ]
    )


def departments_list_keyboard(departments: list[dict], lang: str = 'uz') -> InlineKeyboardMarkup:
    rows = [
        [InlineKeyboardButton(text=d['name'], callback_data=f"dept:detail:{d['id']}")]
        for d in departments
    ]
    rows.append([InlineKeyboardButton(text=t(lang, 'back_btn'), callback_data='dept:menu')])
    return InlineKeyboardMarkup(inline_keyboard=rows)


def department_detail_keyboard(dept_id: int, lang: str = 'uz') -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(
                    text=t(lang, 'dept_teachers_btn'),
                    callback_data=f'dept:teachers:{dept_id}',
                )
            ],
            [InlineKeyboardButton(text=t(lang, 'back_btn'), callback_data='dept:list')],
        ]
    )


def paginated_list_keyboard(
    items: list[tuple[str, str]],
    page: int,
    has_prev: bool,
    has_next: bool,
    page_prefix: str,
    back_cb: str,
    lang: str = 'uz',
) -> InlineKeyboardMarkup:
    """Qayta ishlatiladigan sahifalangan inline ro'yxat klaviaturasi."""
    rows = [[InlineKeyboardButton(text=label, callback_data=cb)] for label, cb in items]
    nav_row = []
    if has_prev:
        nav_row.append(
            InlineKeyboardButton(text=t(lang, 'prev_btn'), callback_data=f'{page_prefix}:{page - 1}')
        )
    if has_next:
        nav_row.append(
            InlineKeyboardButton(text=t(lang, 'next_btn'), callback_data=f'{page_prefix}:{page + 1}')
        )
    if nav_row:
        rows.append(nav_row)
    rows.append([InlineKeyboardButton(text=t(lang, 'back_btn'), callback_data=back_cb)])
    return InlineKeyboardMarkup(inline_keyboard=rows)


def staff_detail_keyboard(staff_id: int, has_cv: bool, lang: str = 'uz') -> InlineKeyboardMarkup:
    rows = []
    if has_cv:
        rows.append([
            InlineKeyboardButton(text=t(lang, 'staff_cv_btn'), callback_data=f'staff:cv:{staff_id}')
        ])
    rows.append([InlineKeyboardButton(text=t(lang, 'back_btn'), callback_data='staff:list:0')])
    return InlineKeyboardMarkup(inline_keyboard=rows)


def program_levels_keyboard(lang: str = 'uz') -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text=t(lang, 'deg_bachelor'), callback_data='prog:level:bachelor')],
            [InlineKeyboardButton(text=t(lang, 'deg_master'), callback_data='prog:level:master')],
            [InlineKeyboardButton(text=t(lang, 'deg_phd'), callback_data='prog:level:phd')],
            [InlineKeyboardButton(text=t(lang, 'back_btn'), callback_data='dept:menu')],
        ]
    )


def programs_list_keyboard(programs: list[dict], lang: str = 'uz') -> InlineKeyboardMarkup:
    rows = [
        [InlineKeyboardButton(text=f"{p['code']} — {p['name']}", callback_data=f"prog:detail:{p['id']}")]
        for p in programs
    ]
    rows.append([InlineKeyboardButton(text=t(lang, 'back_btn'), callback_data='prog:levels')])
    return InlineKeyboardMarkup(inline_keyboard=rows)


def program_detail_keyboard(
    prog_id: int,
    level: str,
    has_pdf: bool,
    lang: str = 'uz',
) -> InlineKeyboardMarkup:
    rows = []
    if has_pdf:
        rows.append([
            InlineKeyboardButton(
                text=t(lang, 'prog_curriculum_btn'),
                callback_data=f'prog:pdf:{prog_id}',
            )
        ])
    rows.append([InlineKeyboardButton(text=t(lang, 'back_btn'), callback_data=f'prog:level:{level}')])
    return InlineKeyboardMarkup(inline_keyboard=rows)


def doc_types_keyboard(lang: str = 'uz') -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text=t(lang, 'doc_schedule'), callback_data='doc:type:schedule:0')],
            [InlineKeyboardButton(text=t(lang, 'doc_syllabus'), callback_data='doc:type:syllabus:0')],
            [InlineKeyboardButton(text=t(lang, 'doc_regulation'), callback_data='doc:type:regulation:0')],
            [InlineKeyboardButton(text=t(lang, 'doc_methodical'), callback_data='doc:type:methodical:0')],
            [InlineKeyboardButton(text=t(lang, 'back_btn'), callback_data='dept:menu')],
        ]
    )


def students_root_keyboard(lang: str = 'uz', hemis_url: str | None = None) -> InlineKeyboardMarkup:
    rows = [
        [InlineKeyboardButton(text=t(lang, 'stu_schedules'), callback_data='stu:sched_courses')],
        [InlineKeyboardButton(text=t(lang, 'stu_exams'), callback_data='stu:exams:0')],
        [InlineKeyboardButton(text=t(lang, 'stu_tutors'), callback_data='stu:tutors')],
        [InlineKeyboardButton(text=t(lang, 'stu_life'), callback_data='stu:life:0')],
    ]
    if hemis_url:
        rows.append([InlineKeyboardButton(text=t(lang, 'stu_hemis'), url=hemis_url)])
    return InlineKeyboardMarkup(inline_keyboard=rows)


def schedule_courses_keyboard(lang: str = 'uz') -> InlineKeyboardMarkup:
    rows = [
        [
            InlineKeyboardButton(text=t(lang, 'course_n', n=1), callback_data='stu:sched_course:1:0'),
            InlineKeyboardButton(text=t(lang, 'course_n', n=2), callback_data='stu:sched_course:2:0'),
        ],
        [
            InlineKeyboardButton(text=t(lang, 'course_n', n=3), callback_data='stu:sched_course:3:0'),
            InlineKeyboardButton(text=t(lang, 'course_n', n=4), callback_data='stu:sched_course:4:0'),
        ],
        [InlineKeyboardButton(text=t(lang, 'back_btn'), callback_data='stu:menu')],
    ]
    return InlineKeyboardMarkup(inline_keyboard=rows)


def life_detail_keyboard(item_id: int, has_pdf: bool, lang: str = 'uz') -> InlineKeyboardMarkup:
    rows = []
    if has_pdf:
        rows.append([
            InlineKeyboardButton(text=t(lang, 'stu_pdf_btn'), callback_data=f'stu:life_pdf:{item_id}')
        ])
    rows.append([InlineKeyboardButton(text=t(lang, 'back_btn'), callback_data='stu:life:0')])
    return InlineKeyboardMarkup(inline_keyboard=rows)


def news_list_keyboard(
    items: list[dict],
    mode: str,
    page: int,
    has_prev: bool,
    has_next: bool,
    lang: str = 'uz',
) -> InlineKeyboardMarkup:
    rows = [
        [
            InlineKeyboardButton(text=t(lang, 'news_all_btn'), callback_data='news:list:all:0'),
            InlineKeyboardButton(text=t(lang, 'news_ann_btn'), callback_data='news:list:ann:0'),
        ]
    ]
    for item in items:
        rows.append([
            InlineKeyboardButton(text=item['label'], callback_data=f"news:detail:{item['id']}:{mode}")
        ])
    nav_row = []
    if has_prev:
        nav_row.append(
            InlineKeyboardButton(text=t(lang, 'prev_btn'), callback_data=f'news:list:{mode}:{page - 1}')
        )
    if has_next:
        nav_row.append(
            InlineKeyboardButton(text=t(lang, 'next_btn'), callback_data=f'news:list:{mode}:{page + 1}')
        )
    if nav_row:
        rows.append(nav_row)
    return InlineKeyboardMarkup(inline_keyboard=rows)


def science_root_keyboard(lang: str = 'uz') -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text=t(lang, 'sci_confs'), callback_data='sci:conf:0')],
            [InlineKeyboardButton(text=t(lang, 'sci_projects'), callback_data='sci:proj:0')],
            [InlineKeyboardButton(text=t(lang, 'sci_pubs'), callback_data='sci:pub:0')],
            [InlineKeyboardButton(text=t(lang, 'sci_clubs'), callback_data='sci:clubs')],
        ]
    )


def detail_with_pdf_keyboard(
    pdf_cb: str | None,
    pdf_label_key: str,
    back_cb: str,
    lang: str = 'uz',
) -> InlineKeyboardMarkup:
    rows = []
    if pdf_cb:
        rows.append([InlineKeyboardButton(text=t(lang, pdf_label_key), callback_data=pdf_cb)])
    rows.append([InlineKeyboardButton(text=t(lang, 'back_btn'), callback_data=back_cb)])
    return InlineKeyboardMarkup(inline_keyboard=rows)


def cancel_keyboard(lang: str = 'uz') -> ReplyKeyboardMarkup:
    return ReplyKeyboardMarkup(
        keyboard=[[KeyboardButton(text=t(lang, 'cancel_btn'))]],
        resize_keyboard=True,
    )


def appeal_topics_keyboard(lang: str = 'uz') -> InlineKeyboardMarkup:
    topics = [
        'schedule',
        'scholarship_contract',
        'academic_reference',
        'dean_reception',
        'suggestion_complaint',
    ]
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text=t(lang, f'topic_{key}'), callback_data=f'appeal:topic:{key}')]
            for key in topics
        ]
    )


def contact_keyboard(channel_url: str | None, lang: str = 'uz') -> InlineKeyboardMarkup | None:
    if not channel_url:
        return None
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text=t(lang, 'contact_channel_btn'), url=channel_url)]
        ]
    )
