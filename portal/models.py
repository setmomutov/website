"""Fakultet veb-portali uchun ma'lumotlar bazasi modellari."""

from django.core.validators import FileExtensionValidator
from django.db import models
from django.urls import reverse
from django.utils import timezone, translation
from django.utils.text import slugify

from .validators import validate_file_size_20mb, validate_image_size_10mb


PDF_VALIDATORS = [
    FileExtensionValidator(allowed_extensions=['pdf']),
    validate_file_size_20mb,
]
IMAGE_VALIDATORS = [
    FileExtensionValidator(allowed_extensions=['jpg', 'jpeg', 'png', 'webp']),
    validate_image_size_10mb,
]


class LocalizedModelMixin:
    """Faol tilga (uz/ru/en) mos maydon qiymatini qaytaruvchi yordamchi miksin."""

    def get_localized(self, field_name: str, lang: str | None = None) -> str:
        active_lang = (lang or translation.get_language() or 'uz')[:2].lower()
        if active_lang in ('ru', 'en'):
            translated = getattr(self, f'{field_name}_{active_lang}', '')
            if translated:
                return translated
        return getattr(self, field_name, '')


def format_file_size(file_field) -> str:
    """Yuklangan fayl hajmini odam o'qiy oladigan ko'rinishda qaytaradi."""
    if not file_field:
        return ''
    try:
        size = file_field.size
    except (OSError, ValueError):
        return 'PDF'
    if size < 1024:
        return f'{size} B'
    if size < 1024 * 1024:
        return f'{size / 1024:.0f} KB'
    return f'{size / (1024 * 1024):.1f} MB'


class FacultySettings(LocalizedModelMixin, models.Model):
    """Fakultetning umumiy sozlamalari, brending, kontakt va sahifa matnlari."""

    university_name = models.CharField(
        'Universitet nomi (UZ)',
        max_length=255,
        help_text="Top-bar va footerda ko'rinadigan bosh universitet nomi.",
    )
    university_name_ru = models.CharField('Universitet nomi (RU)', max_length=255, blank=True)
    university_name_en = models.CharField('Universitet nomi (EN)', max_length=255, blank=True)
    university_url = models.URLField('Asosiy universitet sayti', default='https://tuit.uz')

    faculty_name = models.CharField('Fakultet to‘liq nomi (UZ)', max_length=255)
    faculty_name_ru = models.CharField('Fakultet nomi (RU)', max_length=255, blank=True)
    faculty_name_en = models.CharField('Fakultet nomi (EN)', max_length=255, blank=True)
    faculty_short_name = models.CharField('Qisqa nomi / Shifr', max_length=64, blank=True)
    motto = models.CharField(
        'Fakultet shiori (UZ)',
        max_length=255,
        default="Ilm-fan, raqamli innovatsiyalar va sifatli muhandislik ta'limi!",
    )
    motto_ru = models.CharField('Fakultet shiori (RU)', max_length=255, blank=True)
    motto_en = models.CharField('Fakultet shiori (EN)', max_length=255, blank=True)
    students_count = models.PositiveIntegerField('Talabalar soni', default=2480)
    departments_count = models.PositiveIntegerField('Kafedralar soni', default=4)
    scientific_potential_percent = models.PositiveSmallIntegerField('Ilmiy salohiyat foizi (%)', default=68)
    teachers_count = models.PositiveIntegerField("Professor-o'qituvchilar soni", default=96)
    faculty_logo = models.ImageField(
        'Fakultet logotipi',
        upload_to='branding/',
        validators=IMAGE_VALIDATORS,
        blank=True,
        null=True,
    )

    hemis_label = models.CharField('HEMIS tugmasi matni (UZ)', max_length=64, default='HEMIS tizimi')
    hemis_label_ru = models.CharField('HEMIS tugmasi (RU)', max_length=64, blank=True)
    hemis_label_en = models.CharField('HEMIS tugmasi (EN)', max_length=64, blank=True)
    hemis_url = models.URLField('HEMIS tizimi havolasi', default='https://hemis.uz')

    hero_badge = models.CharField('Bosh sahifa nishoni (UZ)', max_length=120, blank=True)
    hero_badge_ru = models.CharField('Bosh sahifa nishoni (RU)', max_length=120, blank=True)
    hero_badge_en = models.CharField('Bosh sahifa nishoni (EN)', max_length=120, blank=True)
    hero_title = models.CharField('Bosh sahifa sarlavhasi (UZ)', max_length=255)
    hero_title_ru = models.CharField('Bosh sahifa sarlavhasi (RU)', max_length=255, blank=True)
    hero_title_en = models.CharField('Bosh sahifa sarlavhasi (EN)', max_length=255, blank=True)
    hero_subtitle = models.TextField('Bosh sahifa qisqa tavsifi (UZ)')
    hero_subtitle_ru = models.TextField('Bosh sahifa tavsifi (RU)', blank=True)
    hero_subtitle_en = models.TextField('Bosh sahifa tavsifi (EN)', blank=True)
    hero_image = models.ImageField(
        'Bosh sahifa asosiy rasmi',
        upload_to='branding/',
        validators=IMAGE_VALIDATORS,
        blank=True,
        null=True,
    )

    dean_welcome_title = models.CharField('Dekan murojaati sarlavhasi (UZ)', max_length=255)
    dean_welcome_title_ru = models.CharField('Dekan murojaati sarlavhasi (RU)', max_length=255, blank=True)
    dean_welcome_title_en = models.CharField('Dekan murojaati sarlavhasi (EN)', max_length=255, blank=True)
    dean_welcome_text = models.TextField('Dekan murojaati matni (UZ)')
    dean_welcome_text_ru = models.TextField('Dekan murojaati matni (RU)', blank=True)
    dean_welcome_text_en = models.TextField('Dekan murojaati matni (EN)', blank=True)
    dean_name = models.CharField('Dekan F.I.Sh.', max_length=160)
    dean_position = models.CharField('Dekan lavozimi va ilmiy darajasi (UZ)', max_length=200)
    dean_position_ru = models.CharField('Dekan lavozimi (RU)', max_length=200, blank=True)
    dean_position_en = models.CharField('Dekan lavozimi (EN)', max_length=200, blank=True)
    dean_photo = models.ImageField(
        'Dekan surati',
        upload_to='branding/',
        validators=IMAGE_VALIDATORS,
        blank=True,
        null=True,
    )

    about_mission = models.TextField('Fakultet missiyasi (UZ)')
    about_mission_ru = models.TextField('Fakultet missiyasi (RU)', blank=True)
    about_mission_en = models.TextField('Fakultet missiyasi (EN)', blank=True)
    about_vision = models.TextField('Strategik maqsad va qarashlar (UZ)')
    about_vision_ru = models.TextField('Strategik maqsad (RU)', blank=True)
    about_vision_en = models.TextField('Strategik maqsad (EN)', blank=True)
    about_history = models.TextField('Fakultet tarixi (UZ)')
    about_history_ru = models.TextField('Fakultet tarixi (RU)', blank=True)
    about_history_en = models.TextField('Fakultet tarixi (EN)', blank=True)
    council_intro = models.TextField(
        'Fakultet kengashi vazifalari haqida kirish matni (UZ)',
        default='Fakultet kengashi o‘quv, ilmiy-tadqiqot, ma’naviy-ma’rifiy va kadrlar tayyorlash faoliyatini muvofiqlashtiruvchi oliy kollegial organdir.',
    )
    council_intro_ru = models.TextField('Fakultet kengashi matni (RU)', blank=True)
    council_intro_en = models.TextField('Fakultet kengashi matni (EN)', blank=True)
    about_banner = models.ImageField(
        'Fakultet haqida sahifasi rasmi',
        upload_to='branding/',
        validators=IMAGE_VALIDATORS,
        blank=True,
        null=True,
    )

    address = models.CharField('Manzil (UZ)', max_length=255)
    address_ru = models.CharField('Manzil (RU)', max_length=255, blank=True)
    address_en = models.CharField('Manzil (EN)', max_length=255, blank=True)
    working_hours = models.CharField('Ish tartibi (UZ)', max_length=160)
    working_hours_ru = models.CharField('Ish tartibi (RU)', max_length=160, blank=True)
    working_hours_en = models.CharField('Ish tartibi (EN)', max_length=160, blank=True)
    phone_dean = models.CharField('Dekanat telefoni', max_length=64)
    phone_admission = models.CharField('Qabulxona / Metodik bo‘lim telefoni', max_length=64, blank=True)
    email = models.EmailField('Rasmiy elektron pochta')
    telegram_url = models.URLField('Rasmiy Telegram kanal havolasi')
    telegram_handle = models.CharField('Telegram kanal nomi', max_length=80, default='@fakultet_rasmiy')
    instagram_url = models.URLField('Instagram havolasi', blank=True)
    youtube_url = models.URLField('YouTube havolasi', blank=True)
    map_embed_url = models.URLField('Xarita (Google/Yandex embed) havolasi', max_length=500, blank=True)

    footer_description = models.TextField('Footer qisqa tavsifi (UZ)')
    footer_description_ru = models.TextField('Footer tavsifi (RU)', blank=True)
    footer_description_en = models.TextField('Footer tavsifi (EN)', blank=True)

    is_active = models.BooleanField('Faol konfiguratsiya', default=True)
    updated_at = models.DateTimeField('Yangilangan sana', auto_now=True)

    class Meta:
        verbose_name = 'Fakultet sozlamasi'
        verbose_name_plural = 'Fakultet sozlamalari'

    def __str__(self) -> str:
        return self.faculty_name


