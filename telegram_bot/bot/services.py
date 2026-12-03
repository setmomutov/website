"""Django ORM bilan ishlovchi asinxron yordamchi xizmatlar."""

import os

from asgiref.sync import sync_to_async
from django.core.cache import cache
from django.utils.html import escape

from portal.models import (
    AcademicDocument,
    AcademicProgram,
    ClassSchedule,
    Conference,
    ContactInfo,
    DeanOfficeMember,
    Department,
    ExamSchedule,
    FacultyMember,
    FacultySettings,
    FacultyStat,
    NewsArticle,
    Publication,
    ResearchProject,
    ScientificClub,
    StudentAppeal,
    StudentLifeItem,
    Teacher,
    Tutor,
)
from portal.notifications import send_appeal_to_telegram
from telegram_bot.models import TelegramUser


@sync_to_async
def get_or_create_user(telegram_id: int, username: str | None, full_name: str) -> TelegramUser:
    user, created = TelegramUser.objects.get_or_create(
        telegram_id=telegram_id,
        defaults={
            'username': username or '',
            'full_name': full_name or '',
        },
    )
    if not created:
        changed = False
        if username is not None and user.username != (username or ''):
            user.username = username or ''
            changed = True
        if full_name and user.full_name != full_name:
            user.full_name = full_name
            changed = True
        if changed:
            user.save(update_fields=['username', 'full_name', 'updated_at'])
    cache.set(f'tg_lang:{telegram_id}', user.language, timeout=3600)
    return user


@sync_to_async
def set_user_language(telegram_id: int, lang: str) -> str:
    if lang not in ('uz', 'ru', 'en'):
        lang = 'uz'
    TelegramUser.objects.filter(telegram_id=telegram_id).update(language=lang)
    cache.set(f'tg_lang:{telegram_id}', lang, timeout=3600)
    return lang


@sync_to_async
def get_user_language(telegram_id: int) -> str:
    cache_key = f'tg_lang:{telegram_id}'
    cached = cache.get(cache_key)
    if cached:
        return cached
    user = TelegramUser.objects.filter(telegram_id=telegram_id).only('language').first()
    lang = user.language if user else 'uz'
    cache.set(cache_key, lang, timeout=3600)
    return lang


@sync_to_async
def get_faculty_overview(lang: str) -> tuple[str, str | None]:
    cache_key = f'tg_faculty_overview:{lang}'
    cached = cache.get(cache_key)
    if cached is not None:
        return cached

    settings_obj = FacultySettings.objects.first()
    if not settings_obj:
        return '', None

    faculty_name = escape(settings_obj.get_localized('faculty_name', lang))
    university_name = escape(settings_obj.get_localized('university_name', lang))
    motto = escape(settings_obj.get_localized('motto', lang))
    hero_subtitle = escape(settings_obj.get_localized('hero_subtitle', lang))
    dean_name = escape(settings_obj.dean_name)
    dean_pos = escape(settings_obj.get_localized('dean_position', lang))

    lines = [
        f"🏛 <b>{faculty_name}</b>",
        f"🏫 <i>{university_name}</i>",
        "",
        f"💡 {motto}",
    ]
    if hero_subtitle:
        lines.extend(["", hero_subtitle])
    if dean_name:
        lines.extend(["", f"👤 <b>{dean_name}</b> — {dean_pos}"])

    result = ("\n".join(lines), settings_obj.university_url or None)
    cache.set(cache_key, result, timeout=300)
    return result


@sync_to_async
def get_faculty_stats_data(lang: str) -> list[dict[str, str]]:
    stats = FacultyStat.objects.all()
    if stats.exists():
        return [
            {
                'label': s.get_localized('label', lang),
                'value': f'{s.value}{s.suffix}',
            }
            for s in stats
        ]

    settings_obj = FacultySettings.objects.first()
    if not settings_obj:
        return []
    return [
        {'label': 'Talabalar' if lang == 'uz' else ('Студенты' if lang == 'ru' else 'Students'), 'value': str(settings_obj.students_count)},
        {'label': 'Kafedralar' if lang == 'uz' else ('Кафедры' if lang == 'ru' else 'Departments'), 'value': str(settings_obj.departments_count)},
        {'label': "Professor-o'qituvchilar" if lang == 'uz' else ('Преподаватели' if lang == 'ru' else 'Faculty'), 'value': str(settings_obj.teachers_count)},
        {'label': 'Ilmiy salohiyat' if lang == 'uz' else ('Научный потенциал' if lang == 'ru' else 'Scientific potential'), 'value': f'{settings_obj.scientific_potential_percent}%'},
    ]


