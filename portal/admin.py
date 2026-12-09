"""Fakultet xodimlari uchun qulay Django Unfold Admin Paneli."""

from django import forms
from django.contrib import admin
from django.core.exceptions import ValidationError
from django.db import models as db_models
from django.urls import reverse_lazy
from django.utils.html import format_html
from django.utils.safestring import mark_safe
from unfold.admin import ModelAdmin, TabularInline
from unfold.contrib.forms.widgets import WysiwygWidget
from unfold.widgets import UnfoldAdminFileFieldWidget

from .models import (
    AcademicDocument,
    AcademicProgram,
    ClassSchedule,
    Conference,
    ContactInfo,
    ContactMessage,
    CurriculumSubject,
    DeanOfficeMember,
    Department,
    ExamSchedule,
    FacultyCouncilMember,
    FacultyMember,
    FacultySettings,
    FacultyStat,
    HistoryMilestone,
    NewsArticle,
    NewsCategory,
    Publication,
    ResearchProject,
    ScientificActivity,
    ScientificClub,
    StudentAppeal,
    StudentLifeItem,
    StudentSociety,
    Subject,
    TalentedStudent,
    Teacher,
    Tutor,
)

admin.site.site_header = 'Fakultet Portal Boshqaruvi'
admin.site.site_title = 'Fakultet Admin'
admin.site.index_title = 'Boshqaruv paneli'


def render_image_preview(image_field, size=44):
    """Admin ro'yxatida rasmning kichik ko'rinishini chiqaradi."""
    if image_field:
        return format_html(
            '<img src="{}" alt="rasm" style="width:{}px;height:{}px;object-fit:cover;border-radius:8px;border:1px solid #e2e8f0;" />',
            image_field.url,
            size,
            size,
        )
    return mark_safe('<span style="color:#94a3b8;font-size:12px;">—</span>')


def render_pdf_badge(file_field):
    """PDF fayl mavjudligini va yuklab olish havolasini ko'rsatadi."""
    if file_field:
        return format_html(
            '<a href="{}" target="_blank" style="display:inline-flex;align-items:center;gap:4px;padding:2px 8px;border-radius:6px;background:#fef3c7;color:#92400e;font-weight:600;font-size:12px;text-decoration:none;">PDF ko‘rish</a>',
            file_field.url,
        )
    return mark_safe('<span style="color:#94a3b8;font-size:12px;">Yo‘q</span>')


class DirectPDFWidget(UnfoldAdminFileFieldWidget):
    """PDF faylni brauzerdan to'g'ridan-to'g'ri Supabase Storage'ga yuklash vidjeti."""

    def value_from_datadict(self, data, files, name):
        uploaded = super().value_from_datadict(data, files, name)
        if uploaded is not None and uploaded is not False:
            return uploaded
        if uploaded is False:
            return False
        direct_key = (data.get(f'{name}__direct_key') or '').strip()
        if direct_key:
            return direct_key
        return None


class DirectUploadPDFFileField(forms.FileField):
    """Direct-to-S3 yuklangan PDF fayl yo'lini (object key) qabul qiluvchi FileField."""

    def clean(self, data, initial=None):
        if isinstance(data, str):
            cleaned_key = data.strip()
            if not cleaned_key:
                return super().clean(None, initial)
            if '..' in cleaned_key or cleaned_key.startswith('/'):
                raise ValidationError("Noto'g'ri fayl yo'li ko'rsatildi.")
            if not cleaned_key.lower().endswith('.pdf'):
                raise ValidationError('Faqat PDF formatidagi fayllar qabul qilinadi.')
            if self.max_length is not None and len(cleaned_key) > self.max_length:
                raise ValidationError(
                    f"Fayl yo'li {self.max_length} belgidan oshmasligi kerak."
                )
            return cleaned_key
        return super().clean(data, initial)


class FastMediaAdminMixin:
    """Admin formalariga client-side rasm siqish va direct PDF yuklashni ulaydi."""

    class Media:
        js = ('admin/js/fast_media_upload.js',)

    def formfield_for_dbfield(self, db_field, request, **kwargs):
        if isinstance(db_field, db_models.FileField) and not isinstance(
            db_field, db_models.ImageField
        ):
            upload_to = (
                db_field.upload_to
                if isinstance(db_field.upload_to, str)
                else 'documents/'
            )
            kwargs['form_class'] = DirectUploadPDFFileField
            kwargs['widget'] = DirectPDFWidget(
                attrs={
                    'accept': '.pdf,application/pdf',
                    'data-direct-pdf': '1',
                    'data-upload-to': upload_to,
                    'data-presign-url': reverse_lazy('portal:admin_presign_pdf'),
                }
            )
        return super().formfield_for_dbfield(db_field, request, **kwargs)