class FacultyStat(LocalizedModelMixin, models.Model):
    """Bosh sahifa va Fakultet haqida sahifasidagi asosiy raqamli ko'rsatkichlar."""

    ICON_CHOICES = [
        ('students', 'Talabalar'),
        ('teachers', "Professor-o'qituvchilar"),
        ('departments', 'Kafedralar'),
        ('programs', "Ta'lim yo'nalishlari"),
        ('science', 'Ilmiy loyihalar'),
        ('employment', 'Bandlik darajasi'),
    ]

    label = models.CharField("Ko'rsatkich nomi (UZ)", max_length=120)
    label_ru = models.CharField("Ko'rsatkich nomi (RU)", max_length=120, blank=True)
    label_en = models.CharField("Ko'rsatkich nomi (EN)", max_length=120, blank=True)
    value = models.CharField('Qiymat', max_length=32, help_text='Masalan: 2 450 yoki 94%')
    suffix = models.CharField("Qo'shimcha belgi", max_length=24, blank=True, help_text='Masalan: + yoki %')
    icon = models.CharField('Belgicha turi', max_length=32, choices=ICON_CHOICES, default='students')
    order = models.PositiveIntegerField('Tartib raqami', default=0)
    show_on_home = models.BooleanField("Bosh sahifada ko'rsatish", default=True)

    class Meta:
        ordering = ['order', 'id']
        verbose_name = "Statistik ko'rsatkich"
        verbose_name_plural = "Statistik ko'rsatkichlar"

    def __str__(self) -> str:
        return f'{self.value}{self.suffix} — {self.label}'


class HistoryMilestone(LocalizedModelMixin, models.Model):
    """Fakultet tarixidagi muhim yillar va bosqichlar."""

    year = models.CharField('Yil', max_length=20)
    title = models.CharField('Bosqich sarlavhasi (UZ)', max_length=200)
    title_ru = models.CharField('Bosqich sarlavhasi (RU)', max_length=200, blank=True)
    title_en = models.CharField('Bosqich sarlavhasi (EN)', max_length=200, blank=True)
    description = models.TextField('Tavsif (UZ)')
    description_ru = models.TextField('Tavsif (RU)', blank=True)
    description_en = models.TextField('Tavsif (EN)', blank=True)
    order = models.PositiveIntegerField('Tartib raqami', default=0)

    class Meta:
        ordering = ['order', 'year']
        verbose_name = 'Tarixiy bosqich'
        verbose_name_plural = 'Tarixiy bosqichlar'

    def __str__(self) -> str:
        return f'{self.year} — {self.title}'


class DeanOfficeMember(LocalizedModelMixin, models.Model):
    """Dekanat tarkibi: dekan va dekan o'rinbosarlari."""

    full_name = models.CharField('F.I.Sh.', max_length=180)
    position = models.CharField('Lavozimi (UZ)', max_length=180)
    position_ru = models.CharField('Lavozimi (RU)', max_length=180, blank=True)
    position_en = models.CharField('Lavozimi (EN)', max_length=180, blank=True)
    academic_degree = models.CharField('Ilmiy darajasi va unvoni (UZ)', max_length=180)
    academic_degree_ru = models.CharField('Ilmiy darajasi (RU)', max_length=180, blank=True)
    academic_degree_en = models.CharField('Ilmiy darajasi (EN)', max_length=180, blank=True)
    photo = models.ImageField(
        'Surati',
        upload_to='dean_office/',
        validators=IMAGE_VALIDATORS,
        blank=True,
        null=True,
    )
    reception_hours = models.CharField('Qabul kunlari va soatlari (UZ)', max_length=180)
    reception_hours_ru = models.CharField('Qabul kunlari (RU)', max_length=180, blank=True)
    reception_hours_en = models.CharField('Qabul kunlari (EN)', max_length=180, blank=True)
    room_number = models.CharField('Xona raqami', max_length=80)
    phone = models.CharField('Telefon raqami', max_length=64)
    email = models.EmailField('Elektron pochta', blank=True)
    order = models.PositiveIntegerField('Tartib raqami', default=0)
    is_active = models.BooleanField('Faol', default=True)

    class Meta:
        ordering = ['order', 'id']
        verbose_name = "Dekanat a'zosi"
        verbose_name_plural = 'Dekanat tarkibi'

    def __str__(self) -> str:
        return f'{self.full_name} — {self.position}'


class FacultyCouncilMember(LocalizedModelMixin, models.Model):
    """Fakultet kengashi a'zolari."""

    full_name = models.CharField('F.I.Sh.', max_length=180)
    main_position = models.CharField('Asosiy lavozimi va ilmiy darajasi (UZ)', max_length=255)
    main_position_ru = models.CharField('Asosiy lavozimi (RU)', max_length=255, blank=True)
    main_position_en = models.CharField('Asosiy lavozimi (EN)', max_length=255, blank=True)
    council_role = models.CharField('Kengashdagi vazifasi (UZ)', max_length=160)
    council_role_ru = models.CharField('Kengashdagi vazifasi (RU)', max_length=160, blank=True)
    council_role_en = models.CharField('Kengashdagi vazifasi (EN)', max_length=160, blank=True)
    order = models.PositiveIntegerField('Tartib raqami', default=0)
    is_active = models.BooleanField('Faol', default=True)

    class Meta:
        ordering = ['order', 'full_name']
        verbose_name = "Fakultet kengashi a'zosi"
        verbose_name_plural = 'Fakultet kengashi'

    def __str__(self) -> str:
        return f'{self.full_name} ({self.council_role})'