@sync_to_async
def get_dean_office_members(lang: str) -> list[dict[str, str]]:
    members = DeanOfficeMember.objects.all()
    return [
        {
            'full_name': m.full_name,
            'position': m.get_localized('position', lang),
            'degree': m.get_localized('academic_degree', lang),
            'reception': m.get_localized('reception_hours', lang),
            'room': m.room_number,
            'phone': m.phone,
        }
        for m in members
    ]


def _safe_file_path(file_field) -> str | None:
    if not file_field:
        return None
    try:
        path = file_field.path
        if path:
            return path
    except (ValueError, NotImplementedError):
        pass
    try:
        url = file_field.url
        if url and url.startswith(('http://', 'https://')):
            return url
    except (ValueError, NotImplementedError):
        pass
    return None


def _safe_file_name(file_field) -> str | None:
    if not file_field:
        return None
    name = os.path.basename(getattr(file_field, 'name', '') or '')
    return name or None


@sync_to_async
def get_departments(lang: str) -> list[dict]:
    depts = Department.objects.filter(is_active=True)
    return [{'id': d.id, 'name': d.get_localized('name', lang)} for d in depts]


@sync_to_async
def get_department_detail(dept_id: int, lang: str) -> dict | None:
    dept = Department.objects.filter(id=dept_id, is_active=True).first()
    if not dept:
        return None
    return {
        'id': dept.id,
        'name': dept.get_localized('name', lang),
        'code': dept.code,
        'short_description': dept.get_localized('short_description', lang),
        'head_name': dept.head_name,
        'head_degree': dept.get_localized('head_degree', lang),
        'head_reception': dept.get_localized('head_reception_hours', lang),
        'phone': dept.phone,
        'email': dept.email,
        'room': dept.room_number,
        'research': dept.get_research_list(lang),
    }


@sync_to_async
def get_department_teachers(dept_id: int, lang: str) -> list[dict]:
    teachers = Teacher.objects.filter(department_id=dept_id, is_active=True)
    if teachers.exists():
        return [
            {
                'full_name': item.full_name,
                'position': item.get_position_display(),
                'degree': item.get_localized('academic_degree', lang),
            }
            for item in teachers
        ]
    members = FacultyMember.objects.filter(department_id=dept_id, is_active=True)
    return [
        {
            'full_name': m.full_name,
            'position': m.get_localized('position', lang),
            'degree': m.get_localized('academic_degree', lang),
        }
        for m in members
    ]


@sync_to_async
def get_staff_page(page: int = 0, per_page: int = 6, lang: str = 'uz') -> tuple[list[dict], bool, bool]:
    qs = FacultyMember.objects.filter(is_active=True)
    total = qs.count()
    offset = max(page, 0) * per_page
    items = list(qs[offset:offset + per_page])
    result = [
        {
            'id': m.id,
            'label': f"{m.full_name} ({m.get_localized('position', lang)})",
        }
        for m in items
    ]
    return result, page > 0, (offset + per_page) < total


@sync_to_async
def get_staff_detail(staff_id: int, lang: str) -> dict | None:
    m = FacultyMember.objects.select_related('department').filter(id=staff_id, is_active=True).first()
    if not m:
        return None
    return {
        'id': m.id,
        'full_name': m.full_name,
        'position': m.get_localized('position', lang),
        'degree': m.get_localized('academic_degree', lang),
        'department': m.department.get_localized('name', lang) if m.department else '',
        'research': m.get_localized('research_interests', lang),
        'reception': m.get_localized('reception_hours', lang),
        'phone': m.phone,
        'email': m.email,
        'has_cv': bool(_safe_file_path(m.syllabus_or_cv)),
    }


@sync_to_async
def get_staff_cv_file(staff_id: int) -> tuple[str | None, str, str | None]:
    m = FacultyMember.objects.filter(id=staff_id, is_active=True).first()
    if not m:
        return None, '', None
    return _safe_file_path(m.syllabus_or_cv), f'{m.full_name} — CV', _safe_file_name(m.syllabus_or_cv)


@sync_to_async
def get_programs_by_level(level: str, lang: str) -> list[dict]:
    progs = AcademicProgram.objects.filter(degree_level=level, is_active=True)
    return [
        {'id': p.id, 'code': p.code, 'name': p.get_localized('name', lang)}
        for p in progs
    ]