class BasePortalAdmin(FastMediaAdminMixin, ModelAdmin):
    """Barcha Portal ModelAdmin klasslari uchun umumiy baza."""


class BasePortalTabularInline(FastMediaAdminMixin, TabularInline):
    """Barcha Portal TabularInline klasslari uchun umumiy baza."""


class AcademicDocumentInline(BasePortalTabularInline):
    model = AcademicDocument
    extra = 0
    fields = ('title', 'doc_type', 'semester', 'course_year', 'file', 'is_active')


@admin.register(FacultySettings)
class FacultySettingsAdmin(BasePortalAdmin):
    list_display = ('faculty_name', 'university_name', 'phone_dean', 'is_active', 'updated_at')
    list_filter = ('is_active',)
    fieldsets = (
        (
            'Asosiy brending va Top-bar',
            {
                'fields': (
                    'university_name',
                    'university_url',
                    'faculty_name',
                    'faculty_short_name',
                    'motto',
                    'faculty_logo',
                    'hemis_label',
                    'hemis_url',
                    'is_active',
                )
            },
        ),
        (
            'Bosh sahifa ko‘rsatkichlari',
            {
                'fields': (
                    'students_count',
                    'departments_count',
                    'scientific_potential_percent',
                    'teachers_count',
                ),
            },
        ),
        (
            'Bosh sahifa (Hero bo‘limi)',
            {
                'fields': ('hero_badge', 'hero_title', 'hero_subtitle', 'hero_image'),
            },
        ),
        (
            'Dekan murojaati',
            {
                'fields': (
                    'dean_name',
                    'dean_position',
                    'dean_photo',
                    'dean_welcome_title',
                    'dean_welcome_text',
                ),
            },
        ),
        (
            'Fakultet haqida (Missiya, Tarix va Kengash)',
            {
                'fields': ('about_mission', 'about_vision', 'about_history', 'council_intro', 'about_banner'),
            },
        ),
        (
            'Aloqa, Dekanat va Ijtimoiy tarmoqlar',
            {
                'fields': (
                    'address',
                    'working_hours',
                    'phone_dean',
                    'phone_admission',
                    'email',
                    'telegram_handle',
                    'telegram_url',
                    'instagram_url',
                    'youtube_url',
                    'map_embed_url',
                    'footer_description',
                ),
            },
        ),
        (
            'Tarjimalar (RU / EN) — ixtiyoriy',
            {
                'classes': ('collapse',),
                'fields': (
                    'university_name_ru',
                    'university_name_en',
                    'faculty_name_ru',
                    'faculty_name_en',
                    'motto_ru',
                    'motto_en',
                    'hemis_label_ru',
                    'hemis_label_en',
                    'hero_badge_ru',
                    'hero_badge_en',
                    'hero_title_ru',
                    'hero_title_en',
                    'hero_subtitle_ru',
                    'hero_subtitle_en',
                    'dean_welcome_title_ru',
                    'dean_welcome_title_en',
                    'dean_welcome_text_ru',
                    'dean_welcome_text_en',
                    'dean_position_ru',
                    'dean_position_en',
                    'about_mission_ru',
                    'about_mission_en',
                    'about_vision_ru',
                    'about_vision_en',
                    'about_history_ru',
                    'about_history_en',
                    'council_intro_ru',
                    'council_intro_en',
                    'address_ru',
                    'address_en',
                    'working_hours_ru',
                    'working_hours_en',
                    'footer_description_ru',
                    'footer_description_en',
                ),
            },
        ),
    )


@admin.register(FacultyStat)
class FacultyStatAdmin(BasePortalAdmin):
    list_display = ('label', 'value', 'suffix', 'icon', 'order', 'show_on_home')
    list_editable = ('order', 'show_on_home')
    fieldsets = (
        ("Asosiy ma'lumotlar", {'fields': ('label', 'value', 'suffix', 'icon', 'order', 'show_on_home')}),
        ('Tarjimalar (RU / EN)', {'classes': ('collapse',), 'fields': ('label_ru', 'label_en')}),
    )