class Department(LocalizedModelMixin, models.Model):
    """Fakultet tarkibidagi kafedralar."""

    name = models.CharField('Kafedra nomi (UZ)', max_length=200)
    name_ru = models.CharField('Kafedra nomi (RU)', max_length=200, blank=True)
    name_en = models.CharField('Kafedra nomi (EN)', max_length=200, blank=True)
    slug = models.SlugField('URL manzil (slug)', max_length=220, unique=True, blank=True)
    code = models.CharField('Kafedra kodi', max_length=24, blank=True)
    short_description = models.TextField('Qisqa tavsif (UZ)')
    short_description_ru = models.TextField('Qisqa tavsif (RU)', blank=True)
    short_description_en = models.TextField('Qisqa tavsif (EN)', blank=True)
    description = models.TextField("To'liq ma'lumot (UZ)")
    description_ru = models.TextField("To'liq ma'lumot (RU)", blank=True)
    description_en = models.TextField("To'liq ma'lumot (EN)", blank=True)
    research_areas = models.TextField(
        "Ilmiy-tadqiqot yo'nalishlari (UZ)",
        blank=True,
        help_text="Har bir yo'nalishni yangi qatordan yozing.",
    )
    research_areas_ru = models.TextField("Ilmiy yo'nalishlar (RU)", blank=True)
    research_areas_en = models.TextField("Ilmiy yo'nalishlar (EN)", blank=True)

    head_name = models.CharField('Kafedra mudiri F.I.Sh.', max_length=160)
    head_photo = models.ImageField(
        'Mudir surati',
        upload_to='departments/heads/',
        validators=IMAGE_VALIDATORS,
        blank=True,
        null=True,
    )
    head_degree = models.CharField('Ilmiy darajasi va unvoni (UZ)', max_length=160)
    head_degree_ru = models.CharField('Ilmiy darajasi (RU)', max_length=160, blank=True)
    head_degree_en = models.CharField('Ilmiy darajasi (EN)', max_length=160, blank=True)
    head_reception_hours = models.CharField('Mudir qabul vaqti (UZ)', max_length=160, blank=True)
    head_reception_hours_ru = models.CharField('Mudir qabul vaqti (RU)', max_length=160, blank=True)
    head_reception_hours_en = models.CharField('Mudir qabul vaqti (EN)', max_length=160, blank=True)
    phone = models.CharField('Kafedra telefoni', max_length=64, blank=True)
    email = models.EmailField('Kafedra elektron pochtasi', blank=True)
    room_number = models.CharField('Xona / Bino', max_length=80, blank=True)
    established_year = models.PositiveIntegerField('Tashkil etilgan yil', default=2010)
    cover_image = models.ImageField(
        'Kafedra rasmi',
        upload_to='departments/',
        validators=IMAGE_VALIDATORS,
        blank=True,
        null=True,
    )
    order = models.PositiveIntegerField('Tartib raqami', default=0)
    is_active = models.BooleanField('Faol', default=True)

    class Meta:
        ordering = ['order', 'name']
        verbose_name = 'Kafedra'
        verbose_name_plural = 'Kafedralar'

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.name)
        super().save(*args, **kwargs)

    def get_absolute_url(self):
        return reverse('portal:department_detail', kwargs={'slug': self.slug})

    def get_research_list(self, lang=None):
        text = self.get_localized('research_areas', lang)
        return [line.strip() for line in text.splitlines() if line.strip()]

    def __str__(self) -> str:
        return self.name


class Teacher(LocalizedModelMixin, models.Model):
    """Kafedra professor-o'qituvchilari."""

    POSITION_CHOICES = [
        ('professor', 'Professor'),
        ('docent', 'Dotsent'),
        ('senior_lecturer', "Katta o'qituvchi"),
        ('assistant', 'Assistent'),
    ]

    department = models.ForeignKey(
        Department,
        on_delete=models.CASCADE,
        related_name='teachers',
        verbose_name='Kafedra',
    )
    full_name = models.CharField('F.I.Sh.', max_length=180)
    photo = models.ImageField(
        'Surati',
        upload_to='teachers/',
        validators=IMAGE_VALIDATORS,
        blank=True,
        null=True,
    )
    position = models.CharField('Lavozimi', max_length=32, choices=POSITION_CHOICES, default='docent')
    academic_degree = models.CharField('Ilmiy darajasi va unvoni (UZ)', max_length=180)
    academic_degree_ru = models.CharField('Ilmiy darajasi (RU)', max_length=180, blank=True)
    academic_degree_en = models.CharField('Ilmiy darajasi (EN)', max_length=180, blank=True)
    google_scholar_url = models.URLField('Google Scholar havolasi', blank=True)
    scopus_url = models.URLField('Scopus havolasi', blank=True)
    order = models.PositiveIntegerField('Tartib raqami', default=0)
    is_active = models.BooleanField('Faol', default=True)

    class Meta:
        ordering = ['order', 'full_name']
        verbose_name = "Kafedra o'qituvchisi"
        verbose_name_plural = "Kafedra o'qituvchilari"

    def __str__(self) -> str:
        return f'{self.full_name} ({self.get_position_display()})'


class Subject(LocalizedModelMixin, models.Model):
    """Kafedraga biriktirilgan o'quv fanlari."""

    DEGREE_CHOICES = [
        ('bachelor', 'Bakalavriat'),
        ('master', 'Magistratura'),
    ]

    department = models.ForeignKey(
        Department,
        on_delete=models.CASCADE,
        related_name='subjects',
        verbose_name='Kafedra',
    )
    name = models.CharField('Fan nomi (UZ)', max_length=220)
    name_ru = models.CharField('Fan nomi (RU)', max_length=220, blank=True)
    name_en = models.CharField('Fan nomi (EN)', max_length=220, blank=True)
    degree_level = models.CharField("Ta'lim bosqichi", max_length=24, choices=DEGREE_CHOICES, default='bachelor')
    semester = models.CharField('Semestr', max_length=64, help_text='Masalan: 3-semestr')
    credits = models.PositiveSmallIntegerField('Kredit (ECTS)', default=4)
    order = models.PositiveIntegerField('Tartib raqami', default=0)
    is_active = models.BooleanField('Faol', default=True)

    class Meta:
        ordering = ['degree_level', 'order', 'semester', 'name']
        verbose_name = 'Kafedra fani'
        verbose_name_plural = 'Kafedra fanlari'

    def __str__(self) -> str:
        return f'{self.name} ({self.get_degree_level_display()}, {self.semester})'


