"""Fakultet veb-portalining barcha dinamik sahifa ko'rinishlari (views)."""

import json
import os
import re
import uuid

from django.conf import settings
from django.contrib.admin.views.decorators import staff_member_required
from django.core.paginator import Paginator
from django.db.models import Count, F, Q
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, render
from django.utils.text import slugify
from django.views.decorators.http import require_POST

from .forms import StudentAppealForm
from .notifications import send_appeal_to_telegram
from .models import (
    AcademicDocument,
    AcademicProgram,
    ClassSchedule,
    Conference,
    ContactInfo,
    CurriculumSubject,
    DeanOfficeMember,
    Department,
    ExamSchedule,
    FacultyCouncilMember,
    FacultyMember,
    FacultyStat,
    HistoryMilestone,
    NewsArticle,
    NewsCategory,
    Publication,
    ResearchProject,
    ScientificActivity,
    ScientificClub,
    StudentLifeItem,
    StudentSociety,
    Subject,
    TalentedStudent,
    Teacher,
    Tutor,
)


def is_htmx(request) -> bool:
    return request.headers.get('HX-Request') == 'true'


def home(request):
    """Bosh sahifa: barcha bloklar ma'lumotlar bazasidan olinadi."""
    stats = FacultyStat.objects.filter(show_on_home=True)
    departments = (
        Department.objects.filter(is_active=True)
        .annotate(
            programs_count=Count('programs', filter=Q(programs__is_active=True), distinct=True),
            members_count=Count('members', filter=Q(members__is_active=True), distinct=True),
        )[:6]
    )
    programs = AcademicProgram.objects.filter(is_active=True).select_related('department')[:4]
    latest_news = (
        NewsArticle.objects.filter(is_published=True, is_announcement=False)
        .select_related('category')[:3]
    )
    urgent_announcements = (
        NewsArticle.objects.filter(is_published=True, is_urgent=True)
        .select_related('category')[:5]
    )
    schedules = (
        AcademicDocument.objects.filter(is_active=True, doc_type__in=['schedule', 'syllabus'])
        .select_related('department', 'program')[:4]
    )
    featured_science = ScientificActivity.objects.filter(is_active=True, is_featured=True)[:3]

    return render(
        request,
        'portal/home.html',
        {
            'active_page': 'home',
            'stats': stats,
            'departments': departments,
            'programs': programs,
            'latest_news': latest_news,
            'urgent_announcements': urgent_announcements,
            'schedules': schedules,
            'featured_science': featured_science,
        },
    )


def about(request):
    """Fakultet haqida: tarix timeline, dekanat tarkibi, kengash va tashkiliy tuzilma."""
    stats = FacultyStat.objects.all()
    milestones = HistoryMilestone.objects.all()
    dean_office = DeanOfficeMember.objects.filter(is_active=True)
    council_members = FacultyCouncilMember.objects.filter(is_active=True)
    departments = Department.objects.filter(is_active=True)
    regulations = AcademicDocument.objects.filter(is_active=True, doc_type='regulation').select_related('department')

    return render(
        request,
        'portal/about.html',
        {
            'active_page': 'about',
            'stats': stats,
            'milestones': milestones,
            'dean_office': dean_office,
            'council_members': council_members,
            'departments': departments,
            'regulations': regulations,
        },
    )


def departments(request):
    """Kafedralar katalogi (HTMX qidiruv bilan)."""
    q = request.GET.get('q', '').strip()
    dept_qs = (
        Department.objects.filter(is_active=True)
        .annotate(
            programs_count=Count('programs', filter=Q(programs__is_active=True), distinct=True),
            teachers_count=Count('teachers', filter=Q(teachers__is_active=True), distinct=True),
        )
    )
    if q:
        dept_qs = dept_qs.filter(
            Q(name__icontains=q)
            | Q(short_description__icontains=q)
            | Q(head_name__icontains=q)
            | Q(research_areas__icontains=q)
        )

    context = {
        'active_page': 'departments',
        'departments': dept_qs,
        'search_query': q,
    }
    if is_htmx(request):
        return render(request, 'portal/partials/departments_list.html', context)
    return render(request, 'portal/departments.html', context)