@admin.register(HistoryMilestone)
class HistoryMilestoneAdmin(BasePortalAdmin):
    list_display = ('year', 'title', 'order')
    list_editable = ('order',)
    fieldsets = (
        ("Asosiy ma'lumotlar", {'fields': ('year', 'title', 'description', 'order')}),
        ('Tarjimalar (RU / EN)', {'classes': ('collapse',), 'fields': ('title_ru', 'title_en', 'description_ru', 'description_en')}),
    )


@admin.register(DeanOfficeMember)
class DeanOfficeMemberAdmin(BasePortalAdmin):
    list_display = ('preview_photo', 'full_name', 'position', 'room_number', 'phone', 'order', 'is_active')
    list_editable = ('order', 'is_active')
    search_fields = ('full_name', 'position', 'academic_degree', 'room_number')
    fieldsets = (
        (
            'Dekanat a’zosi',
            {
                'fields': (
                    'full_name',
                    'position',
                    'academic_degree',
                    'photo',
                    'reception_hours',
                    'room_number',
                    'phone',
                    'email',
                    'order',
                    'is_active',
                )
            },
        ),
        (
            'Tarjimalar (RU / EN)',
            {
                'classes': ('collapse',),
                'fields': (
                    'position_ru',
                    'position_en',
                    'academic_degree_ru',
                    'academic_degree_en',
                    'reception_hours_ru',
                    'reception_hours_en',
                ),
            },
        ),
    )

    @admin.display(description='Surat')
    def preview_photo(self, obj):
        return render_image_preview(obj.photo)


@admin.register(FacultyCouncilMember)
class FacultyCouncilMemberAdmin(BasePortalAdmin):
    list_display = ('full_name', 'main_position', 'council_role', 'order', 'is_active')
    list_editable = ('order', 'is_active')
    search_fields = ('full_name', 'main_position', 'council_role')
    fieldsets = (
        (
            'Kengash a’zosi',
            {'fields': ('full_name', 'main_position', 'council_role', 'order', 'is_active')},
        ),
        (
            'Tarjimalar (RU / EN)',
            {
                'classes': ('collapse',),
                'fields': ('main_position_ru', 'main_position_en', 'council_role_ru', 'council_role_en'),
            },
        ),
    )


class TeacherInline(BasePortalTabularInline):
    model = Teacher
    extra = 0
    fields = ('full_name', 'position', 'academic_degree', 'google_scholar_url', 'scopus_url', 'order', 'is_active')


class SubjectInline(BasePortalTabularInline):
    model = Subject
    extra = 0
    fields = ('name', 'degree_level', 'semester', 'credits', 'order', 'is_active')


@admin.register(Department)
class DepartmentAdmin(BasePortalAdmin):
    list_display = ('preview_image', 'name', 'code', 'head_name', 'phone', 'order', 'is_active')
    list_filter = ('is_active',)
    search_fields = ('name', 'head_name', 'code')
    prepopulated_fields = {'slug': ('name',)}
    inlines = [TeacherInline, SubjectInline, AcademicDocumentInline]
    fieldsets = (
        (
            'Kafedra asosiy ma’lumotlari',
            {'fields': ('name', 'slug', 'code', 'established_year', 'cover_image', 'order', 'is_active')},
        ),
        (
            'Kafedra mudiri va Aloqa',
            {'fields': ('head_name', 'head_photo', 'head_degree', 'head_reception_hours', 'phone', 'email', 'room_number')},
        ),
        (
            'Tavsif va Ilmiy yo‘nalishlar',
            {'fields': ('short_description', 'description', 'research_areas')},
        ),
        (
            'Tarjimalar (RU / EN)',
            {
                'classes': ('collapse',),
                'fields': (
                    'name_ru',
                    'name_en',
                    'head_degree_ru',
                    'head_degree_en',
                    'head_reception_hours_ru',
                    'head_reception_hours_en',
                    'short_description_ru',
                    'short_description_en',
                    'description_ru',
                    'description_en',
                    'research_areas_ru',
                    'research_areas_en',
                ),
            },
        ),
    )

    @admin.display(description='Rasm')
    def preview_image(self, obj):
        return render_image_preview(obj.cover_image)