class FacultyMember(LocalizedModelMixin, models.Model):
    """Dekanat rahbariyati va kafedra professor-o'qituvchilari."""

    ROLE_CHOICES = [
        ('leadership', 'Dekanat rahbariyati'),
        ('head', 'Kafedra mudiri'),
        ('professor', 'Professor'),
        ('docent', 'Dotsent'),
        ('senior_lecturer', "Katta o'qituvchi"),
        ('assistant', 'Assistent'),
    ]

    full_name = models.CharField('F.I.Sh.', max_length=180)
    slug = models.SlugField('URL manzil (slug)', max_length=200, unique=True, blank=True)
    role_type = models.CharField('Lavozim toifasi', max_length=32, choices=ROLE_CHOICES, default='docent')
    position = models.CharField('Lavozimi (UZ)', max_length=180)
    position_ru = models.CharField('Lavozimi (RU)', max_length=180, blank=True)
    position_en = models.CharField('Lavozimi (EN)', max_length=180, blank=True)
    academic_degree = models.CharField('Ilmiy darajasi va unvoni (UZ)', max_length=200)
    academic_degree_ru = models.CharField('Ilmiy darajasi (RU)', max_length=200, blank=True)
    academic_degree_en = models.CharField('Ilmiy darajasi (EN)', max_length=200, blank=True)

    department = models.ForeignKey(
        Department,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='members',
        verbose_name='Kafedra',
    )
    photo = models.ImageField(
        'Surati',
        upload_to='staff/',
        validators=IMAGE_VALIDATORS,
        blank=True,
        null=True,
    )
    bio = models.TextField('Qisqacha tarjimai hol va faoliyati (UZ)', blank=True)
    bio_ru = models.TextField('Tarjimai hol (RU)', blank=True)
    bio_en = models.TextField('Tarjimai hol (EN)', blank=True)
    research_interests = models.CharField('Ilmiy qiziqishlari (UZ)', max_length=255, blank=True)
    research_interests_ru = models.CharField('Ilmiy qiziqishlari (RU)', max_length=255, blank=True)
    research_interests_en = models.CharField('Ilmiy qiziqishlari (EN)', max_length=255, blank=True)

    reception_hours = models.CharField('Qabul kunlari va soatlari (UZ)', max_length=160, blank=True)
    reception_hours_ru = models.CharField('Qabul kunlari (RU)', max_length=160, blank=True)
    reception_hours_en = models.CharField('Qabul kunlari (EN)', max_length=160, blank=True)
    email = models.EmailField('Elektron pochta', blank=True)
    phone = models.CharField('Telefon raqami', max_length=64, blank=True)
    orcid_url = models.URLField('ORCID profili', blank=True)
    scholar_url = models.URLField('Google Scholar profili', blank=True)
    syllabus_or_cv = models.FileField(
        'Rezyume / CV (PDF)',
        upload_to='documents/staff/',
        validators=PDF_VALIDATORS,
        blank=True,
        null=True,
    )
    is_leadership = models.BooleanField("Dekanat tarkibida ko'rsatish", default=False)
    order = models.PositiveIntegerField('Tartib raqami', default=0)
    is_active = models.BooleanField('Faol', default=True)

    class Meta:
        ordering = ['order', 'full_name']
        verbose_name = "Professor-o'qituvchi"
        verbose_name_plural = "Professor-o'qituvchilar"

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.full_name)
        super().save(*args, **kwargs)

    def __str__(self) -> str:
        return f'{self.full_name} ({self.position})'


class AcademicProgram(LocalizedModelMixin, models.Model):
    """Bakalavriat, magistratura va doktorantura ta'lim yo'nalishlari."""

    DEGREE_CHOICES = [
        ('bachelor', 'Bakalavriat'),
        ('master', 'Magistratura'),
        ('phd', 'Doktorantura (PhD)'),
    ]
    MODE_CHOICES = [
        ('full_time', 'Kunduzgi'),
        ('part_time', 'Sirtqi'),
        ('evening', 'Kechki'),
    ]

    code = models.CharField("Yo'nalish shifri", max_length=32, help_text='Masalan: 60610100')
    name = models.CharField("Yo'nalish nomi (UZ)", max_length=220)
    name_ru = models.CharField("Yo'nalish nomi (RU)", max_length=220, blank=True)
    name_en = models.CharField("Yo'nalish nomi (EN)", max_length=220, blank=True)
    slug = models.SlugField('URL manzil (slug)', max_length=240, unique=True, blank=True)
    degree_level = models.CharField("Ta'lim bosqichi", max_length=24, choices=DEGREE_CHOICES, default='bachelor')
    study_mode = models.CharField("Ta'lim shakli", max_length=24, choices=MODE_CHOICES, default='full_time')
    duration_years = models.PositiveSmallIntegerField("O'qish muddati (yil)", default=4)
    language_of_instruction = models.CharField("O'qitish tili (UZ)", max_length=120, default="O'zbek / Ingliz")
    language_of_instruction_ru = models.CharField("O'qitish tili (RU)", max_length=120, blank=True)
    language_of_instruction_en = models.CharField("O'qitish tili (EN)", max_length=120, blank=True)
    quota_grant = models.PositiveIntegerField('Davlat granti kvotasi', default=15)
    quota_contract = models.PositiveIntegerField("To'lov-kontrakt kvotasi", default=60)

    department = models.ForeignKey(
        Department,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='programs',
        verbose_name="Mas'ul kafedra",
    )
    description = models.TextField("Yo'nalish tavsifi (UZ)")
    description_ru = models.TextField("Yo'nalish tavsifi (RU)", blank=True)
    description_en = models.TextField("Yo'nalish tavsifi (EN)", blank=True)
    qualification_requirements = models.TextField(
        'Malaka talablari (UZ)',
        blank=True,
        help_text="Bitiruvchiga qo'yiladigan malaka talablari matni.",
    )
    qualification_requirements_ru = models.TextField('Malaka talablari (RU)', blank=True)
    qualification_requirements_en = models.TextField('Malaka talablari (EN)', blank=True)
    career_prospects = models.TextField('Bitiruvchilar kasbiy faoliyati (UZ)', blank=True)
    career_prospects_ru = models.TextField('Kasbiy faoliyat (RU)', blank=True)
    career_prospects_en = models.TextField('Kasbiy faoliyat (EN)', blank=True)
    career_positions = models.TextField(
        'Bitiruvchilar ishlaydigan lavozimlar (UZ)',
        blank=True,
        help_text="Har bir lavozimni yangi qatordan yozing.",
    )
    career_positions_ru = models.TextField('Lavozimlar (RU)', blank=True)
    career_positions_en = models.TextField('Lavozimlar (EN)', blank=True)
    partner_organizations = models.TextField(
        'Hamkor tashkilotlar (UZ)',
        blank=True,
        help_text="Har bir tashkilotni yangi qatordan yozing.",
    )
    partner_organizations_ru = models.TextField('Hamkor tashkilotlar (RU)', blank=True)
    partner_organizations_en = models.TextField('Hamkor tashkilotlar (EN)', blank=True)
    curriculum_pdf = models.FileField(
        "O'quv rejasi (PDF)",
        upload_to='documents/curricula/',
        validators=PDF_VALIDATORS,
        blank=True,
        null=True,
    )
    order = models.PositiveIntegerField('Tartib raqami', default=0)
    is_active = models.BooleanField('Faol', default=True)

    class Meta:
        ordering = ['degree_level', 'order', 'code']
        verbose_name = "Ta'lim yo'nalishi"
        verbose_name_plural = "Ta'lim yo'nalishlari"

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(f'{self.code}-{self.name}')
        super().save(*args, **kwargs)

    @property
    def curriculum_size(self) -> str:
        return format_file_size(self.curriculum_pdf)

    def get_career_positions_list(self, lang=None):
        text = self.get_localized('career_positions', lang)
        return [line.strip() for line in text.splitlines() if line.strip()]

    def get_partner_organizations_list(self, lang=None):
        text = self.get_localized('partner_organizations', lang)
        return [line.strip() for line in text.splitlines() if line.strip()]

    def get_absolute_url(self):
        return reverse('portal:program_detail', kwargs={'slug': self.slug})

    def __str__(self) -> str:
        return f'{self.code} — {self.name}'