def department_detail(request, slug):
    """Tanlangan kafedraning batafsil sahifasi."""
    department = get_object_or_404(Department, slug=slug, is_active=True)
    position = request.GET.get('position', '').strip()

    teachers_qs = department.teachers.filter(is_active=True)
    if position:
        teachers_qs = teachers_qs.filter(position=position)

    if is_htmx(request):
        return render(
            request,
            'portal/partials/department_teachers.html',
            {'teachers': teachers_qs, 'selected_position': position},
        )

    bachelor_subjects = department.subjects.filter(is_active=True, degree_level='bachelor')
    master_subjects = department.subjects.filter(is_active=True, degree_level='master')
    dept_programs = department.programs.filter(is_active=True)
    documents = department.documents.filter(is_active=True)
    science_items = department.scientific_activities.filter(is_active=True)[:4]

    return render(
        request,
        'portal/department_detail.html',
        {
            'active_page': 'departments',
            'department': department,
            'teachers': teachers_qs,
            'selected_position': position,
            'bachelor_subjects': bachelor_subjects,
            'master_subjects': master_subjects,
            'dept_programs': dept_programs,
            'documents': documents,
            'science_items': science_items,
        },
    )


def programs(request):
    """Ta'lim yo'nalishlari hamda Dars jadvallari/Sillabuslar PDF markazi."""
    degree = request.GET.get('degree', '').strip()
    mode = request.GET.get('mode', '').strip()
    q = request.GET.get('q', '').strip()
    doc_type = request.GET.get('doc_type', '').strip()
    dept_slug = request.GET.get('dept', '').strip()
    target = request.GET.get('target', '').strip()

    program_qs = AcademicProgram.objects.filter(is_active=True).select_related('department')
    if degree:
        program_qs = program_qs.filter(degree_level=degree)
    if mode:
        program_qs = program_qs.filter(study_mode=mode)
    if q and target != 'documents':
        program_qs = program_qs.filter(
            Q(name__icontains=q) | Q(code__icontains=q) | Q(description__icontains=q)
        )

    doc_qs = AcademicDocument.objects.filter(is_active=True).select_related('department', 'program')
    if doc_type:
        doc_qs = doc_qs.filter(doc_type=doc_type)
    if dept_slug:
        doc_qs = doc_qs.filter(department__slug=dept_slug)
    if q and target == 'documents':
        doc_qs = doc_qs.filter(
            Q(title__icontains=q) | Q(semester__icontains=q) | Q(course_year__icontains=q)
        )

    all_departments = Department.objects.filter(is_active=True)

    context = {
        'active_page': 'programs',
        'programs': program_qs,
        'documents': doc_qs,
        'all_departments': all_departments,
        'selected_degree': degree,
        'selected_mode': mode,
        'selected_doc_type': doc_type,
        'selected_dept': dept_slug,
        'search_query': q,
    }
    if is_htmx(request):
        if target == 'documents':
            return render(request, 'portal/partials/documents_list.html', context)
        return render(request, 'portal/partials/programs_list.html', context)
    return render(request, 'portal/programs.html', context)


def program_detail(request, slug):
    """Ta'lim yo'nalishi batafsil sahifasi."""
    program = get_object_or_404(
        AcademicProgram.objects.select_related('department'),
        slug=slug,
        is_active=True,
    )
    documents = program.documents.filter(is_active=True)

    # O'quv reja fanlari — semestrlar bo'yicha guruhlangan
    curriculum_qs = program.curriculum_subjects.all()
    semesters = {}
    for subj in curriculum_qs:
        semesters.setdefault(subj.semester, []).append(subj)
    # [(1, [subj, ...]), (2, [subj, ...]), ...]
    semesters_list = sorted(semesters.items())
    total_credits = sum(s.credits for s in curriculum_qs)

    return render(
        request,
        'portal/program_detail.html',
        {
            'active_page': 'programs',
            'program': program,
            'documents': documents,
            'semesters_list': semesters_list,
            'total_credits': total_credits,
        },
    )


def students(request):
    """Talabalar hayoti: 5 ta ichki tab (dars jadvallari, imtihonlar, tyutorlar, stipendiatlar, TIJ)."""
    section = request.GET.get('section', '').strip()
    course = request.GET.get('course', '').strip()
    group_q = request.GET.get('group', '').strip()
    exam_q = request.GET.get('exam_q', '').strip()
    exam_type = request.GET.get('exam_type', '').strip()
    active_tab = request.GET.get('tab', 'schedules').strip() or 'schedules'

    class_schedules = ClassSchedule.objects.filter(is_active=True)
    if course.isdigit():
        class_schedules = class_schedules.filter(course_year=int(course))
    if group_q:
        class_schedules = class_schedules.filter(group_name__icontains=group_q)

    exam_schedules = ExamSchedule.objects.filter(is_active=True)
    if exam_q:
        exam_schedules = exam_schedules.filter(
            Q(group_name__icontains=exam_q) | Q(subject_name__icontains=exam_q)
        )
    if exam_type:
        exam_schedules = exam_schedules.filter(exam_type=exam_type)

    tutors = Tutor.objects.filter(is_active=True)
    talented_students = TalentedStudent.objects.filter(is_active=True)
    society = StudentSociety.objects.filter(is_active=True).first()
    group_choices = (
        ClassSchedule.objects.filter(is_active=True)
        .values_list('group_name', flat=True)
        .distinct()
        .order_by('group_name')
    )

    context = {
        'active_page': 'students',
        'active_tab': active_tab,
        'class_schedules': class_schedules,
        'exam_schedules': exam_schedules,
        'tutors': tutors,
        'talented_students': talented_students,
        'society': society,
        'course_choices': ClassSchedule.COURSE_CHOICES,
        'exam_type_choices': ExamSchedule.EXAM_TYPE_CHOICES,
        'group_choices': group_choices,
        'selected_course': course,
        'selected_group': group_q,
        'exam_query': exam_q,
        'selected_exam_type': exam_type,
    }
    if is_htmx(request):
        if section == 'exams':
            return render(request, 'portal/partials/exam_schedules_list.html', context)
        return render(request, 'portal/partials/class_schedules_list.html', context)
    return render(request, 'portal/students.html', context)