@admin.register(Teacher)
class TeacherAdmin(BasePortalAdmin):
    list_display = ('preview_photo', 'full_name', 'department', 'position', 'academic_degree', 'order', 'is_active')
    list_filter = ('department', 'position', 'is_active')
    list_editable = ('order', 'is_active')
    search_fields = ('full_name', 'academic_degree', 'department__name')
    fieldsets = (
        (
            "Asosiy ma'lumotlar",
            {
                'fields': (
                    'department',
                    'full_name',
                    'photo',
                    'position',
                    'academic_degree',
                    'google_scholar_url',
                    'scopus_url',
                    'order',
                    'is_active',
                )
            },
        ),
        (
            'Tarjimalar (RU / EN)',
            {'classes': ('collapse',), 'fields': ('academic_degree_ru', 'academic_degree_en')},
        ),
    )

    @admin.display(description='Surat')
    def preview_photo(self, obj):
        return render_image_preview(obj.photo)


@admin.register(Subject)
class SubjectAdmin(BasePortalAdmin):
    list_display = ('name', 'department', 'degree_level', 'semester', 'credits', 'order', 'is_active')
    list_filter = ('department', 'degree_level', 'is_active')
    list_editable = ('order', 'is_active')
    search_fields = ('name', 'semester', 'department__name')
    fieldsets = (
        (
            "Fan ma'lumotlari",
            {'fields': ('department', 'name', 'degree_level', 'semester', 'credits', 'order', 'is_active')},
        ),
        (
            'Tarjimalar (RU / EN)',
            {'classes': ('collapse',), 'fields': ('name_ru', 'name_en')},
        ),
    )


@admin.register(FacultyMember)
class FacultyMemberAdmin(BasePortalAdmin):
    list_display = ('preview_photo', 'full_name', 'position', 'department', 'role_type', 'is_leadership', 'cv_badge', 'is_active')
    list_filter = ('role_type', 'is_leadership', 'department', 'is_active')
    search_fields = ('full_name', 'position', 'academic_degree', 'research_interests')
    prepopulated_fields = {'slug': ('full_name',)}
    fieldsets = (
        (
            'Shaxsiy va lavozim ma’lumotlari',
            {
                'fields': (
                    'full_name',
                    'slug',
                    'role_type',
                    'position',
                    'academic_degree',
                    'department',
                    'photo',
                    'is_leadership',
                    'order',
                    'is_active',
                )
            },
        ),
        (
            'Akademik faoliyat va Aloqa',
            {
                'fields': (
                    'bio',
                    'research_interests',
                    'reception_hours',
                    'email',
                    'phone',
                    'orcid_url',
                    'scholar_url',
                    'syllabus_or_cv',
                )
            },
        ),
        (
            'Tarjimalar (RU / EN)',
            {
                'classes': ('collapse',),
                'fields': (
                    'position_ru',
                    'position_en',
                    'academic_degree_ru',
                    'academic_degree_en',
                    'bio_ru',
                    'bio_en',
                    'research_interests_ru',
                    'research_interests_en',
                    'reception_hours_ru',
                    'reception_hours_en',
                ),
            },
        ),
    )

    @admin.display(description='Surat')
    def preview_photo(self, obj):
        return render_image_preview(obj.photo)

    @admin.display(description='CV (PDF)')
    def cv_badge(self, obj):
        return render_pdf_badge(obj.syllabus_or_cv)


class CurriculumSubjectInline(BasePortalTabularInline):
    model = CurriculumSubject
    extra = 1
    fields = ('semester', 'name', 'credits', 'order')


@admin.register(CurriculumSubject)
class CurriculumSubjectAdmin(BasePortalAdmin):
    list_display = ('program', 'semester', 'name', 'credits', 'order')
    list_filter = ('program', 'semester')
    list_editable = ('order',)
    search_fields = ('name', 'program__name', 'program__code')
    fieldsets = (
        (
            "Fan ma‘lumotlari",
            {'fields': ('program', 'semester', 'name', 'credits', 'order')},
        ),
        (
            'Tarjimalar (RU / EN)',
            {'classes': ('collapse',), 'fields': ('name_ru', 'name_en')},
        ),
    )