class CurriculumSubject(LocalizedModelMixin, models.Model):
    """Ta'lim yo'nalishi o'quv rejasidagi fan (semestr bo'yicha)."""

    program = models.ForeignKey(
        AcademicProgram,
        on_delete=models.CASCADE,
        related_name='curriculum_subjects',
        verbose_name="Ta'lim yo'nalishi",
    )
    semester = models.PositiveSmallIntegerField(
        'Semestr raqami',
        help_text='1 dan 8 gacha',
    )
    name = models.CharField('Fan nomi (UZ)', max_length=255)
    name_ru = models.CharField('Fan nomi (RU)', max_length=255, blank=True)
    name_en = models.CharField('Fan nomi (EN)', max_length=255, blank=True)
    credits = models.PositiveSmallIntegerField('Kredit (ECTS)', default=5)
    order = models.PositiveIntegerField('Tartib raqami', default=0)

    class Meta:
        ordering = ['semester', 'order', 'name']
        verbose_name = "O'quv reja fani"
        verbose_name_plural = "O'quv reja fanlari (Curriculum)"

    def __str__(self) -> str:
        return f'{self.program.code} | {self.semester}-semestr | {self.name}'


class AcademicDocument(LocalizedModelMixin, models.Model):
    """Dars jadvallari, fan sillabuslari va o'quv-me'yoriy PDF hujjatlar."""

    DOC_TYPE_CHOICES = [
        ('schedule', 'Dars jadvali'),
        ('syllabus', 'Fan sillabusi'),
        ('regulation', "O'quv-me'yoriy hujjat"),
        ('methodical', "Uslubiy qo'llanma"),
    ]

    title = models.CharField('Hujjat nomi (UZ)', max_length=255)
    title_ru = models.CharField('Hujjat nomi (RU)', max_length=255, blank=True)
    title_en = models.CharField('Hujjat nomi (EN)', max_length=255, blank=True)
    doc_type = models.CharField('Hujjat turi', max_length=24, choices=DOC_TYPE_CHOICES, default='schedule')
    semester = models.CharField("O'quv yili / Semestr (UZ)", max_length=120, default='2026–2027 o‘quv yili, kuzgi semestr')
    semester_ru = models.CharField('Semestr (RU)', max_length=120, blank=True)
    semester_en = models.CharField('Semestr (EN)', max_length=120, blank=True)
    course_year = models.CharField('Kurs / Bosqich', max_length=64, default='Barcha kurslar')
    department = models.ForeignKey(
        Department,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='documents',
        verbose_name='Kafedra',
    )
    program = models.ForeignKey(
        AcademicProgram,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='documents',
        verbose_name="Ta'lim yo'nalishi",
    )
    file = models.FileField(
        'PDF hujjat',
        upload_to='documents/academic/',
        validators=PDF_VALIDATORS,
    )
    description = models.TextField('Qisqa izoh (UZ)', blank=True)
    description_ru = models.TextField('Qisqa izoh (RU)', blank=True)
    description_en = models.TextField('Qisqa izoh (EN)', blank=True)
    published_at = models.DateField('E’lon qilingan sana', default=timezone.localdate)
    is_active = models.BooleanField('Faol', default=True)

    class Meta:
        ordering = ['-published_at', '-id']
        verbose_name = "O'quv hujjati (PDF)"
        verbose_name_plural = 'Dars jadvallari va Sillabuslar (PDF)'

    @property
    def file_size_label(self) -> str:
        return format_file_size(self.file)

    def __str__(self) -> str:
        return f'{self.title} ({self.get_doc_type_display()})'


class StudentLifeItem(LocalizedModelMixin, models.Model):
    """Talabalar hayoti: to'garaklar, stipendiyalar, yutuqlar va kampus imkoniyatlari."""

    CATEGORY_CHOICES = [
        ('club', "Ilmiy va ijodiy to'garaklar"),
        ('scholarship', 'Stipendiyalar va grantlar'),
        ('achievement', 'Talabalar yutuqlari'),
        ('campus', 'Talabalar turar joyi va kampus'),
    ]

    title = models.CharField('Sarlavha (UZ)', max_length=220)
    title_ru = models.CharField('Sarlavha (RU)', max_length=220, blank=True)
    title_en = models.CharField('Sarlavha (EN)', max_length=220, blank=True)
    slug = models.SlugField('URL manzil (slug)', max_length=240, unique=True, blank=True)
    category = models.CharField('Yo‘nalish toifasi', max_length=24, choices=CATEGORY_CHOICES, default='club')
    summary = models.TextField('Qisqa mazmuni (UZ)')
    summary_ru = models.TextField('Qisqa mazmuni (RU)', blank=True)
    summary_en = models.TextField('Qisqa mazmuni (EN)', blank=True)
    content = models.TextField("Batafsil ma'lumot (UZ)")
    content_ru = models.TextField("Batafsil ma'lumot (RU)", blank=True)
    content_en = models.TextField("Batafsil ma'lumot (EN)", blank=True)
    image = models.ImageField(
        'Rasm',
        upload_to='students/',
        validators=IMAGE_VALIDATORS,
        blank=True,
        null=True,
    )
    attachment_pdf = models.FileField(
        'Nizom / Dastur (PDF)',
        upload_to='documents/students/',
        validators=PDF_VALIDATORS,
        blank=True,
        null=True,
    )
    schedule_or_date = models.CharField('Mashg‘ulot vaqti / Sana (UZ)', max_length=140, blank=True)
    schedule_or_date_ru = models.CharField('Vaqt / Sana (RU)', max_length=140, blank=True)
    schedule_or_date_en = models.CharField('Vaqt / Sana (EN)', max_length=140, blank=True)
    coordinator = models.CharField('Mas’ul rahbar', max_length=160, blank=True)
    location = models.CharField("O'tkazilish joyi / Xona", max_length=140, blank=True)
    order = models.PositiveIntegerField('Tartib raqami', default=0)
    is_active = models.BooleanField('Faol', default=True)

    class Meta:
        ordering = ['order', '-id']
        verbose_name = 'Talabalar hayoti elementi'
        verbose_name_plural = 'Talabalar hayoti'

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.title)
        super().save(*args, **kwargs)

    def __str__(self) -> str:
        return self.title


class ClassSchedule(models.Model):
    """Talabalar uchun kurs va guruhlar kesimida dars jadvallari (PDF)."""

    COURSE_CHOICES = [
        (1, '1-kurs'),
        (2, '2-kurs'),
        (3, '3-kurs'),
        (4, '4-kurs'),
    ]
    STUDY_MODE_CHOICES = [
        ('full_time', 'Kunduzgi'),
        ('part_time', 'Sirtqi'),
        ('evening', 'Kechki'),
    ]

    course_year = models.PositiveSmallIntegerField('Kurs', choices=COURSE_CHOICES, default=1)
    study_mode = models.CharField("Ta'lim shakli", max_length=20, choices=STUDY_MODE_CHOICES, default='full_time')
    group_name = models.CharField('Guruh nomi', max_length=80)
    schedule_pdf = models.FileField(
        'Dars jadvali (PDF)',
        upload_to='documents/schedules/',
        validators=PDF_VALIDATORS,
    )
    updated_at = models.DateTimeField('Yangilangan sana', auto_now=True)
    is_active = models.BooleanField('Faol', default=True)

    class Meta:
        ordering = ['course_year', 'group_name', 'id']
        verbose_name = 'Dars jadvali'
        verbose_name_plural = 'Dars jadvallari'

    @property
    def file_size_label(self) -> str:
        return format_file_size(self.schedule_pdf)

    def __str__(self) -> str:
        return f'{self.group_name} ({self.get_course_year_display()}, {self.get_study_mode_display()})'