def science(request):
    """Ilmiy faoliyat: konferensiyalar, ilmiy to'garaklar, tadqiqot loyihalari va nashrlar arxivi."""
    section = request.GET.get('section', '').strip()
    activity_type = request.GET.get('type', '').strip()
    q = request.GET.get('q', '').strip()
    pub_q = request.GET.get('pub_q', '').strip()
    pub_dept = request.GET.get('pub_dept', '').strip()

    conferences = Conference.objects.filter(is_active=True)
    clubs = ScientificClub.objects.filter(is_active=True).select_related('department')
    projects = ResearchProject.objects.filter(is_active=True)

    publications = Publication.objects.filter(is_active=True).select_related('department')
    if pub_q:
        publications = publications.filter(
            Q(title__icontains=pub_q) | Q(authors__icontains=pub_q) | Q(isbn__icontains=pub_q)
        )
    if pub_dept:
        publications = publications.filter(department__slug=pub_dept)

    items = ScientificActivity.objects.filter(is_active=True).select_related('department')
    if activity_type:
        items = items.filter(activity_type=activity_type)
    if q:
        items = items.filter(
            Q(title__icontains=q)
            | Q(lead_researcher__icontains=q)
            | Q(grant_code__icontains=q)
            | Q(summary__icontains=q)
        )

    context = {
        'active_page': 'science',
        'conferences': conferences,
        'clubs': clubs,
        'projects': projects,
        'publications': publications,
        'departments': Department.objects.filter(is_active=True),
        'pub_query': pub_q,
        'selected_pub_dept': pub_dept,
        'activities': items,
        'selected_type': activity_type,
        'search_query': q,
        'activity_types': ScientificActivity.TYPE_CHOICES,
    }
    if is_htmx(request):
        if section == 'publications':
            return render(request, 'portal/partials/publications_list.html', context)
        return render(request, 'portal/partials/science_list.html', context)
    return render(request, 'portal/science.html', context)


def news(request):
    """Yangiliklar va rasmiy e'lonlar lentasi (Tezkor panel, HTMX filtr va 9 tadan sahifalash)."""
    category_slug = request.GET.get('category', '').strip()
    kind = request.GET.get('kind', '').strip()
    q = request.GET.get('q', '').strip()
    page_num = request.GET.get('page', 1)

    urgent_articles = (
        NewsArticle.objects.filter(is_published=True, is_urgent=True)
        .select_related('category')[:6]
    )

    articles_qs = (
        NewsArticle.objects.filter(is_published=True)
        .select_related('category')
        .order_by('-is_urgent', '-published_at', '-id')
    )
    if category_slug:
        articles_qs = articles_qs.filter(category__slug=category_slug)
    if kind == 'announcements':
        articles_qs = articles_qs.filter(is_announcement=True)
    elif kind == 'news':
        articles_qs = articles_qs.filter(is_announcement=False)
    if q:
        articles_qs = articles_qs.filter(
            Q(title__icontains=q) | Q(summary__icontains=q) | Q(content__icontains=q)
        )

    paginator = Paginator(articles_qs, 9)
    page_obj = paginator.get_page(page_num)
    categories = NewsCategory.objects.all()

    context = {
        'active_page': 'news',
        'urgent_articles': urgent_articles,
        'page_obj': page_obj,
        'categories': categories,
        'selected_category': category_slug,
        'selected_kind': kind,
        'search_query': q,
    }
    if is_htmx(request):
        return render(request, 'portal/partials/news_list.html', context)
    return render(request, 'portal/news.html', context)


def news_detail(request, slug):
    """Yangilik yoki e'lonning to'liq matni va o'ng tomonda so'nggi yangiliklar."""
    article = get_object_or_404(
        NewsArticle.objects.select_related('category'),
        slug=slug,
        is_published=True,
    )
    NewsArticle.objects.filter(pk=article.pk).update(views_count=F('views_count') + 1)
    article.refresh_from_db()
    related = (
        NewsArticle.objects.filter(is_published=True)
        .exclude(pk=article.pk)
        .select_related('category')[:5]
    )
    return render(
        request,
        'portal/news_detail.html',
        {
            'active_page': 'news',
            'article': article,
            'related_articles': related,
        },
    )