@admin.register(AcademicProgram)
class AcademicProgramAdmin(BasePortalAdmin):
    list_display = ('code', 'name', 'degree_level', 'study_mode', 'department', 'curriculum_badge', 'is_active')
    list_filter = ('degree_level', 'study_mode', 'department', 'is_active')
    search_fields = ('code', 'name', 'description')
    prepopulated_fields = {'slug': ('code', 'name')}
    inlines = [CurriculumSubjectInline, AcademicDocumentInline]
    fieldsets = (
        (
            'Yo‘nalish ko‘rsatkichlari',
            {
                'fields': (
                    'code',
                    'name',
                    'slug',
                    'degree_level',
                    'study_mode',
                    'duration_years',
                    'language_of_instruction',
                    'quota_grant',
                    'quota_contract',
                    'department',
                    'curriculum_pdf',
                    'order',
                    'is_active',
                )
            },
        ),
        ('Tavsif va Istiqbollar', {'fields': ('description', 'career_prospects')}),
        (
            'Malaka talablari va Karyera',
            {
                'fields': (
                    'qualification_requirements',
                    'career_positions',
                    'partner_organizations',
                ),
            },
        ),
        (
            'Tarjimalar (RU / EN)',
            {
                'classes': ('collapse',),
                'fields': (
                    'name_ru',
                    'name_en',
                    'language_of_instruction_ru',
                    'language_of_instruction_en',
                    'description_ru',
                    'description_en',
                    'career_prospects_ru',
                    'career_prospects_en',
                    'qualification_requirements_ru',
                    'qualification_requirements_en',
                    'career_positions_ru',
                    'career_positions_en',
                    'partner_organizations_ru',
                    'partner_organizations_en',
                ),
            },
        ),
    )

    @admin.display(description="O‘quv rejasi")
    def curriculum_badge(self, obj):
        return render_pdf_badge(obj.curriculum_pdf)


@admin.register(AcademicDocument)
class AcademicDocumentAdmin(BasePortalAdmin):
    list_display = ('title', 'doc_type', 'semester', 'course_year', 'department', 'pdf_badge', 'published_at', 'is_active')
    list_filter = ('doc_type', 'department', 'course_year', 'is_active')
    search_fields = ('title', 'semester', 'description')
    fieldsets = (
        (
            'Hujjat ma’lumotlari va PDF fayl',
            {
                'fields': (
                    'title',
                    'doc_type',
                    'semester',
                    'course_year',
                    'department',
                    'program',
                    'file',
                    'description',
                    'published_at',
                    'is_active',
                )
            },
        ),
        (
            'Tarjimalar (RU / EN)',
            {
                'classes': ('collapse',),
                'fields': ('title_ru', 'title_en', 'semester_ru', 'semester_en', 'description_ru', 'description_en'),
            },
        ),
    )

    @admin.display(description='Fayl')
    def pdf_badge(self, obj):
        return render_pdf_badge(obj.file)


@admin.register(StudentLifeItem)
class StudentLifeItemAdmin(BasePortalAdmin):
    list_display = ('preview_image', 'title', 'category', 'coordinator', 'schedule_or_date', 'pdf_badge', 'is_active')
    list_filter = ('category', 'is_active')
    search_fields = ('title', 'summary', 'coordinator')
    prepopulated_fields = {'slug': ('title',)}
    fieldsets = (
        (
            'Asosiy ma’lumotlar',
            {
                'fields': (
                    'title',
                    'slug',
                    'category',
                    'summary',
                    'content',
                    'image',
                    'attachment_pdf',
                    'schedule_or_date',
                    'coordinator',
                    'location',
                    'order',
                    'is_active',
                )
            },
        ),
        (
            'Tarjimalar (RU / EN)',
            {
                'classes': ('collapse',),
                'fields': (
                    'title_ru',
                    'title_en',
                    'summary_ru',
                    'summary_en',
                    'content_ru',
                    'content_en',
                    'schedule_or_date_ru',
                    'schedule_or_date_en',
                ),
            },
        ),
    )

    @admin.display(description='Rasm')
    def preview_image(self, obj):
        return render_image_preview(obj.image)

    @admin.display(description='PDF')
    def pdf_badge(self, obj):
        return render_pdf_badge(obj.attachment_pdf)


@admin.register(ClassSchedule)
class ClassScheduleAdmin(BasePortalAdmin):
    list_display = ('group_name', 'course_year', 'study_mode', 'pdf_badge', 'updated_at', 'is_active')
    list_filter = ('course_year', 'study_mode', 'is_active')
    search_fields = ('group_name',)

    @admin.display(description='Dars jadvali')
    def pdf_badge(self, obj):
        return render_pdf_badge(obj.schedule_pdf)