class ExamSchedule(LocalizedModelMixin, models.Model):
    """Oraliq va yakuniy nazorat imtihon grafiklari."""

    EXAM_TYPE_CHOICES = [
        ('midterm', 'Oraliq'),
        ('final', 'Yakuniy'),
    ]

    group_name = models.CharField('Guruh nomi', max_length=80)
    subject_name = models.CharField('Fan nomi (UZ)', max_length=200)
    subject_name_ru = models.CharField('Fan nomi (RU)', max_length=200, blank=True)
    subject_name_en = models.CharField('Fan nomi (EN)', max_length=200, blank=True)
    exam_type = models.CharField('Nazorat turi', max_length=20, choices=EXAM_TYPE_CHOICES, default='final')
    exam_date = models.DateField('Imtihon sanasi')
    exam_time = models.TimeField('Imtihon vaqti')
    room_number = models.CharField('Xona raqami', max_length=60)
    examiner = models.CharField('Imtihon oluvchi', max_length=180)
    is_active = models.BooleanField('Faol', default=True)

    class Meta:
        ordering = ['exam_date', 'exam_time', 'group_name', 'id']
        verbose_name = 'Imtihon grafigi'
        verbose_name_plural = 'Imtihon grafiklari'

    def __str__(self) -> str:
        return f'{self.group_name} — {self.subject_name} ({self.get_exam_type_display()})'


class Tutor(models.Model):
    """Akademik guruhlarga biriktirilgan tyutorlar ro'yxati."""

    full_name = models.CharField('F.I.Sh.', max_length=180)
    photo = models.ImageField(
        'Surati',
        upload_to='students/tutors/',
        validators=IMAGE_VALIDATORS,
        blank=True,
        null=True,
    )
    assigned_groups = models.CharField('Biriktirilgan guruhlar', max_length=255)
    phone = models.CharField('Telefon raqami', max_length=64)
    telegram_username = models.CharField(
        'Telegram username',
        max_length=100,
        help_text='Masalan: @tyutor_username yoki tyutor_username',
    )
    order = models.PositiveIntegerField('Tartib raqami', default=0)
    is_active = models.BooleanField('Faol', default=True)

    class Meta:
        ordering = ['order', 'full_name']
        verbose_name = 'Tyutor'
        verbose_name_plural = 'Tyutorlar'

    @property
    def clean_telegram_username(self) -> str:
        return self.telegram_username.strip().lstrip('@')

    @property
    def telegram_url(self) -> str:
        username = self.clean_telegram_username
        return f'https://t.me/{username}' if username else ''

    def __str__(self) -> str:
        return f'{self.full_name} ({self.assigned_groups})'


class TalentedStudent(LocalizedModelMixin, models.Model):
    """Nomdor stipendiatlar va olimpiada g'oliblari galereyasi."""

    COURSE_CHOICES = [
        (1, '1-kurs'),
        (2, '2-kurs'),
        (3, '3-kurs'),
        (4, '4-kurs'),
    ]
    ACHIEVEMENT_CHOICES = [
        ('president', 'Prezident stipendiyasi'),
        ('named', 'Nomdor stipendiya'),
        ('olympiad', "Olimpiada g'olibi"),
    ]

    full_name = models.CharField('F.I.Sh.', max_length=180)
    photo = models.ImageField(
        'Surati',
        upload_to='students/talented/',
        validators=IMAGE_VALIDATORS,
        blank=True,
        null=True,
    )
    course_year = models.PositiveSmallIntegerField('Kursi', choices=COURSE_CHOICES, default=3)
    achievement_type = models.CharField('Yutuq turi', max_length=32, choices=ACHIEVEMENT_CHOICES, default='named')
    achievement_description = models.TextField('Yutuq tavsifi (UZ)')
    achievement_description_ru = models.TextField('Yutuq tavsifi (RU)', blank=True)
    achievement_description_en = models.TextField('Yutuq tavsifi (EN)', blank=True)
    order = models.PositiveIntegerField('Tartib raqami', default=0)
    is_active = models.BooleanField('Faol', default=True)

    class Meta:
        ordering = ['order', '-course_year', 'full_name']
        verbose_name = 'Iqtidorli talaba'
        verbose_name_plural = 'Nomdor stipendiatlar'

    def __str__(self) -> str:
        return f'{self.full_name} — {self.get_achievement_type_display()}'


class StudentSociety(LocalizedModelMixin, models.Model):
    """TIJ (Talabalar ilmiy jamiyati) haqida ma'lumot va sardor aloqasi."""

    title = models.CharField('Sarlavha (UZ)', max_length=220, default='Talabalar ilmiy jamiyati (TIJ)')
    title_ru = models.CharField('Sarlavha (RU)', max_length=220, blank=True)
    title_en = models.CharField('Sarlavha (EN)', max_length=220, blank=True)
    description = models.TextField('TIJ faoliyati haqida (UZ)')
    description_ru = models.TextField('TIJ faoliyati haqida (RU)', blank=True)
    description_en = models.TextField('TIJ faoliyati haqida (EN)', blank=True)
    leader_name = models.CharField('Sardor F.I.Sh.', max_length=180)
    leader_photo = models.ImageField(
        'Sardor surati',
        upload_to='students/society/',
        validators=IMAGE_VALIDATORS,
        blank=True,
        null=True,
    )
    phone = models.CharField('Telefon raqami', max_length=64)
    telegram_url = models.URLField('Telegram havolasi')
    is_active = models.BooleanField('Faol', default=True)
    updated_at = models.DateTimeField('Yangilangan sana', auto_now=True)

    class Meta:
        ordering = ['-updated_at']
        verbose_name = 'Talabalar ilmiy jamiyati (TIJ)'
        verbose_name_plural = 'Talabalar ilmiy jamiyati (TIJ)'

    def __str__(self) -> str:
        return f'{self.title} — {self.leader_name}'


class Conference(LocalizedModelMixin, models.Model):
    """Ilmiy-amaliy konferensiyalar va axborot xatlari."""

    STATUS_CHOICES = [
        ('open', 'Qabul ochiq'),
        ('closed', 'Yakunlangan'),
    ]

    title = models.CharField('Konferensiya nomi (UZ)', max_length=255)
    title_ru = models.CharField('Konferensiya nomi (RU)', max_length=255, blank=True)
    title_en = models.CharField('Konferensiya nomi (EN)', max_length=255, blank=True)
    event_date = models.DateField("O'tkazilish sanasi")
    submission_deadline = models.DateField('Maqola topshirish oxirgi muddati')
    status = models.CharField('Holati', max_length=16, choices=STATUS_CHOICES, default='open')
    info_letter_pdf = models.FileField(
        'Axborot xati (PDF)',
        upload_to='documents/science/conferences/',
        validators=PDF_VALIDATORS,
        blank=True,
        null=True,
    )
    is_active = models.BooleanField('Faol', default=True)

    class Meta:
        ordering = ['-event_date', '-id']
        verbose_name = 'Konferensiya'
        verbose_name_plural = 'Konferensiyalar'

    @property
    def file_size_label(self) -> str:
        return format_file_size(self.info_letter_pdf)

    def __str__(self) -> str:
        return f'{self.title} ({self.get_status_display()})'