def contact(request):
    """Aloqa sahifasi: ContactInfo ma'lumotlari va StudentAppeal HTMX murojaat tizimi."""
    submitted = False
    if request.method == 'POST':
        form = StudentAppealForm(request.POST)
        if form.is_valid():
            appeal = form.save()
            send_appeal_to_telegram(appeal)
            submitted = True
            form = StudentAppealForm()
    else:
        form = StudentAppealForm()

    contact_info = ContactInfo.objects.filter(is_active=True).first()
    leadership = FacultyMember.objects.filter(is_active=True, is_leadership=True)[:4]
    context = {
        'active_page': 'contact',
        'contact_info': contact_info,
        'form': form,
        'submitted': submitted,
        'leadership': leadership,
    }
    if is_htmx(request) and request.method == 'POST':
        return render(request, 'portal/partials/contact_form.html', context)
    return render(request, 'portal/contact.html', context)


MAX_DIRECT_PDF_BYTES = 25 * 1024 * 1024  # 25 MB


@staff_member_required
@require_POST
def admin_presign_pdf(request):
    """Admin panelidan PDF fayllarni to'g'ridan-to'g'ri Supabase Storage'ga yuklash uchun S3 presigned URL yaratadi."""
    try:
        payload = json.loads(request.body.decode('utf-8'))
    except (UnicodeDecodeError, json.JSONDecodeError):
        return JsonResponse({'error': "Noto'g'ri JSON so'rov."}, status=400)

    filename = os.path.basename(str(payload.get('filename') or '').strip())
    file_size = payload.get('file_size') or 0
    upload_to = str(payload.get('upload_to') or 'documents/').strip().strip('/')

    if not filename or not filename.lower().endswith('.pdf'):
        return JsonResponse({'error': 'Faqat PDF formatidagi fayllarga ruxsat beriladi.'}, status=400)

    try:
        file_size = int(file_size)
    except (TypeError, ValueError):
        return JsonResponse({'error': "Fayl hajmi noto'g'ri ko'rsatilgan."}, status=400)

    if file_size <= 0 or file_size > MAX_DIRECT_PDF_BYTES:
        return JsonResponse(
            {'error': 'PDF fayl hajmi 25 MB dan oshmasligi kerak.'},
            status=400,
        )

    if '..' in upload_to or not re.match(r'^[a-zA-Z0-9_/-]+$', upload_to):
        upload_to = 'documents'

    stem = os.path.splitext(filename)[0]
    safe_stem = slugify(stem)[:60] or 'document'
    object_key = f'{upload_to}/{safe_stem}_{uuid.uuid4().hex[:8]}.pdf'

    if not getattr(settings, 'USE_SUPABASE_STORAGE', False):
        return JsonResponse({'direct_upload': False, 'object_key': object_key})

    if not all([
        getattr(settings, 'AWS_ACCESS_KEY_ID', ''),
        getattr(settings, 'AWS_SECRET_ACCESS_KEY', ''),
        getattr(settings, 'AWS_S3_ENDPOINT_URL', ''),
        getattr(settings, 'AWS_STORAGE_BUCKET_NAME', ''),
    ]):
        return JsonResponse(
            {'error': "Supabase Storage (S3) sozlamalari to'liq kiritilmagan."},
            status=500,
        )

    import boto3
    from botocore.config import Config

    s3_client = boto3.client(
        's3',
        aws_access_key_id=settings.AWS_ACCESS_KEY_ID,
        aws_secret_access_key=settings.AWS_SECRET_ACCESS_KEY,
        endpoint_url=settings.AWS_S3_ENDPOINT_URL,
        region_name=getattr(settings, 'AWS_S3_REGION_NAME', 'eu-central-1'),
        config=Config(signature_version='s3v4', s3={'addressing_style': 'path'}),
    )

    presigned_url = s3_client.generate_presigned_url(
        ClientMethod='put_object',
        Params={
            'Bucket': settings.AWS_STORAGE_BUCKET_NAME,
            'Key': object_key,
            'ContentType': 'application/pdf',
        },
        ExpiresIn=600,
    )

    media_url = (getattr(settings, 'MEDIA_URL', '') or '').rstrip('/')
    public_url = f'{media_url}/{object_key}' if media_url.startswith('http') else ''

    return JsonResponse(
        {
            'direct_upload': True,
            'presigned_url': presigned_url,
            'object_key': object_key,
            'public_url': public_url,
        }
    )