@admin.register(ExamSchedule)
class ExamScheduleAdmin(BasePortalAdmin):
    list_display = ('group_name', 'subject_name', 'exam_type', 'exam_date', 'exam_time', 'room_number', 'examiner', 'is_active')
    list_filter = ('exam_type', 'exam_date', 'is_active')
    search_fields = ('group_name', 'subject_name', 'examiner', 'room_number')


@admin.register(Tutor)
class TutorAdmin(BasePortalAdmin):
    list_display = ('preview_image', 'full_name', 'assigned_groups', 'phone', 'telegram_username', 'order', 'is_active')
    list_filter = ('is_active',)
    search_fields = ('full_name', 'assigned_groups', 'phone', 'telegram_username')
    list_editable = ('order', 'is_active')

    @admin.display(description='Surat')
    def preview_image(self, obj):
        return render_image_preview(obj.photo)


@admin.register(TalentedStudent)
class TalentedStudentAdmin(BasePortalAdmin):
    list_display = ('preview_image', 'full_name', 'course_year', 'achievement_type', 'order', 'is_active')
    list_filter = ('achievement_type', 'course_year', 'is_active')
    search_fields = ('full_name', 'achievement_description')
    list_editable = ('order', 'is_active')

    @admin.display(description='Surat')
    def preview_image(self, obj):
        return render_image_preview(obj.photo)


@admin.register(StudentSociety)
class StudentSocietyAdmin(BasePortalAdmin):
    list_display = ('title', 'leader_name', 'phone', 'telegram_url', 'updated_at', 'is_active')
    list_filter = ('is_active',)
    search_fields = ('title', 'leader_name', 'description')


@admin.register(Conference)
class ConferenceAdmin(BasePortalAdmin):
    list_display = ('title', 'event_date', 'submission_deadline', 'status', 'pdf_badge', 'is_active')
    list_filter = ('status', 'event_date', 'is_active')
    search_fields = ('title',)

    @admin.display(description='Axborot xati')
    def pdf_badge(self, obj):
        return render_pdf_badge(obj.info_letter_pdf)


@admin.register(ScientificClub)
class ScientificClubAdmin(BasePortalAdmin):
    list_display = ('name', 'department', 'supervisor', 'schedule_time', 'room_number', 'is_active')
    list_filter = ('department', 'is_active')
    search_fields = ('name', 'supervisor', 'room_number')


@admin.register(ResearchProject)
class ResearchProjectAdmin(BasePortalAdmin):
    list_display = ('title', 'project_type', 'leader', 'years', 'is_active')
    list_filter = ('project_type', 'is_active')
    search_fields = ('title', 'leader', 'abstract')


@admin.register(Publication)
class PublicationAdmin(BasePortalAdmin):
    list_display = ('preview_image', 'title', 'pub_type', 'authors', 'department', 'publish_year', 'isbn', 'pdf_badge', 'is_active')
    list_filter = ('pub_type', 'department', 'publish_year', 'is_active')
    search_fields = ('title', 'authors', 'isbn')

    @admin.display(description='Muqova')
    def preview_image(self, obj):
        return render_image_preview(obj.cover_image)

    @admin.display(description='PDF')
    def pdf_badge(self, obj):
        return render_pdf_badge(obj.file_pdf)


@admin.register(ScientificActivity)
class ScientificActivityAdmin(BasePortalAdmin):
    list_display = ('title', 'activity_type', 'department', 'lead_researcher', 'year', 'pdf_badge', 'is_featured', 'is_active')
    list_filter = ('activity_type', 'department', 'year', 'is_featured', 'is_active')
    search_fields = ('title', 'lead_researcher', 'grant_code', 'journal_or_venue')
    prepopulated_fields = {'slug': ('title',)}
    fieldsets = (
        (
            'Ilmiy faoliyat ma’lumotlari',
            {
                'fields': (
                    'title',
                    'slug',
                    'activity_type',
                    'department',
                    'lead_researcher',
                    'year',
                    'grant_code',
                    'journal_or_venue',
                    'published_date',
                    'is_featured',
                    'is_active',
                )
            },
        ),
        (
            'Mazmuni va Hujjatlar',
            {'fields': ('summary', 'content', 'image', 'document_pdf', 'external_url')},
        ),
        (
            'Tarjimalar (RU / EN)',
            {
                'classes': ('collapse',),
                'fields': (
                    'title_ru',
                    'title_en',
                    'journal_or_venue_ru',
                    'journal_or_venue_en',
                    'summary_ru',
                    'summary_en',
                    'content_ru',
                    'content_en',
                ),
            },
        ),
    )

    @admin.display(description='PDF')
    def pdf_badge(self, obj):
        return render_pdf_badge(obj.document_pdf)