class ScientificClub(LocalizedModelMixin, models.Model):
    """Talabalar va yosh olimlar ilmiy to'garaklari."""

    name = models.CharField("To'garak nomi (UZ)", max_length=220)
    name_ru = models.CharField("To'garak nomi (RU)", max_length=220, blank=True)
    name_en = models.CharField("To'garak nomi (EN)", max_length=220, blank=True)
    department = models.ForeignKey(
        Department,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='scientific_clubs',
        verbose_name='Kafedra',
    )
    supervisor = models.CharField('Ilmiy rahbari', max_length=180)
    schedule_time = models.CharField("O'tkazilish kuni va vaqti (UZ)", max_length=140)
    schedule_time_ru = models.CharField("O'tkazilish kuni va vaqti (RU)", max_length=140, blank=True)
    schedule_time_en = models.CharField("O'tkazilish kuni va vaqti (EN)", max_length=140, blank=True)
    room_number = models.CharField('Auditoriya', max_length=60)
    is_active = models.BooleanField('Faol', default=True)

    class Meta:
        ordering = ['name']
        verbose_name = "Ilmiy to'garak"
        verbose_name_plural = "Ilmiy to'garaklar"

    def __str__(self) -> str:
        return f'{self.name} — {self.supervisor}'


class ResearchProject(LocalizedModelMixin, models.Model):
    """Davlat grantlari va xo'jalik shartnomalari asosidagi tadqiqot loyihalari."""

    PROJECT_TYPE_CHOICES = [
        ('state_grant', 'Davlat granti'),
        ('economic_contract', "Xo'jalik shartnomasi"),
    ]

    title = models.CharField('Loyiha nomi (UZ)', max_length=255)
    title_ru = models.CharField('Loyiha nomi (RU)', max_length=255, blank=True)
    title_en = models.CharField('Loyiha nomi (EN)', max_length=255, blank=True)
    project_type = models.CharField('Loyiha turi', max_length=24, choices=PROJECT_TYPE_CHOICES, default='state_grant')
    leader = models.CharField('Loyiha rahbari', max_length=180)
    years = models.CharField('Bajarilish yillari', max_length=64, help_text='Masalan: 2024–2026')
    abstract = models.TextField('Qisqa annotatsiya (UZ)')
    abstract_ru = models.TextField('Qisqa annotatsiya (RU)', blank=True)
    abstract_en = models.TextField('Qisqa annotatsiya (EN)', blank=True)
    is_active = models.BooleanField('Faol', default=True)

    class Meta:
        ordering = ['-years', 'title']
        verbose_name = 'Tadqiqot loyihasi'
        verbose_name_plural = 'Tadqiqot loyihalari'

    def __str__(self) -> str:
        return f'{self.title} ({self.get_project_type_display()})'


class Publication(LocalizedModelMixin, models.Model):
    """Darsliklar, o'quv qo'llanmalar va monografiyalar arxivi."""

    PUB_TYPE_CHOICES = [
        ('textbook', 'Darslik'),
        ('study_guide', "O'quv qo'llanma"),
        ('monograph', 'Monografiya'),
    ]

    title = models.CharField('Kitob nomi (UZ)', max_length=255)
    title_ru = models.CharField('Kitob nomi (RU)', max_length=255, blank=True)
    title_en = models.CharField('Kitob nomi (EN)', max_length=255, blank=True)
    pub_type = models.CharField('Nashr turi', max_length=24, choices=PUB_TYPE_CHOICES, default='textbook')
    authors = models.CharField('Mualliflari', max_length=255)
    department = models.ForeignKey(
        Department,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='publications',
        verbose_name='Kafedra',
    )
    publish_year = models.PositiveSmallIntegerField('Nashr yili', default=2025)
    isbn = models.CharField('ISBN', max_length=64, blank=True)
    cover_image = models.ImageField(
        'Muqova rasmi',
        upload_to='science/publications/',
        validators=IMAGE_VALIDATORS,
        blank=True,
        null=True,
    )
    file_pdf = models.FileField(
        'Elektron fayli (PDF)',
        upload_to='documents/science/publications/',
        validators=PDF_VALIDATORS,
        blank=True,
        null=True,
    )
    is_active = models.BooleanField('Faol', default=True)

    class Meta:
        ordering = ['-publish_year', 'title']
        verbose_name = 'Nashr / Darslik'
        verbose_name_plural = "Darslik va o'quv qo'llanmalar"

    @property
    def file_size_label(self) -> str:
        return format_file_size(self.file_pdf)

    def __str__(self) -> str:
        return f'{self.title} ({self.publish_year})'


class ScientificActivity(LocalizedModelMixin, models.Model):
    """Ilmiy faoliyat: grant loyihalari, konferensiyalar, nashrlar va laboratoriyalar."""

    TYPE_CHOICES = [
        ('project', 'Ilmiy loyiha / Grant'),
        ('conference', 'Ilmiy konferensiya'),
        ('publication', 'Ilmiy maqola / Monografiya'),
        ('lab', 'Ilmiy-tadqiqot laboratoriyasi'),
    ]

    title = models.CharField('Nomi / Sarlavhasi (UZ)', max_length=255)
    title_ru = models.CharField('Sarlavhasi (RU)', max_length=255, blank=True)
    title_en = models.CharField('Sarlavhasi (EN)', max_length=255, blank=True)
    slug = models.SlugField('URL manzil (slug)', max_length=260, unique=True, blank=True)
    activity_type = models.CharField('Faoliyat turi', max_length=24, choices=TYPE_CHOICES, default='project')
    department = models.ForeignKey(
        Department,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='scientific_activities',
        verbose_name='Kafedra',
    )
    lead_researcher = models.CharField('Ilmiy rahbar / Mualliflar', max_length=220)
    year = models.CharField('Yil / Davr', max_length=32, default='2026')
    grant_code = models.CharField('Loyiha shifri / ISSN / DOI', max_length=120, blank=True)
    journal_or_venue = models.CharField('Jurnal / Konferensiya joyi (UZ)', max_length=220, blank=True)
    journal_or_venue_ru = models.CharField('Jurnal / Joyi (RU)', max_length=220, blank=True)
    journal_or_venue_en = models.CharField('Jurnal / Joyi (EN)', max_length=220, blank=True)
    summary = models.TextField('Qisqa annotatsiya (UZ)')
    summary_ru = models.TextField('Annotatsiya (RU)', blank=True)
    summary_en = models.TextField('Annotatsiya (EN)', blank=True)
    content = models.TextField("Batafsil ma'lumot (UZ)", blank=True)
    content_ru = models.TextField("Batafsil ma'lumot (RU)", blank=True)
    content_en = models.TextField("Batafsil ma'lumot (EN)", blank=True)
    image = models.ImageField(
        'Rasm',
        upload_to='science/',
        validators=IMAGE_VALIDATORS,
        blank=True,
        null=True,
    )
    document_pdf = models.FileField(
        'To‘plam / Hisobot / Maqola (PDF)',
        upload_to='documents/science/',
        validators=PDF_VALIDATORS,
        blank=True,
        null=True,
    )
    external_url = models.URLField('Tashqi ilmiy havola (DOI / Scopus)', blank=True)
    published_date = models.DateField('Sana', default=timezone.localdate)
    is_featured = models.BooleanField('Muhim ilmiy ish', default=False)
    is_active = models.BooleanField('Faol', default=True)

    class Meta:
        ordering = ['-published_date', '-id']
        verbose_name = 'Ilmiy faoliyat'
        verbose_name_plural = 'Ilmiy faoliyat'

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.title)[:240]
        super().save(*args, **kwargs)

    @property
    def pdf_size(self) -> str:
        return format_file_size(self.document_pdf)

    def __str__(self) -> str:
        return f'{self.title} ({self.get_activity_type_display()})'