@sync_to_async
def get_program_detail(prog_id: int, lang: str) -> dict | None:
    p = AcademicProgram.objects.select_related('department').filter(id=prog_id, is_active=True).first()
    if not p:
        return None
    return {
        'id': p.id,
        'code': p.code,
        'name': p.get_localized('name', lang),
        'level': p.degree_level,
        'level_display': p.get_degree_level_display(),
        'mode_display': p.get_study_mode_display(),
        'duration': p.duration_years,
        'language': p.get_localized('language_of_instruction', lang),
        'quota_grant': p.quota_grant,
        'quota_contract': p.quota_contract,
        'department': p.department.get_localized('name', lang) if p.department else '',
        'description': p.get_localized('description', lang),
        'has_pdf': bool(_safe_file_path(p.curriculum_pdf)),
    }


@sync_to_async
def get_program_pdf_file(prog_id: int, lang: str) -> tuple[str | None, str, str | None]:
    p = AcademicProgram.objects.filter(id=prog_id, is_active=True).first()
    if not p:
        return None, '', None
    return (
        _safe_file_path(p.curriculum_pdf),
        f"{p.code} — {p.get_localized('name', lang)}",
        _safe_file_name(p.curriculum_pdf),
    )


@sync_to_async
def get_documents_page(
    doc_type: str,
    page: int = 0,
    per_page: int = 6,
    lang: str = 'uz',
) -> tuple[list[dict], bool, bool]:
    qs = AcademicDocument.objects.filter(doc_type=doc_type, is_active=True)
    total = qs.count()
    offset = max(page, 0) * per_page
    items = list(qs[offset:offset + per_page])
    result = [
        {
            'id': d.id,
            'label': f"{d.get_localized('title', lang)} ({d.file_size_label or 'PDF'})",
        }
        for d in items
    ]
    return result, page > 0, (offset + per_page) < total


@sync_to_async
def get_document_file(doc_id: int, lang: str) -> tuple[str | None, str, str | None]:
    d = AcademicDocument.objects.filter(id=doc_id, is_active=True).first()
    if not d:
        return None, '', None
    title = d.get_localized('title', lang)
    semester = d.get_localized('semester', lang)
    caption = f"📄 <b>{escape(title)}</b>\n🗓 {escape(semester)}\n🎓 {escape(d.course_year)}"
    return _safe_file_path(d.file), caption, _safe_file_name(d.file)


@sync_to_async
def get_hemis_url() -> str | None:
    cache_key = 'tg_hemis_url'
    cached = cache.get(cache_key)
    if cached is not None:
        return cached or None
    settings_obj = FacultySettings.objects.only('hemis_url').first()
    url = settings_obj.hemis_url if settings_obj and settings_obj.hemis_url else ''
    cache.set(cache_key, url, timeout=300)
    return url or None


@sync_to_async
def get_class_schedules_page(
    course_year: int,
    page: int = 0,
    per_page: int = 6,
) -> tuple[list[dict], bool, bool]:
    qs = ClassSchedule.objects.filter(course_year=course_year, is_active=True)
    total = qs.count()
    offset = max(page, 0) * per_page
    items = list(qs[offset:offset + per_page])
    result = [
        {
            'id': s.id,
            'label': f"{s.group_name} ({s.get_study_mode_display()}, {s.file_size_label or 'PDF'})",
        }
        for s in items
    ]
    return result, page > 0, (offset + per_page) < total


@sync_to_async
def get_class_schedule_file(sched_id: int) -> tuple[str | None, str, str | None]:
    s = ClassSchedule.objects.filter(id=sched_id, is_active=True).first()
    if not s:
        return None, '', None
    caption = f"📅 <b>{escape(s.group_name)}</b> ({escape(s.get_course_year_display())}, {escape(s.get_study_mode_display())})"
    return _safe_file_path(s.schedule_pdf), caption, _safe_file_name(s.schedule_pdf)


@sync_to_async
def get_exam_schedules_page(
    page: int = 0,
    per_page: int = 6,
    lang: str = 'uz',
) -> tuple[list[dict], bool, bool]:
    qs = ExamSchedule.objects.filter(is_active=True)
    total = qs.count()
    offset = max(page, 0) * per_page
    items = list(qs[offset:offset + per_page])
    result = [
        {
            'group': e.group_name,
            'subject': e.get_localized('subject_name', lang),
            'type': e.get_exam_type_display(),
            'date': e.exam_date.strftime('%d.%m.%Y'),
            'time': e.exam_time.strftime('%H:%M'),
            'room': e.room_number,
            'examiner': e.examiner,
        }
        for e in items
    ]
    return result, page > 0, (offset + per_page) < total