@admin.register(NewsCategory)
class NewsCategoryAdmin(BasePortalAdmin):
    list_display = ('name', 'slug', 'order')
    list_editable = ('order',)
    prepopulated_fields = {'slug': ('name',)}
    fieldsets = (
        ('Rukn nomi', {'fields': ('name', 'slug', 'order')}),
        ('Tarjimalar (RU / EN)', {'classes': ('collapse',), 'fields': ('name_ru', 'name_en')}),
    )


@admin.register(NewsArticle)
class NewsArticleAdmin(BasePortalAdmin):
    list_display = ('preview_image', 'title', 'category', 'published_at', 'views_count', 'is_featured', 'is_announcement', 'is_urgent', 'pdf_badge', 'is_published')
    list_filter = ('category', 'is_featured', 'is_announcement', 'is_urgent', 'is_published', 'published_at')
    list_editable = ('is_urgent', 'is_published')
    search_fields = ('title', 'summary', 'content')
    prepopulated_fields = {'slug': ('title',)}
    readonly_fields = ('views_count',)
    date_hierarchy = 'published_at'
    fieldsets = (
        (
            'Yangilik / E’lon',
            {
                'fields': (
                    'title',
                    'slug',
                    'category',
                    'summary',
                    'content',
                    'image',
                    'attachment_pdf',
                    'published_at',
                    'views_count',
                    'is_featured',
                    'is_announcement',
                    'is_urgent',
                    'is_published',
                )
            },
        ),
        (
            'Tarjimalar (RU / EN)',
            {
                'classes': ('collapse',),
                'fields': ('title_ru', 'title_en', 'summary_ru', 'summary_en', 'content_ru', 'content_en'),
            },
        ),
    )

    def formfield_for_dbfield(self, db_field, request, **kwargs):
        if db_field.name in ('content', 'content_ru', 'content_en'):
            kwargs['widget'] = WysiwygWidget()
        return super().formfield_for_dbfield(db_field, request, **kwargs)

    @admin.display(description='Rasm')
    def preview_image(self, obj):
        return render_image_preview(obj.image)

    @admin.display(description='PDF')
    def pdf_badge(self, obj):
        return render_pdf_badge(obj.attachment_pdf)


@admin.register(ContactMessage)
class ContactMessageAdmin(BasePortalAdmin):
    list_display = ('full_name', 'email', 'phone', 'subject', 'created_at', 'is_resolved')
    list_filter = ('is_resolved', 'created_at')
    search_fields = ('full_name', 'email', 'subject', 'message')
    readonly_fields = ('full_name', 'email', 'phone', 'subject', 'message', 'created_at')
    list_editable = ('is_resolved',)


@admin.register(ContactInfo)
class ContactInfoAdmin(BasePortalAdmin):
    list_display = ('building_address', 'dean_phones', 'email', 'working_hours', 'is_active', 'updated_at')
    list_filter = ('is_active',)
    fieldsets = (
        (
            'Manzil va transport',
            {'fields': ('building_address', 'landmark', 'transport_info', 'map_iframe', 'is_active')},
        ),
        (
            'Aloqa va Telegram',
            {'fields': ('dean_phones', 'email', 'working_hours', 'telegram_channel_url', 'telegram_bot_url')},
        ),
        (
            'Tarjimalar (RU / EN)',
            {
                'classes': ('collapse',),
                'fields': (
                    'building_address_ru',
                    'building_address_en',
                    'landmark_ru',
                    'landmark_en',
                    'transport_info_ru',
                    'transport_info_en',
                    'working_hours_ru',
                    'working_hours_en',
                ),
            },
        ),
    )


@admin.register(StudentAppeal)
class StudentAppealAdmin(BasePortalAdmin):
    list_display = ('full_name', 'status_or_group', 'contact', 'topic', 'status', 'created_at')
    list_filter = ('status', 'topic', 'created_at')
    search_fields = ('full_name', 'status_or_group', 'contact', 'message')
    readonly_fields = ('full_name', 'status_or_group', 'contact', 'topic', 'message', 'created_at')
    list_editable = ('status',)