class NewsCategory(LocalizedModelMixin, models.Model):
    """Yangiliklar va e'lonlar ruknlari."""

    name = models.CharField('Rukn nomi (UZ)', max_length=120)
    name_ru = models.CharField('Rukn nomi (RU)', max_length=120, blank=True)
    name_en = models.CharField('Rukn nomi (EN)', max_length=120, blank=True)
    slug = models.SlugField('URL manzil (slug)', max_length=140, unique=True, blank=True)
    order = models.PositiveIntegerField('Tartib raqami', default=0)

    class Meta:
        ordering = ['order', 'name']
        verbose_name = 'Yangilik rukni'
        verbose_name_plural = 'Yangilik ruknlari'

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.name)
        super().save(*args, **kwargs)

    def __str__(self) -> str:
        return self.name


class NewsArticle(LocalizedModelMixin, models.Model):
    """Fakultet yangiliklari va rasmiy e'lonlar."""

    title = models.CharField('Sarlavha (UZ)', max_length=255)
    title_ru = models.CharField('Sarlavha (RU)', max_length=255, blank=True)
    title_en = models.CharField('Sarlavha (EN)', max_length=255, blank=True)
    slug = models.SlugField('URL manzil (slug)', max_length=260, unique=True, blank=True)
    category = models.ForeignKey(
        NewsCategory,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='articles',
        verbose_name='Rukn',
    )
    summary = models.TextField('Qisqa mazmuni (UZ)')
    summary_ru = models.TextField('Qisqa mazmuni (RU)', blank=True)
    summary_en = models.TextField('Qisqa mazmuni (EN)', blank=True)
    content = models.TextField('Maqola matni (UZ)')
    content_ru = models.TextField('Maqola matni (RU)', blank=True)
    content_en = models.TextField('Maqola matni (EN)', blank=True)
    image = models.ImageField(
        'Asosiy rasm',
        upload_to='news/',
        validators=IMAGE_VALIDATORS,
        blank=True,
        null=True,
    )
    attachment_pdf = models.FileField(
        'Ilova hujjat (PDF)',
        upload_to='documents/news/',
        validators=PDF_VALIDATORS,
        blank=True,
        null=True,
    )
    published_at = models.DateTimeField('Chop etilgan sana', default=timezone.now)
    views_count = models.PositiveIntegerField("Ko'rishlar soni", default=0)
    is_featured = models.BooleanField('Asosiy yangilik', default=False)
    is_announcement = models.BooleanField("E'lon sifatida belgilash", default=False)
    is_urgent = models.BooleanField("Tezkor o'quv e'loni", default=False)
    is_published = models.BooleanField('Chop etilgan', default=True)

    class Meta:
        ordering = ['-published_at', '-id']
        verbose_name = 'Yangilik / E’lon'
        verbose_name_plural = 'Yangiliklar va E’lonlar'

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.title)[:240]
        super().save(*args, **kwargs)

    def get_absolute_url(self):
        return reverse('portal:news_detail', kwargs={'slug': self.slug})

    @property
    def pdf_size(self) -> str:
        return format_file_size(self.attachment_pdf)

    def __str__(self) -> str:
        return self.title


class ContactMessage(models.Model):
    """Aloqa sahifasidan yuborilgan murojaatlar."""

    full_name = models.CharField('F.I.Sh.', max_length=160)
    email = models.EmailField('Elektron pochta')
    phone = models.CharField('Telefon raqami', max_length=64, blank=True)
    subject = models.CharField('Murojaat mavzusi', max_length=220)
    message = models.TextField('Murojaat matni')
    created_at = models.DateTimeField('Yuborilgan vaqt', auto_now_add=True)
    is_resolved = models.BooleanField("Ko'rib chiqildi", default=False)
    admin_note = models.TextField('Mas’ul xodim izohi', blank=True)

    class Meta:
        ordering = ['-created_at']
        verbose_name = 'Eski aloqa murojaati'
        verbose_name_plural = 'Eski aloqa murojaatlari'

    def __str__(self) -> str:
        return f'{self.full_name} — {self.subject}'


class ContactInfo(LocalizedModelMixin, models.Model):
    """Aloqa sahifasi uchun manzil, transport, telefonlar, Telegram va xarita sozlamalari."""

    building_address = models.CharField("O'quv binosi manzili (UZ)", max_length=255)
    building_address_ru = models.CharField("O'quv binosi manzili (RU)", max_length=255, blank=True)
    building_address_en = models.CharField("O'quv binosi manzili (EN)", max_length=255, blank=True)
    landmark = models.CharField("Mo'ljal (UZ)", max_length=255, blank=True)
    landmark_ru = models.CharField("Mo'ljal (RU)", max_length=255, blank=True)
    landmark_en = models.CharField("Mo'ljal (EN)", max_length=255, blank=True)
    transport_info = models.CharField("Transport / Metro ma'lumoti (UZ)", max_length=255, blank=True)
    transport_info_ru = models.CharField("Transport / Metro ma'lumoti (RU)", max_length=255, blank=True)
    transport_info_en = models.CharField("Transport / Metro ma'lumoti (EN)", max_length=255, blank=True)
    dean_phones = models.CharField('Dekanat telefonlari', max_length=180)
    email = models.EmailField('Rasmiy email')
    working_hours = models.CharField('Ish vaqti (UZ)', max_length=180)
    working_hours_ru = models.CharField('Ish vaqti (RU)', max_length=180, blank=True)
    working_hours_en = models.CharField('Ish vaqti (EN)', max_length=180, blank=True)
    telegram_channel_url = models.URLField('Rasmiy Telegram kanal havolasi')
    telegram_bot_url = models.URLField('Telegram bot havolasi', blank=True)
    map_iframe = models.TextField(
        'Google/Yandex xarita iframe kodi',
        blank=True,
        help_text='Xarita <iframe> kodi yoki embed URL manzilini kiriting.',
    )
    is_active = models.BooleanField('Faol', default=True)
    updated_at = models.DateTimeField('Yangilangan sana', auto_now=True)

    class Meta:
        ordering = ['-updated_at']
        verbose_name = "Aloqa ma'lumoti"
        verbose_name_plural = "Aloqa ma'lumotlari"

    def __str__(self) -> str:
        return self.building_address


class StudentAppeal(models.Model):
    """Talabalar va fuqarolarning dekanatga onlayn murojaatlari."""

    TOPIC_CHOICES = [
        ('schedule', 'Dars jadvali'),
        ('scholarship_contract', 'Stipendiya va kontrakt'),
        ('academic_reference', "Akademik ma'lumotnoma"),
        ('dean_reception', 'Dekan qabuliga yozilish'),
        ('suggestion_complaint', 'Taklif va shikoyatlar'),
    ]
    STATUS_CHOICES = [
        ('new', 'Yangi'),
        ('in_review', "Ko'rib chiqilmoqda"),
        ('resolved', 'Hal qilindi'),
    ]

    full_name = models.CharField('F.I.Sh.', max_length=160)
    status_or_group = models.CharField('Maqomi / Guruhi', max_length=120)
    contact = models.CharField('Telefon yoki Telegram username', max_length=120)
    topic = models.CharField('Murojaat mavzusi', max_length=32, choices=TOPIC_CHOICES, default='schedule')
    message = models.TextField('Xabar matni')
    created_at = models.DateTimeField('Yaratilgan vaqti', auto_now_add=True)
    status = models.CharField('Holati', max_length=20, choices=STATUS_CHOICES, default='new')
    admin_note = models.TextField('Mas’ul xodim izohi', blank=True)

    class Meta:
        ordering = ['-created_at']
        verbose_name = 'Kelgan murojaat'
        verbose_name_plural = 'Kelgan murojaatlar'

    def __str__(self) -> str:
        return f'{self.full_name} — {self.get_topic_display()} ({self.get_status_display()})'