@sync_to_async
def get_tutors() -> list[dict]:
    tutors = Tutor.objects.filter(is_active=True)
    return [
        {
            'full_name': item.full_name,
            'groups': item.assigned_groups,
            'phone': item.phone,
            'tg_username': item.clean_telegram_username,
        }
        for item in tutors
    ]


@sync_to_async
def get_student_life_page(
    page: int = 0,
    per_page: int = 6,
    lang: str = 'uz',
) -> tuple[list[dict], bool, bool]:
    qs = StudentLifeItem.objects.filter(is_active=True)
    total = qs.count()
    offset = max(page, 0) * per_page
    items = list(qs[offset:offset + per_page])
    result = [
        {
            'id': item.id,
            'label': item.get_localized('title', lang),
        }
        for item in items
    ]
    return result, page > 0, (offset + per_page) < total


@sync_to_async
def get_student_life_detail(item_id: int, lang: str) -> dict | None:
    item = StudentLifeItem.objects.filter(id=item_id, is_active=True).first()
    if not item:
        return None
    return {
        'id': item.id,
        'title': item.get_localized('title', lang),
        'category': item.get_category_display(),
        'content': item.get_localized('content', lang),
        'schedule': item.get_localized('schedule_or_date', lang),
        'coordinator': item.coordinator,
        'location': item.location,
        'has_pdf': bool(_safe_file_path(item.attachment_pdf)),
    }


@sync_to_async
def get_student_life_pdf_file(item_id: int, lang: str) -> tuple[str | None, str, str | None]:
    item = StudentLifeItem.objects.filter(id=item_id, is_active=True).first()
    if not item:
        return None, '', None
    return (
        _safe_file_path(item.attachment_pdf),
        escape(item.get_localized('title', lang)),
        _safe_file_name(item.attachment_pdf),
    )


def _paginate_qs(qs, page: int = 0, per_page: int = 6):
    total = qs.count()
    offset = max(page, 0) * per_page
    return list(qs[offset:offset + per_page]), page > 0, (offset + per_page) < total


@sync_to_async
def get_news_page(
    mode: str = 'all',
    page: int = 0,
    per_page: int = 6,
    lang: str = 'uz',
) -> tuple[list[dict], bool, bool]:
    qs = NewsArticle.objects.filter(is_published=True)
    if mode == 'ann':
        qs = qs.filter(is_announcement=True)
    items, has_prev, has_next = _paginate_qs(qs, page, per_page)
    result = [
        {
            'id': a.id,
            'label': f"{'📢 ' if a.is_announcement else ''}{a.get_localized('title', lang)}",
        }
        for a in items
    ]
    return result, has_prev, has_next


@sync_to_async
def get_news_detail(article_id: int, lang: str) -> dict | None:
    a = NewsArticle.objects.select_related('category').filter(id=article_id, is_published=True).first()
    if not a:
        return None
    return {
        'id': a.id,
        'title': a.get_localized('title', lang),
        'category': a.category.get_localized('name', lang) if a.category else '',
        'date': a.published_at.strftime('%d.%m.%Y'),
        'content': a.get_localized('content', lang) or a.get_localized('summary', lang),
        'has_pdf': bool(_safe_file_path(a.attachment_pdf)),
    }


@sync_to_async
def get_news_pdf_file(article_id: int, lang: str) -> tuple[str | None, str, str | None]:
    a = NewsArticle.objects.filter(id=article_id, is_published=True).first()
    if not a:
        return None, '', None
    return (
        _safe_file_path(a.attachment_pdf),
        escape(a.get_localized('title', lang)),
        _safe_file_name(a.attachment_pdf),
    )


@sync_to_async
def get_conferences_page(
    page: int = 0,
    per_page: int = 6,
    lang: str = 'uz',
) -> tuple[list[dict], bool, bool]:
    qs = Conference.objects.filter(is_active=True)
    items, has_prev, has_next = _paginate_qs(qs, page, per_page)
    result = [
        {
            'id': c.id,
            'label': f"{c.get_localized('title', lang)} ({c.event_date.strftime('%d.%m.%Y')})",
        }
        for c in items
    ]
    return result, has_prev, has_next


@sync_to_async
def get_conference_detail(conf_id: int, lang: str) -> dict | None:
    c = Conference.objects.filter(id=conf_id, is_active=True).first()
    if not c:
        return None
    return {
        'id': c.id,
        'title': c.get_localized('title', lang),
        'event_date': c.event_date.strftime('%d.%m.%Y'),
        'deadline': c.submission_deadline.strftime('%d.%m.%Y'),
        'status': c.get_status_display(),
        'has_pdf': bool(_safe_file_path(c.info_letter_pdf)),
    }


@sync_to_async
def get_conference_pdf_file(conf_id: int, lang: str) -> tuple[str | None, str, str | None]:
    c = Conference.objects.filter(id=conf_id, is_active=True).first()
    if not c:
        return None, '', None
    return (
        _safe_file_path(c.info_letter_pdf),
        escape(c.get_localized('title', lang)),
        _safe_file_name(c.info_letter_pdf),
    )


@sync_to_async
def get_research_projects_page(
    page: int = 0,
    per_page: int = 6,
    lang: str = 'uz',
) -> tuple[list[dict], bool, bool]:
    qs = ResearchProject.objects.filter(is_active=True)
    items, has_prev, has_next = _paginate_qs(qs, page, per_page)
    result = [
        {'id': p.id, 'label': f"{p.get_localized('title', lang)} ({p.years})"}
        for p in items
    ]
    return result, has_prev, has_next


@sync_to_async
def get_research_project_detail(proj_id: int, lang: str) -> dict | None:
    p = ResearchProject.objects.filter(id=proj_id, is_active=True).first()
    if not p:
        return None
    return {
        'id': p.id,
        'title': p.get_localized('title', lang),
        'type': p.get_project_type_display(),
        'leader': p.leader,
        'years': p.years,
        'abstract': p.get_localized('abstract', lang),
    }


@sync_to_async
def get_publications_page(
    page: int = 0,
    per_page: int = 6,
    lang: str = 'uz',
) -> tuple[list[dict], bool, bool]:
    qs = Publication.objects.filter(is_active=True)
    items, has_prev, has_next = _paginate_qs(qs, page, per_page)
    result = [
        {'id': pub.id, 'label': f"{pub.get_localized('title', lang)} ({pub.publish_year})"}
        for pub in items
    ]
    return result, has_prev, has_next


@sync_to_async
def get_publication_detail(pub_id: int, lang: str) -> dict | None:
    pub = Publication.objects.filter(id=pub_id, is_active=True).first()
    if not pub:
        return None
    return {
        'id': pub.id,
        'title': pub.get_localized('title', lang),
        'type': pub.get_pub_type_display(),
        'authors': pub.authors,
        'year': pub.publish_year,
        'isbn': pub.isbn,
        'has_pdf': bool(_safe_file_path(pub.file_pdf)),
    }


@sync_to_async
def get_publication_pdf_file(pub_id: int, lang: str) -> tuple[str | None, str, str | None]:
    pub = Publication.objects.filter(id=pub_id, is_active=True).first()
    if not pub:
        return None, '', None
    return (
        _safe_file_path(pub.file_pdf),
        escape(pub.get_localized('title', lang)),
        _safe_file_name(pub.file_pdf),
    )


@sync_to_async
def get_scientific_clubs(lang: str) -> list[dict]:
    clubs = ScientificClub.objects.select_related('department').filter(is_active=True)
    return [
        {
            'name': c.get_localized('name', lang),
            'department': c.department.get_localized('name', lang) if c.department else '',
            'supervisor': c.supervisor,
            'schedule': c.get_localized('schedule_time', lang),
            'room': c.room_number,
        }
        for c in clubs
    ]


@sync_to_async
def get_contact_info(lang: str) -> dict | None:
    info = ContactInfo.objects.filter(is_active=True).first()
    if info:
        return {
            'address': info.get_localized('building_address', lang),
            'landmark': info.get_localized('landmark', lang),
            'transport': info.get_localized('transport_info', lang),
            'phones': info.dean_phones,
            'email': info.email,
            'hours': info.get_localized('working_hours', lang),
            'channel_url': info.telegram_channel_url or None,
        }
    settings_obj = FacultySettings.objects.first()
    if not settings_obj:
        return None
    return {
        'address': settings_obj.get_localized('address', lang),
        'landmark': '',
        'transport': '',
        'phones': settings_obj.phone,
        'email': settings_obj.email,
        'hours': settings_obj.get_localized('working_hours', lang),
        'channel_url': settings_obj.telegram_url or None,
    }


@sync_to_async
def create_student_appeal(
    full_name: str,
    status_or_group: str,
    contact: str,
    topic: str,
    message: str,
) -> int:
    appeal = StudentAppeal.objects.create(
        full_name=full_name[:160],
        status_or_group=status_or_group[:120],
        contact=contact[:120],
        topic=topic,
        message=message,
    )
    send_appeal_to_telegram(appeal)
    return appeal.id
