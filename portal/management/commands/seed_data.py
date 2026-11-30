"""Fakultet portalini realistik o'zbekcha akademik ma'lumotlar, rasmlar va PDF fayllar bilan to'ldiruvchi seed-skript."""

from datetime import date, time, timedelta
from io import BytesIO

from django.core.files.base import ContentFile
from django.core.management.base import BaseCommand
from django.utils import timezone
from PIL import Image, ImageDraw, ImageFont

from portal.models import (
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
    FacultySettings,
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


def make_pdf_bytes(title: str, lines: list[str]) -> bytes:
    """Hech qanday tashqi kutubxonasiz haqiqiy va ochiladigan PDF fayl yaratadi."""
    safe_title = title.encode('ascii', 'replace').decode('ascii')
    text_commands = [
        'BT',
        '/F1 16 Tf',
        '50 760 Td',
        f'({safe_title}) Tj',
        '/F1 11 Tf',
        '0 -28 Td',
    ]
    for line in lines:
        safe_line = (
            line.replace('\\', '\\\\')
            .replace('(', '\\(')
            .replace(')', '\\)')
            .encode('ascii', 'replace')
            .decode('ascii')
        )
        text_commands.append(f'({safe_line}) Tj')
        text_commands.append('0 -18 Td')
    text_commands.append('ET')
    stream_data = '\n'.join(text_commands).encode('ascii')

    objects = [
        b'1 0 obj << /Type /Catalog /Pages 2 0 R >> endobj\n',
        b'2 0 obj << /Type /Pages /Kids [3 0 R] /Count 1 >> endobj\n',
        b'3 0 obj << /Type /Page /Parent 2 0 R /MediaBox [0 0 595 842] /Contents 4 0 R /Resources << /Font << /F1 5 0 R >> >> >> endobj\n',
        f'4 0 obj << /Length {len(stream_data)} >> stream\n'.encode('ascii') + stream_data + b'\nendstream\nendobj\n',
        b'5 0 obj << /Type /Font /Subtype /Type1 /BaseFont /Helvetica >> endobj\n',
    ]

    output = BytesIO()
    output.write(b'%PDF-1.4\n')
    offsets = []
    for obj in objects:
        offsets.append(output.tell())
        output.write(obj)
    xref_pos = output.tell()
    output.write(f'xref\n0 {len(objects) + 1}\n0000000000 65535 f \n'.encode('ascii'))
    for off in offsets:
        output.write(f'{off:010d} 00000 n \n'.encode('ascii'))
    output.write(
        f'trailer << /Size {len(objects) + 1} /Root 1 0 R >>\nstartxref\n{xref_pos}\n%%EOF\n'.encode('ascii')
    )
    return output.getvalue()


def make_banner_png(width: int, height: int, bg_hex: str, accent_hex: str, label: str) -> bytes:
    """Akademik uslubdagi PNG rasm generatsiya qiladi."""
    img = Image.new('RGB', (width, height), bg_hex)
    draw = ImageDraw.Draw(img)

    # Geometrik akademik naqshlar
    draw.rectangle([0, height - 14, width, height], fill=accent_hex)
    draw.ellipse([width - 260, -80, width + 100, 280], outline=accent_hex, width=4)
    draw.ellipse([width - 200, -30, width + 40, 210], outline='#1E406E', width=3)
    draw.rectangle([42, 42, 54, height - 48], fill=accent_hex)

    font = ImageFont.load_default(size=28)
    sub_font = ImageFont.load_default(size=16)
    draw.text((80, height // 2 - 28), label, fill='#FFFFFF', font=font)
    draw.text((80, height // 2 + 16), 'Rasmiy akademik axborot portali', fill='#CBD5E1', font=sub_font)

    buf = BytesIO()
    img.save(buf, format='PNG')
    return buf.getvalue()


def make_logo_png() -> bytes:
    """Fakultet logotipi (PNG)."""
    img = Image.new('RGBA', (240, 240), (15, 41, 66, 255))
    draw = ImageDraw.Draw(img)
    draw.rounded_rectangle([12, 12, 228, 228], radius=36, outline='#D97706', width=8)
    font = ImageFont.load_default(size=64)
    sub_font = ImageFont.load_default(size=22)
    draw.text((58, 68), 'DIF', fill='#FFFFFF', font=font)
    draw.text((64, 152), 'TATU', fill='#D97706', font=sub_font)
    buf = BytesIO()
    img.save(buf, format='PNG')
    return buf.getvalue()


def make_avatar_png(initials: str, bg_hex: str = '#0F2942') -> bytes:
    """Professor-o'qituvchilar uchun profil surati (PNG)."""
    img = Image.new('RGB', (360, 420), bg_hex)
    draw = ImageDraw.Draw(img)
    draw.ellipse([80, 60, 280, 260], fill='#163859', outline='#D97706', width=4)
    draw.rectangle([0, 408, 360, 420], fill='#D97706')
    font = ImageFont.load_default(size=72)
    draw.text((130, 122), initials, fill='#FFFFFF', font=font)
    buf = BytesIO()
    img.save(buf, format='PNG')
    return buf.getvalue()


class Command(BaseCommand):
    help = "Fakultet ma'lumotlar bazasini realistik o'zbekcha akademik namunalar bilan to'ldiradi."

    def add_arguments(self, parser):
        parser.add_argument(
            '--reset',
            action='store_true',
            help="Mavjud portal yozuvlarini tozalab, qaytadan yaratish.",
        )

    def handle(self, *args, **options):
        if options['reset']:
            NewsArticle.objects.all().delete()
            NewsCategory.objects.all().delete()
            ScientificActivity.objects.all().delete()
            StudentLifeItem.objects.all().delete()
            AcademicDocument.objects.all().delete()
            CurriculumSubject.objects.all().delete()
            AcademicProgram.objects.all().delete()
            FacultyMember.objects.all().delete()
            Department.objects.all().delete()
            HistoryMilestone.objects.all().delete()
            FacultyStat.objects.all().delete()
            FacultySettings.objects.all().delete()
            self.stdout.write(self.style.WARNING('Avvalgi yozuvlar tozalandi.'))

        # 1. Fakultet sozlamalari
        settings_obj, created = FacultySettings.objects.update_or_create(
            faculty_short_name='DIF',
            defaults={
                'university_name': 'Muhammad al-Xorazmiy nomidagi Toshkent axborot texnologiyalari universiteti',
                'university_name_ru': 'Ташкентский университет информационных технологий имени Мухаммада ал-Хорезми',
                'university_name_en': 'Tashkent University of Information Technologies named after Muhammad al-Khwarizmi',
                'university_url': 'https://tuit.uz',
                'faculty_name': 'Dasturiy injiniring fakulteti',
                'faculty_name_ru': 'Факультет программной инженерии',
                'faculty_name_en': 'Faculty of Software Engineering',
                'motto': "Ilm-fan, raqamli innovatsiyalar va sifatli muhandislik ta'limi!",
                'motto_ru': 'Наука, цифровые инновации и качественное инженерное образование!',
                'motto_en': 'Science, Digital Innovation, and Excellence in Engineering Education!',
                'students_count': 2480,
                'departments_count': 4,
                'scientific_potential_percent': 68,
                'teachers_count': 96,
                'hemis_label': 'HEMIS tizimi',
                'hemis_label_ru': 'Система HEMIS',
                'hemis_label_en': 'HEMIS Portal',
                'hemis_url': 'https://hemis.tuit.uz',
                'hero_badge': '2026–2027 o‘quv yili qabuli va akademik jarayonlar',
                'hero_badge_ru': '2026–2027 учебный год: прием и учебный процесс',
                'hero_badge_en': '2026–2027 Academic Year & Admissions',
                'hero_title': 'Zamonaviy dasturiy tizimlar va sun’iy intellekt mutaxassislari markazi',
                'hero_title_ru': 'Центр подготовки специалистов по программным системам и ИИ',
                'hero_title_en': 'Center for Software Systems and Artificial Intelligence Education',
                'hero_subtitle': (
                    'Fakultetimiz xalqaro ta’lim standartlari asosida raqobatbardosh dasturiy injiniring, '
                    'sun’iy intellekt va kiberxavfsizlik mutaxassislarini tayyorlaydi.'
                ),
                'hero_subtitle_ru': (
                    'Факультет готовит конкурентоспособных специалистов по программной инженерии, '
                    'искусственному интеллекту и кибербезопасности по международным стандартам.'
                ),
                'hero_subtitle_en': (
                    'Our faculty trains globally competitive engineers in software engineering, '
                    'artificial intelligence, and cybersecurity based on international academic standards.'
                ),
                'dean_welcome_title': 'Ilm-fan, innovatsiya va sifatli ta’lim uyg‘unligi',
                'dean_welcome_title_ru': 'Единство науки, инноваций и качественного образования',
                'dean_welcome_title_en': 'Synergy of Science, Innovation, and Quality Education',
                'dean_welcome_text': (
                    'Hurmatli talabalar, professor-o‘qituvchilar va abituriyentlar! Dasturiy injiniring fakulteti '
                    'bugungi kunda mamlakatimiz IT-sohasi uchun yetakchi kadrlar yetishtirib beruvchi asosiy '
                    'akademik maskanlardan biridir. Bizning maqsadimiz — nazariy bilimni real sanoat loyihalari '
                    'bilan uyg‘unlashtirishdir.'
                ),
                'dean_welcome_text_ru': (
                    'Уважаемые студенты, преподаватели и абитуриенты! Факультет программной инженерии '
                    'является одним из ведущих академических центров подготовки ИТ-кадров страны.'
                ),
                'dean_welcome_text_en': (
                    'Dear students, faculty members, and prospective applicants! The Faculty of Software Engineering '
                    'is dedicated to uniting foundational computer science with real-world industry research.'
                ),
                'dean_name': 'prof. Rustamov Baxtiyor Anvarovich',
                'dean_position': 'Fakultet dekani, texnika fanlari doktori (DSc)',
                'dean_position_ru': 'Декан факультета, доктор технических наук (DSc)',
                'dean_position_en': 'Dean of the Faculty, Doctor of Technical Sciences (DSc)',
                'about_mission': (
                    'Raqamli iqtisodiyot va dasturiy mahsulotlar bozori talablariga javob beradigan, '
                    'fundamental bilim va amaliy muhandislik ko‘nikmalariga ega yetuk mutaxassislarni tayyorlash.'
                ),
                'about_vision': (
                    '2030-yilga qadar Markaziy Osiyodagi yetakchi IT-ta’lim va ilmiy-tadqiqot markaziga aylanish, '
                    'xalqaro akkreditatsiyadan o‘tgan ta’lim dasturlarini kengaytirish.'
                ),
                'about_history': (
                    'Fakultet 2013-yilda axborot texnologiyalari yo‘nalishidagi kadrlar tayyorlashni '
                    'kuchaytirish maqsadida tashkil etilgan. O‘tgan davr mobaynida minglab bitiruvchilar '
                    'respublika va xorijiy IT-kompaniyalarda muvaffaqiyatli faoliyat yuritib kelmoqda.'
                ),
                'address': '100084, Toshkent shahri, Yunusobod tumani, Amir Temur shoh ko‘chasi, 108-uy, B-bino',
                'address_ru': '100084, г. Ташкент, Юнусабадский район, пр. Амира Темура, 108, корпус Б',
                'address_en': '108 Amir Temur Avenue, Building B, Yunusabad District, 100084 Tashkent',
                'working_hours': 'Dushanba–Shanba: 08:30 – 17:30',
                'working_hours_ru': 'Пн–Сб: 08:30 – 17:30',
                'working_hours_en': 'Mon–Sat: 08:30 – 17:30',
                'phone_dean': '+998 71 238 64 40',
                'phone_admission': '+998 71 238 64 45',
                'email': 'dif@tuit.uz',
                'telegram_url': 'https://t.me/tuit_dif_rasmiy',
                'telegram_handle': '@tuit_dif_rasmiy',
                'instagram_url': 'https://instagram.com/tuit_dif',
                'youtube_url': 'https://youtube.com/@tuit_official',
                'footer_description': (
                    'Muhammad al-Xorazmiy nomidagi TATU Dasturiy injiniring fakultetining rasmiy axborot portali.'
                ),
                'is_active': True,
            },
        )
        if not settings_obj.faculty_logo:
            settings_obj.faculty_logo.save('faculty_logo.png', ContentFile(make_logo_png()), save=False)
        if not settings_obj.hero_image:
            settings_obj.hero_image.save(
                'hero_campus.png',
                ContentFile(make_banner_png(1000, 620, '#12314F', '#D97706', 'DASTURIY INJINIRING FAKULTETI')),
                save=False,
            )
        if not settings_obj.dean_photo:
            settings_obj.dean_photo.save('dean_photo.png', ContentFile(make_avatar_png('RB')), save=False)
        if not settings_obj.about_banner:
            settings_obj.about_banner.save(
                'about_banner.png',
                ContentFile(make_banner_png(960, 520, '#0F2942', '#D97706', 'FAKULTET TARIXI VA MISSIYASI')),
                save=False,
            )
        settings_obj.save()

        # 2. Statistik ko'rsatkichlar
        stats_data = [
            ('Tahsil olayotgan talabalar', 'Обучающихся студентов', 'Enrolled Students', '2 480', '+', 'students', 1),
            ("Professor-o'qituvchilar", 'Профессоров и преподавателей', 'Academic Staff', '96', '+', 'teachers', 2),
            ('Mutaxassislik kafedralari', 'Выпускающих кафедр', 'Academic Departments', '4', '', 'departments', 3),
            ('Bitiruvchilar bandligi', 'Трудоустройство выпускников', 'Graduate Employment', '94', '%', 'employment', 4),
        ]
        for label, label_ru, label_en, val, suf, icon, order in stats_data:
            FacultyStat.objects.update_or_create(
                label=label,
                defaults={
                    'label_ru': label_ru,
                    'label_en': label_en,
                    'value': val,
                    'suffix': suf,
                    'icon': icon,
                    'order': order,
                    'show_on_home': True,
                },
            )

        # 3. Tarixiy bosqichlar
        milestones_data = [
            ('2013', 'Fakultet tashkil etilishi', 'Dasturiy injiniring yo‘nalishida ilk bakalavriat guruhlari qabul qilindi.', 1),
            ('2018', 'Kredit-modul tizimiga o‘tish', 'Xalqaro ECTS standartlari asosidagi o‘quv rejalari joriy etildi.', 2),
            ('2022', 'Sun’iy intellekt laboratoriyasi', 'Zamonaviy GPU klasterlariga ega ilmiy-tadqiqot markazi ochildi.', 3),
            ('2025', 'Xalqaro akkreditatsiya', 'Asosiy ta’lim yo‘nalishlari xalqaro muhandislik akkreditatsiyasidan muvaffaqiyatli o‘tdi.', 4),
        ]
        for year, title, desc, order in milestones_data:
            HistoryMilestone.objects.update_or_create(
                year=year,
                title=title,
                defaults={'description': desc, 'order': order},
            )

        # 3b. Dekanat tarkibi (DeanOfficeMember)
        dean_office_seed = [
            {
                'full_name': 'Rustamov Baxtiyor Anvarovich',
                'position': 'Fakultet dekani',
                'position_ru': 'Декан факультета',
                'position_en': 'Dean of the Faculty',
                'academic_degree': 'Texnika fanlari doktori (DSc), professor',
                'reception_hours': 'Seshanba va Juma: 14:00 – 17:00',
                'room_number': 'B-bino, 201-xona',
                'phone': '+998 71 238 64 40',
                'email': 'b.rustamov@tuit.uz',
                'order': 1,
                'initials': 'RB',
            },
            {
                'full_name': 'Toshmatova Gulnora Erkinovna',
                'position': "O'quv ishlari bo'yicha dekan o'rinbosari",
                'position_ru': 'Заместитель декана по учебной работе',
                'position_en': 'Vice Dean for Academic Affairs',
                'academic_degree': 'PhD, dotsent',
                'reception_hours': 'Dushanba–Shanba: 10:00 – 13:00',
                'room_number': 'B-bino, 202-xona',
                'phone': '+998 71 238 64 42',
                'email': 'g.toshmatova@tuit.uz',
                'order': 2,
                'initials': 'TG',
            },
            {
                'full_name': 'Nazarov Otabek Rustamovich',
                'position': "Ilmiy ishlar va innovatsiyalar bo'yicha dekan o'rinbosari",
                'position_ru': 'Заместитель декана по научной работе',
                'position_en': 'Vice Dean for Research & Innovation',
                'academic_degree': 'PhD, dotsent',
                'reception_hours': 'Dushanba va Chorshanba: 14:00 – 16:30',
                'room_number': 'B-bino, 203-xona',
                'phone': '+998 71 238 64 43',
                'email': 'o.nazarov@tuit.uz',
                'order': 3,
                'initials': 'NO',
            },
            {
                'full_name': 'Qodirov Jasur Shuxratovich',
                'position': "Yoshlar masalalari va ma'naviy-ma'rifiy ishlar bo'yicha dekan o'rinbosari",
                'position_ru': 'Заместитель декана по делам молодежи',
                'position_en': 'Vice Dean for Youth Affairs',
                'academic_degree': 'Katta o‘qituvchi',
                'reception_hours': 'Har kuni: 09:00 – 16:00',
                'room_number': 'B-bino, 204-xona',
                'phone': '+998 71 238 64 44',
                'email': 'j.qodirov@tuit.uz',
                'order': 4,
                'initials': 'QJ',
            },
        ]
        for dm in dean_office_seed:
            initials = dm.pop('initials')
            obj, _ = DeanOfficeMember.objects.update_or_create(
                full_name=dm['full_name'],
                defaults=dm,
            )
            if not obj.photo:
                obj.photo.save(f"dean_office_{obj.order}.png", ContentFile(make_avatar_png(initials)), save=True)

        # 3c. Fakultet kengashi a'zolari (FacultyCouncilMember)
        council_seed = [
            ('Rustamov Baxtiyor Anvarovich', 'Fakultet dekani, t.f.d. (DSc), professor', 'Kengash raisi', 1),
            ('Toshmatova Gulnora Erkinovna', "O'quv ishlari bo'yicha dekan o'rinbosari, PhD, dotsent", 'Kengash raisi o‘rinbosari', 2),
            ('Karimov Sardorbek Ulug‘bekovich', 'Dasturiy injiniring kafedrasi mudiri, PhD, dotsent', 'Kengash kotibi', 3),
            ('Rahmatullayev Jamshid Tursunovich', "Sun'iy intellekt kafedrasi mudiri, t.f.d. (DSc), professor", "Kengash a'zosi", 4),
            ('Xolmatov Dilshod Mahmudovich', 'Kiberxavfsizlik kafedrasi mudiri, PhD, dotsent', "Kengash a'zosi", 5),
            ('Abdullayeva Madina Shavkatovna', 'Veb-texnologiyalar kafedrasi mudiri, PhD, dotsent', "Kengash a'zosi", 6),
            ('Nazarov Otabek Rustamovich', "Ilmiy ishlar bo'yicha dekan o'rinbosari, PhD, dotsent", "Kengash a'zosi", 7),
        ]
        for full_name, main_pos, role, order in council_seed:
            FacultyCouncilMember.objects.update_or_create(
                full_name=full_name,
                defaults={'main_position': main_pos, 'council_role': role, 'order': order, 'is_active': True},
            )

        # 4. Kafedralar
        departments_seed = [
            {
                'code': 'DI-01',
                'name': 'Dasturiy injiniring kafedrasi',
                'name_ru': 'Кафедра программной инженерии',
                'name_en': 'Department of Software Engineering',
                'slug': 'dasturiy-injiniring-kafedrasi',
                'short_description': 'Korporativ dasturiy tizimlar arxitekturasi, DevOps va sifat nazorati bo‘yicha yetakchi kafedra.',
                'description': (
                    'Dasturiy injiniring kafedrasi talabalarga zamonaviy dasturiy mahsulotlarni loyihalash, '
                    'ishlab chiqish, testlash va qo‘llab-quvvatlashning barcha bosqichlarini chuqur o‘rgatadi.'
                ),
                'research_areas': 'Bulutli hisoblash arxitekturasi\nMikroservis tizimlar\nAvtomatlashtirilgan dasturiy testlash',
                'head_name': 'dots. Karimov Sardorbek Ulug‘bekovich',
                'head_degree': 'PhD, dotsent',
                'phone': '+998 71 238 64 51',
                'email': 'di_kafedra@tuit.uz',
                'room_number': 'B-bino, 304-xona',
                'established_year': 2013,
                'order': 1,
            },
            {
                'code': 'SI-02',
                'name': 'Sun’iy intellekt va ma’lumotlar ilmi kafedrasi',
                'name_ru': 'Кафедра искусственного интеллекта',
                'name_en': 'Department of Artificial Intelligence & Data Science',
                'slug': 'suniy-intellekt-kafedrasi',
                'short_description': 'Mashinaviy o‘qitish, kompyuter ko‘rishi va tabiiy tilni qayta ishlash (O‘zbek tili NLP) tadqiqotlari.',
                'description': (
                    'Kafedra neyron tarmoqlar, katta ma’lumotlar tahlili va o‘zbek tilidagi intellektual '
                    'tizimlarni yaratish bo‘yicha fundamental hamda amaliy tadqiqotlar olib boradi.'
                ),
                'research_areas': 'Mashinaviy o‘qitish va chuqur tarmoqlar\nO‘zbek tili uchun NLP modellar\nKompyuter ko‘rishi tizimlari',
                'head_name': 'prof. Rahmatullayev Jamshid Tursunovich',
                'head_degree': 'Texnika fanlari doktori (DSc), professor',
                'phone': '+998 71 238 64 52',
                'email': 'si_kafedra@tuit.uz',
                'room_number': 'B-bino, 408-xona',
                'established_year': 2020,
                'order': 2,
            },
            {
                'code': 'KX-03',
                'name': 'Kiberxavfsizlik va tarmoq tizimlari kafedrasi',
                'name_ru': 'Кафедра кибербезопасности и сетевых систем',
                'name_en': 'Department of Cybersecurity and Network Systems',
                'slug': 'kiberxavfsizlik-kafedrasi',
                'short_description': 'Axborot xavfsizligi, kriptografik protokollar va tarmoq infratuzilmasini himoyalash.',
                'description': (
                    'Kafedrada davlat va korporativ axborot tizimlarini kiberhujumlardan himoyalash, '
                    'penetratsion testlash va xavfsiz tarmoq arxitekturasini qurish fanlari o‘qitiladi.'
                ),
                'research_areas': 'Tarmoq xavfsizligi va SOC tizimlar\nAmaliy kriptografiya\nVeb-ilovalarni himoyalash',
                'head_name': 'dots. Xolmatov Dilshod Mahmudovich',
                'head_degree': 'PhD, dotsent',
                'phone': '+998 71 238 64 53',
                'email': 'kx_kafedra@tuit.uz',
                'room_number': 'B-bino, 215-xona',
                'established_year': 2016,
                'order': 3,
            },
            {
                'code': 'VM-04',
                'name': 'Veb-texnologiyalar va mobil tizimlar kafedrasi',
                'name_ru': 'Кафедра веб-технологий и мобильных систем',
                'name_en': 'Department of Web Technologies and Mobile Systems',
                'slug': 'veb-texnologiyalar-kafedrasi',
                'short_description': 'Full-Stack veb-platformalar, mobil ilovalar va UI/UX muhandisligi bo‘yicha mutaxassislar tayyorlaydi.',
                'description': (
                    'Kafedra zamonaviy veb-freymvorklar, yuqori yuklamali server tizimlari va kross-platforma '
                    'mobil ilovalar yaratish amaliyotiga ixtisoslashgan.'
                ),
                'research_areas': 'Yuqori yuklamali veb-tizimlar\nMobil ilovalar muhandisligi\nRaqamli ta’lim platformalari',
                'head_name': 'dots. Abdullayeva Madina Shavkatovna',
                'head_degree': 'PhD, dotsent',
                'phone': '+998 71 238 64 54',
                'email': 'vm_kafedra@tuit.uz',
                'room_number': 'B-bino, 312-xona',
                'established_year': 2019,
                'order': 4,
            },
        ]

        dept_objs = {}
        for idx, d in enumerate(departments_seed, start=1):
            d.setdefault('head_reception_hours', 'Seshanba va Payshanba: 14:00 – 17:00')
            obj, _ = Department.objects.update_or_create(slug=d['slug'], defaults=d)
            if not obj.cover_image:
                obj.cover_image.save(
                    f"{d['slug']}.png",
                    ContentFile(make_banner_png(900, 460, '#0F2942', '#D97706', d['code'])),
                    save=False,
                )
            if not obj.head_photo:
                obj.head_photo.save(
                    f"{d['slug']}_head.png",
                    ContentFile(make_avatar_png(f"K{idx}")),
                    save=False,
                )
            obj.save()
            dept_objs[d['slug']] = obj

        # 4b. Kafedra o'qituvchilari (Teacher)
        teachers_seed = [
            ('dasturiy-injiniring-kafedrasi', 'prof. Rustamov Baxtiyor Anvarovich', 'professor', 'Texnika fanlari doktori (DSc), professor', 'RB', 1),
            ('dasturiy-injiniring-kafedrasi', 'dots. Karimov Sardorbek Ulug‘bekovich', 'docent', 'PhD, dotsent', 'KS', 2),
            ('dasturiy-injiniring-kafedrasi', 'Ismoilov Farrux Baxromovich', 'senior_lecturer', "Katta o'qituvchi, PhD izlanuvchisi", 'IF', 3),
            ('dasturiy-injiniring-kafedrasi', 'Yusupova Dilnoza Azimovna', 'assistant', 'Magistr, assistent', 'YD', 4),
            ('suniy-intellekt-kafedrasi', 'prof. Rahmatullayev Jamshid Tursunovich', 'professor', 'Texnika fanlari doktori (DSc), professor', 'RJ', 1),
            ('suniy-intellekt-kafedrasi', 'dots. Nazarov Otabek Rustamovich', 'docent', 'PhD, dotsent', 'NO', 2),
            ('suniy-intellekt-kafedrasi', 'Mirzayeva Kamola Bahodirovna', 'senior_lecturer', "Katta o'qituvchi", 'MK', 3),
            ('kiberxavfsizlik-kafedrasi', 'dots. Xolmatov Dilshod Mahmudovich', 'docent', 'PhD, dotsent', 'XD', 1),
            ('kiberxavfsizlik-kafedrasi', 'prof. Aliyev Ulug‘bek Karimovich', 'professor', 'Texnika fanlari doktori (DSc), professor', 'AU', 2),
            ('kiberxavfsizlik-kafedrasi', 'Sobirov Javohir Tohirovich', 'senior_lecturer', "Katta o'qituvchi", 'SJ', 3),
            ('veb-texnologiyalar-kafedrasi', 'dots. Abdullayeva Madina Shavkatovna', 'docent', 'PhD, dotsent', 'AM', 1),
            ('veb-texnologiyalar-kafedrasi', 'dots. Toshmatova Gulnora Erkinovna', 'docent', 'PhD, dotsent', 'TG', 2),
            ('veb-texnologiyalar-kafedrasi', 'Raximov Temur Alisherovich', 'senior_lecturer', "Katta o'qituvchi", 'RT', 3),
        ]
        for idx, (dept_slug, full_name, pos, degree, initials, order) in enumerate(teachers_seed, start=1):
            t_obj, _ = Teacher.objects.update_or_create(
                department=dept_objs[dept_slug],
                full_name=full_name,
                defaults={
                    'position': pos,
                    'academic_degree': degree,
                    'google_scholar_url': f'https://scholar.google.com/citations?user=dif_{idx}',
                    'scopus_url': f'https://www.scopus.com/authid/detail.uri?authorId=572000{idx:03d}',
                    'order': order,
                    'is_active': True,
                },
            )
            if not t_obj.photo:
                t_obj.photo.save(f"teacher_{idx}.png", ContentFile(make_avatar_png(initials)), save=True)

        # 4c. Kafedra fanlari (Subject)
        subjects_seed = [
            ('dasturiy-injiniring-kafedrasi', 'Dasturlash asoslari va algoritmlar', 'bachelor', '1-semestr', 6, 1),
            ('dasturiy-injiniring-kafedrasi', 'Obyektga yo‘naltirilgan dasturlash', 'bachelor', '2-semestr', 6, 2),
            ('dasturiy-injiniring-kafedrasi', 'Dasturiy tizimlar arxitekturasi', 'bachelor', '5-semestr', 5, 3),
            ('dasturiy-injiniring-kafedrasi', 'Korporativ mikroservis tizimlarini loyihalash', 'master', '1-semestr', 6, 1),
            ('dasturiy-injiniring-kafedrasi', 'DevOps va bulutli infratuzilma', 'master', '2-semestr', 5, 2),
            ('suniy-intellekt-kafedrasi', 'Mashinaviy o‘qitish asoslari', 'bachelor', '5-semestr', 6, 1),
            ('suniy-intellekt-kafedrasi', 'Katta ma’lumotlar (Big Data) tahlili', 'bachelor', '6-semestr', 5, 2),
            ('suniy-intellekt-kafedrasi', 'Chuqur neyron tarmoqlar va NLP', 'master', '1-semestr', 6, 1),
            ('kiberxavfsizlik-kafedrasi', 'Axborot xavfsizligi asoslari', 'bachelor', '4-semestr', 5, 1),
            ('kiberxavfsizlik-kafedrasi', 'Amaliy kriptografiya', 'bachelor', '6-semestr', 5, 2),
            ('kiberxavfsizlik-kafedrasi', 'Tarmoq infratuzilmasini himoyalash (SOC)', 'master', '2-semestr', 6, 1),
            ('veb-texnologiyalar-kafedrasi', 'Veb-dasturlash (HTML, CSS, Tailwind, JS)', 'bachelor', '3-semestr', 6, 1),
            ('veb-texnologiyalar-kafedrasi', 'Backend veb-tizimlar (Python/Django)', 'bachelor', '5-semestr', 6, 2),
            ('veb-texnologiyalar-kafedrasi', 'Yuqori yuklamali veb-platformalar muhandisligi', 'master', '1-semestr', 6, 1),
        ]
        for dept_slug, name, deg, sem, cred, order in subjects_seed:
            Subject.objects.update_or_create(
                department=dept_objs[dept_slug],
                name=name,
                degree_level=deg,
                defaults={'semester': sem, 'credits': cred, 'order': order, 'is_active': True},
            )

        # 5. Rahbariyat va Professor-o'qituvchilar
        staff_seed = [
            {
                'full_name': 'Rustamov Baxtiyor Anvarovich',
                'slug': 'rustamov-baxtiyor',
                'role_type': 'leadership',
                'position': 'Fakultet dekani',
                'academic_degree': 'Texnika fanlari doktori (DSc), professor',
                'department': dept_objs['dasturiy-injiniring-kafedrasi'],
                'bio': 'Taqsimlangan hisoblash tizimlari va dasturiy injiniring bo‘yicha 80 dan ortiq ilmiy ishlar muallifi.',
                'research_interests': 'Taqsimlangan tizimlar, dasturiy arxitektura',
                'reception_hours': 'Seshanba va Juma: 14:00 – 17:00',
                'email': 'b.rustamov@tuit.uz',
                'phone': '+998 71 238 64 40',
                'is_leadership': True,
                'order': 1,
                'initials': 'RB',
            },
            {
                'full_name': 'Toshmatova Gulnora Erkinovna',
                'slug': 'toshmatova-gulnora',
                'role_type': 'leadership',
                'position': "O'quv ishlari bo'yicha dekan o'rinbosari",
                'academic_degree': 'PhD, dotsent',
                'department': dept_objs['veb-texnologiyalar-kafedrasi'],
                'bio': 'Kredit-modul o‘quv jarayonlari va HEMIS akademik tizimi koordinatori.',
                'research_interests': 'Raqamli pedagogika, veb-tizimlar',
                'reception_hours': 'Har kuni: 10:00 – 13:00',
                'email': 'g.toshmatova@tuit.uz',
                'phone': '+998 71 238 64 42',
                'is_leadership': True,
                'order': 2,
                'initials': 'TG',
            },
            {
                'full_name': 'Nazarov Otabek Rustamovich',
                'slug': 'nazarov-otabek',
                'role_type': 'leadership',
                'position': "Ilmiy ishlar va innovatsiyalar bo'yicha dekan o'rinbosari",
                'academic_degree': 'PhD, dotsent',
                'department': dept_objs['suniy-intellekt-kafedrasi'],
                'bio': 'Yosh olimlar kengashi va xalqaro grant loyihalari rahbari.',
                'research_interests': 'Sun’iy intellekt, ma’lumotlar tahlili',
                'reception_hours': 'Dushanba va Chorshanba: 14:00 – 16:30',
                'email': 'o.nazarov@tuit.uz',
                'phone': '+998 71 238 64 43',
                'is_leadership': True,
                'order': 3,
                'initials': 'NO',
            },
            {
                'full_name': 'Karimov Sardorbek Ulug‘bekovich',
                'slug': 'karimov-sardorbek',
                'role_type': 'head',
                'position': 'Dasturiy injiniring kafedrasi mudiri',
                'academic_degree': 'PhD, dotsent',
                'department': dept_objs['dasturiy-injiniring-kafedrasi'],
                'bio': 'Yuqori yuklamali backend tizimlar va bulutli arxitektura mutaxassisi.',
                'research_interests': 'Cloud Native, DevOps, Python/Django',
                'reception_hours': 'Payshanba: 14:00 – 17:00',
                'email': 's.karimov@tuit.uz',
                'phone': '+998 71 238 64 51',
                'is_leadership': False,
                'order': 4,
                'initials': 'KS',
            },
            {
                'full_name': 'Rahmatullayev Jamshid Tursunovich',
                'slug': 'rahmatullayev-jamshid',
                'role_type': 'professor',
                'position': 'Sun’iy intellekt kafedrasi mudiri',
                'academic_degree': 'Texnika fanlari doktori (DSc), professor',
                'department': dept_objs['suniy-intellekt-kafedrasi'],
                'bio': 'Tabiiy tilni qayta ishlash va chuqur o‘qitish modellari bo‘yicha ilmiy maktab rahbari.',
                'research_interests': 'NLP, Deep Learning, Data Engineering',
                'reception_hours': 'Seshanba: 15:00 – 17:00',
                'email': 'j.rahmatullayev@tuit.uz',
                'phone': '+998 71 238 64 52',
                'is_leadership': False,
                'order': 5,
                'initials': 'RJ',
            },
            {
                'full_name': 'Xolmatov Dilshod Mahmudovich',
                'slug': 'xolmatov-dilshod',
                'role_type': 'head',
                'position': 'Kiberxavfsizlik kafedrasi mudiri',
                'academic_degree': 'PhD, dotsent',
                'department': dept_objs['kiberxavfsizlik-kafedrasi'],
                'bio': 'Korporativ tarmoq xavfsizligi va kriptografik himoya tizimlari tadqiqotchisi.',
                'research_interests': 'Kiberxavfsizlik, kriptografiya',
                'reception_hours': 'Juma: 14:00 – 16:00',
                'email': 'd.xolmatov@tuit.uz',
                'phone': '+998 71 238 64 53',
                'is_leadership': False,
                'order': 6,
                'initials': 'XD',
            },
            {
                'full_name': 'Abdullayeva Madina Shavkatovna',
                'slug': 'abdullayeva-madina',
                'role_type': 'head',
                'position': 'Veb-texnologiyalar kafedrasi mudiri',
                'academic_degree': 'PhD, dotsent',
                'department': dept_objs['veb-texnologiyalar-kafedrasi'],
                'bio': 'Zamonaviy veb-tizimlar va mobil ilovalar arxitekturasi bo‘yicha mutaxassis.',
                'research_interests': 'Full-Stack Web, UI/UX, Mobil tizimlar',
                'reception_hours': 'Chorshanba: 14:00 – 17:00',
                'email': 'm.abdullayeva@tuit.uz',
                'phone': '+998 71 238 64 54',
                'is_leadership': False,
                'order': 7,
                'initials': 'AM',
            },
        ]

        for s in staff_seed:
            initials = s.pop('initials')
            obj, _ = FacultyMember.objects.update_or_create(slug=s['slug'], defaults=s)
            if not obj.photo:
                obj.photo.save(f"{s['slug']}.png", ContentFile(make_avatar_png(initials)), save=False)
            if not obj.syllabus_or_cv:
                cv_pdf = make_pdf_bytes(
                    f"Akademik CV - {s['full_name']}",
                    [
                        f"Lavozimi: {s['position']}",
                        f"Ilmiy darajasi: {s['academic_degree']}",
                        f"Ilmiy qiziqishlari: {s['research_interests']}",
                        f"Elektron pochta: {s['email']}",
                    ],
                )
                obj.syllabus_or_cv.save(f"{s['slug']}_cv.pdf", ContentFile(cv_pdf), save=False)
            obj.save()

        # 6. Ta'lim yo'nalishlari
        programs_seed = [
            {
                'code': '60610600',
                'name': 'Dasturiy injiniring',
                'name_ru': 'Программная инженерия',
                'name_en': 'Software Engineering',
                'slug': '60610600-dasturiy-injiniring',
                'degree_level': 'bachelor',
                'study_mode': 'full_time',
                'duration_years': 4,
                'language_of_instruction': "O'zbek / Rus / Ingliz",
                'quota_grant': 45,
                'quota_contract': 180,
                'department': dept_objs['dasturiy-injiniring-kafedrasi'],
                'description': (
                    'Dasturiy mahsulotlarni loyihalash, algoritmik muhandislik, veb va mobil tizimlarni '
                    'ishlab chiqish hamda loyihalarni boshqarish bo‘yicha bakalavriat ta’lim yo‘nalishi.'
                ),
                'career_prospects': 'Backend/Frontend dasturchi, Software Architect, QA muhandis, DevOps mutaxassisi.',
                'qualification_requirements': (
                    'Bitiruvchi dasturiy mahsulotlar hayotiy tsiklining barcha bosqichlarini boshqara olishi, '
                    'zamonaviy dasturlash tillarida (Python, Java, JavaScript) mustaqil loyihalar yarata olishi, '
                    'dasturiy arxitektura tamoyillarini qo\'llay olishi va jamoaviy ishlab chiqish (Git, CI/CD) '
                    'ko\'nikmalariga ega bo\'lishi shart.'
                ),
                'career_positions': 'Backend dasturchi (Python/Java/Go)\nFrontend dasturchi (React/Vue/Angular)\nFull-Stack veb-dasturchi\nSoftware Architect\nQA muhandis (testlovchi)\nDevOps muhandis\nIT loyiha menejeri\nTizim tahlilchisi',
                'partner_organizations': 'EPAM Systems\nUzCard\nPayme\nIT Park Toshkent\nSamsung R&D Uzbekistan\nClickUp\nArtel Electronics\nMinority Technologies',
                'order': 1,
            },
            {
                'code': '60610200',
                'name': 'Sun’iy intellekt',
                'name_ru': 'Искусственный интеллект',
                'name_en': 'Artificial Intelligence',
                'slug': '60610200-suniy-intellekt',
                'degree_level': 'bachelor',
                'study_mode': 'full_time',
                'duration_years': 4,
                'language_of_instruction': "O'zbek / Ingliz",
                'quota_grant': 30,
                'quota_contract': 90,
                'department': dept_objs['suniy-intellekt-kafedrasi'],
                'description': (
                    'Mashinaviy o‘qitish, chuqur neyron tarmoqlar, katta ma’lumotlar tahlili va intellektual '
                    'tizimlar yaratish bo‘yicha zamonaviy bakalavriat dasturi.'
                ),
                'career_prospects': 'ML muhandis, Data Scientist, NLP tadqiqotchisi, AI tizimlar arxitektori.',
                'qualification_requirements': (
                    'Bitiruvchi mashinaviy o\'qitish algoritmlarini ishlab chiqish va tatbiq etish, '
                    'katta hajmdagi ma\'lumotlarni tahlil qilish, neyron tarmoqlar arxitekturasini loyihalash '
                    'va Python/R muhitida mustaqil ilmiy-amaliy tadqiqotlar olib borish qobiliyatiga ega bo\'lishi kerak.'
                ),
                'career_positions': 'ML muhandis\nData Scientist\nNLP tadqiqotchisi\nAI tizimlar arxitektori\nComputer Vision muhandisi\nData Engineer\nIlmiy-tadqiqot xodimi',
                'partner_organizations': 'Google Developer Groups Tashkent\nHuawei Uzbekistan\nIT Park Toshkent\nInnovatsion rivojlanish vazirligi\nFanlar akademiyasi\nUzbekiston Milliy universiteti',
                'order': 2,
            },
            {
                'code': '60610300',
                'name': 'Axborot xavfsizligi (Kiberxavfsizlik)',
                'name_ru': 'Информационная безопасность',
                'name_en': 'Cybersecurity Engineering',
                'slug': '60610300-axborot-xavfsizligi',
                'degree_level': 'bachelor',
                'study_mode': 'full_time',
                'duration_years': 4,
                'language_of_instruction': "O'zbek / Rus",
                'quota_grant': 25,
                'quota_contract': 75,
                'department': dept_objs['kiberxavfsizlik-kafedrasi'],
                'description': (
                    'Tarmoqlar, serverlar va dasturiy ilovalar xavfsizligini ta’minlash, kriptografik himoya '
                    'hamda axborot xavfsizligi auditini o‘tkazish bo‘yicha tayyorgarlik yo‘nalishi.'
                ),
                'career_prospects': 'SOC tahlilchisi, Pentester, Kiberxavfsizlik muhandisi.',
                'qualification_requirements': (
                    'Bitiruvchi tarmoq infratuzilmasi xavfsizligini ta\'minlash, '
                    'penetratsion testlash (pentesting) o\'tkazish, kriptografik protokollarni tatbiq etish '
                    'va axborot xavfsizligi siyosatini ishlab chiqish salohiyatiga ega bo\'lishi talab etiladi.'
                ),
                'career_positions': 'SOC tahlilchisi\nPenetration tester (Pentester)\nKiberxavfsizlik muhandisi\nAxborot xavfsizligi auditori\nKriptograf\nForensik tahlilchi\nXavfsizlik arxitektori',
                'partner_organizations': 'UzCERT\nKiberxavfsizlik markazi\nIT Park Toshkent\nTashkent shahri IIB\nAloqa vazirligi\nSamsung R&D Uzbekistan',
                'order': 3,
            },
            {
                'code': '70610601',
                'name': 'Dasturiy injiniring (Magistratura)',
                'name_ru': 'Программная инженерия (Магистратура)',
                'name_en': 'MSc in Software Engineering',
                'slug': '70610601-dasturiy-injiniring-magistratura',
                'degree_level': 'master',
                'study_mode': 'full_time',
                'duration_years': 2,
                'language_of_instruction': "O'zbek / Ingliz",
                'quota_grant': 15,
                'quota_contract': 25,
                'department': dept_objs['dasturiy-injiniring-kafedrasi'],
                'description': (
                    'Yuqori yuklamali korporativ tizimlar, ilmiy tadqiqot metodologiyasi va IT-loyihalarni '
                    'strategik boshqarishga qaratilgan magistratura mutaxassisligi.'
                ),
                'career_prospects': 'Lead Software Engineer, CTO, Ilmiy tadqiqotchi va OTM o‘qituvchisi.',
                'qualification_requirements': (
                    'Magistr darajasi egasi korporativ dasturiy tizimlarni strategik loyihalash, '
                    'ilmiy tadqiqot metodologiyasini qo‘llay olish va IT-loyihalarni rahbarlik qilish '
                    'malakasiga ega bo‘lishi shart.'
                ),
                'career_positions': 'Lead Software Engineer\nCTO / Texnik direktor\nIlmiy tadqiqotchi\nOTM o‘qituvchisi\nIT-konsultant\nEnterprise Architect',
                'partner_organizations': 'EPAM Systems\nIT Park Toshkent\nTATU ilmiy-tadqiqot markazi\nMinority Technologies',
                'order': 4,
            },
            {
                'code': '05.01.04',
                'name': 'Hisoblash mashinalari, majmualari va kompyuter tarmoqlari (PhD)',
                'name_ru': 'Вычислительные машины и сети (PhD)',
                'name_en': 'PhD in Computer Systems and Networks',
                'slug': '05-01-04-phd',
                'degree_level': 'phd',
                'study_mode': 'full_time',
                'duration_years': 3,
                'language_of_instruction': "O'zbek / Ingliz",
                'quota_grant': 8,
                'quota_contract': 4,
                'department': dept_objs['suniy-intellekt-kafedrasi'],
                'description': (
                    'Dissertatsiya tadqiqotlari va xalqaro Scopus/Web of Science nashrlariga yo‘naltirilgan '
                    'falsafa doktori (PhD) tayyorlov dasturi.'
                ),
                'career_prospects': 'Ilmiy-tadqiqot institutlari va universitetlar professor-o‘qituvchisi.',
                'order': 5,
            },
        ]

        prog_objs = {}
        for p in programs_seed:
            obj, _ = AcademicProgram.objects.update_or_create(slug=p['slug'], defaults=p)
            if not obj.curriculum_pdf:
                pdf_bytes = make_pdf_bytes(
                    f"O'quv rejasi: {p['code']} - {p['name']}",
                    [
                        f"Ta'lim bosqichi: {obj.get_degree_level_display()}",
                        f"O'qish muddati: {p['duration_years']} yil",
                        f"O'qitish tili: {p['language_of_instruction']}",
                        "Asosiy fanlar: Algoritmlar, Ma'lumotlar bazasi, Veb-dasturlash, Sun'iy intellekt.",
                    ],
                )
                obj.curriculum_pdf.save(f"{p['slug']}_oquv_reja.pdf", ContentFile(pdf_bytes), save=True)
            prog_objs[p['slug']] = obj

        # 6b. O'quv reja fanlari (CurriculumSubject) — semestrlar bo'yicha
        curriculum_seed = {
            '60610600-dasturiy-injiniring': [
                (1, 'Oliy matematika I', 6), (1, 'Fizika I', 5), (1, 'Informatika va dasturlash asoslari', 6),
                (1, 'O‘zbek tili va adabiyoti', 4), (1, 'Chiziqli algebra', 5),
                (2, 'Oliy matematika II', 6), (2, 'Fizika II', 5), (2, 'Obyektga yo‘naltirilgan dasturlash', 6),
                (2, 'Diskret matematika', 5), (2, 'Ingliz tili', 4),
                (3, 'Ma‘lumotlar tuzilmasi va algoritmlar', 6), (3, 'Ma‘lumotlar bazasi (SQL)', 5),
                (3, 'Veb-dasturlash (HTML, CSS, JS)', 6), (3, 'Kompyuter tarmoqlari', 5),
                (4, 'Operatsion tizimlar', 5), (4, 'Dasturiy ta‘minot muhandisligi', 6),
                (4, 'Python bilan backend dasturlash', 6), (4, 'Statistika va ehtimollar nazariyasi', 5),
                (5, 'Dasturiy tizimlar arxitekturasi', 5), (5, 'Veb-freymvorklar (Django/Flask)', 6),
                (5, 'Mobil ilovalar ishlab chiqish', 5), (5, 'Raqamli iqtisodiyot', 4),
                (6, 'Bulutli hisoblash va DevOps', 6), (6, 'Dasturiy testlash va sifat nazorati', 5),
                (6, 'Sun‘iy intellekt asoslari', 5), (6, 'Biznes-tahlil va loyiha boshqaruvi', 4),
                (7, 'Amaliyot (Sanoat amaliyoti)', 10), (7, 'Ilmiy-tadqiqot ishlari', 6),
                (7, 'Ixtisoslik fanlar bo‘yicha seminar', 4),
                (8, 'Bitiruv malakaviy ishi (BMI)', 12), (8, 'Davlat attestatsiyasi', 6),
            ],
            '60610200-suniy-intellekt': [
                (1, 'Oliy matematika I', 6), (1, 'Informatika va Python dasturlash', 6),
                (1, 'Chiziqli algebra', 5), (1, 'Fizika I', 5),
                (2, 'Oliy matematika II', 6), (2, 'Ehtimollar nazariyasi va statistika', 5),
                (2, 'Ma‘lumotlar tuzilmasi va algoritmlar', 6), (2, 'Ingliz tili', 4),
                (3, 'Ma‘lumotlar bazasi', 5), (3, 'Kompyuter ko‘rishi asoslari', 5),
                (3, 'Mashinaviy o‘qitish I', 6), (3, 'Optimallashtirish usullari', 5),
                (4, 'Mashinaviy o‘qitish II (chuqur o‘qitish)', 6),
                (4, 'Tabiiy tilni qayta ishlash (NLP)', 6), (4, 'Katta ma‘lumotlar (Big Data)', 5),
                (5, 'Neyron tarmoqlar arxitekturasi', 6), (5, 'Mustahkamlash bilan o‘qitish', 5),
                (5, 'AI uchun dasturiy platformalar', 5),
                (6, 'Generativ AI va LLM modellar', 6), (6, 'AI etiqa va xavfsizligi', 4),
                (6, 'Ilmiy-tadqiqot metodologiyasi', 5),
                (7, 'Amaliyot (Ilmiy-sanoat amaliyoti)', 10), (7, 'Ilmiy seminar', 6),
                (8, 'Bitiruv malakaviy ishi (BMI)', 12), (8, 'Davlat attestatsiyasi', 6),
            ],
            '60610300-axborot-xavfsizligi': [
                (1, 'Oliy matematika I', 6), (1, 'Informatika va dasturlash', 6),
                (1, 'Fizika', 5), (1, 'Chiziqli algebra', 5),
                (2, 'Oliy matematika II', 6), (2, 'Kompyuter tarmoqlari', 6),
                (2, 'Diskret matematika va kriptografiya', 5), (2, 'Ingliz tili', 4),
                (3, 'Operatsion tizimlar xavfsizligi', 5), (3, 'Amaliy kriptografiya', 6),
                (3, 'Ma‘lumotlar bazasi xavfsizligi', 5), (3, 'Veb-dasturlash', 5),
                (4, 'Tarmoq xavfsizligi', 6), (4, 'Axborot xavfsizligi asoslari', 5),
                (4, 'Penetratsion testlash', 6), (4, 'Raqamli kriminalistika', 5),
                (5, 'SOC tizimlari va monitoring', 6), (5, 'Veb-ilovalar xavfsizligi', 5),
                (5, 'Xavfsizlik siyosati va audit', 5),
                (6, 'Bulutli xavfsizlik', 5), (6, 'Mobil qurilmalar xavfsizligi', 5),
                (6, 'Axborot xavfsizligi menejmenti (ISO 27001)', 6),
                (7, 'Amaliyot', 10), (7, 'Ilmiy-tadqiqot ishlari', 6),
                (8, 'Bitiruv malakaviy ishi (BMI)', 12), (8, 'Davlat attestatsiyasi', 6),
            ],
            '70610601-dasturiy-injiniring-magistratura': [
                (1, 'Ilmiy tadqiqot metodologiyasi', 6), (1, 'Korporativ mikroservis tizimlarini loyihalash', 6),
                (1, 'Ilg‘or algoritmlar va hisoblash murakkabligi', 5),
                (2, 'DevOps va bulutli infratuzilma', 5), (2, 'Yuqori yuklamali tizimlar', 6),
                (2, 'Sun‘iy intellekt va dasturiy injiniring', 5),
                (3, 'Magistrlik dissertatsiyasi I', 10), (3, 'Ilmiy-amaliy seminar', 6),
                (4, 'Magistrlik dissertatsiyasi II va himoya', 12),
            ],
        }

        for prog_slug, subjects in curriculum_seed.items():
            if prog_slug in prog_objs:
                prog = prog_objs[prog_slug]
                for order_idx, (sem, name, cred) in enumerate(subjects, start=1):
                    CurriculumSubject.objects.update_or_create(
                        program=prog,
                        semester=sem,
                        name=name,
                        defaults={'credits': cred, 'order': order_idx},
                    )

                # 7. Dars jadvallari, Sillabuslar va Me'yoriy hujjatlar (PDF)
        docs_seed = [
            {
                'title': '1-kurs kunduzgi ta’lim dars jadvali',
                'doc_type': 'schedule',
                'semester': '2026–2027 o‘quv yili, kuzgi semestr',
                'course_year': '1-kurs',
                'department': dept_objs['dasturiy-injiniring-kafedrasi'],
                'program': prog_objs['60610600-dasturiy-injiniring'],
                'description': 'DIF-101 dan DIF-112 guruhlarigacha bo‘lgan haftalik dars jadvali.',
            },
            {
                'title': '2–3-kurslar kunduzgi ta’lim dars jadvali',
                'doc_type': 'schedule',
                'semester': '2026–2027 o‘quv yili, kuzgi semestr',
                'course_year': '2–3-kurslar',
                'department': dept_objs['veb-texnologiyalar-kafedrasi'],
                'program': prog_objs['60610600-dasturiy-injiniring'],
                'description': 'Mutaxassislik fanlari bo‘yicha ma’ruza va laboratoriya mashg‘ulotlari jadvali.',
            },
            {
                'title': '«Veb-ilovalarni ishlab chiqish (Python/Django)» fan sillabusi',
                'doc_type': 'syllabus',
                'semester': '2026–2027 o‘quv yili, kuzgi semestr',
                'course_year': '3-kurs',
                'department': dept_objs['veb-texnologiyalar-kafedrasi'],
                'program': prog_objs['60610600-dasturiy-injiniring'],
                'description': '6 kreditlik majburiy fan dasturi, baholash mezonlari va adabiyotlar ro‘yxati.',
            },
            {
                'title': '«Mashinaviy o‘qitish asoslari» fan sillabusi',
                'doc_type': 'syllabus',
                'semester': '2026–2027 o‘quv yili, kuzgi semestr',
                'course_year': '3-kurs',
                'department': dept_objs['suniy-intellekt-kafedrasi'],
                'program': prog_objs['60610200-suniy-intellekt'],
                'description': 'Sun’iy intellekt yo‘nalishi talabalari uchun laboratoriya va kurs ishi talablari.',
            },
            {
                'title': 'Dasturiy injiniring fakulteti Nizomi (2026-yil tahriri)',
                'doc_type': 'regulation',
                'semester': 'Doimiy amal qiluvchi hujjat',
                'course_year': 'Barcha kurslar',
                'department': dept_objs['dasturiy-injiniring-kafedrasi'],
                'program': None,
                'description': 'Fakultet kengashi va dekanat faoliyatini tartibga soluvchi asosiy nizom.',
            },
            {
                'title': 'Bitiruv malakaviy ishini rasmiylashtirish bo‘yicha uslubiy qo‘llanma',
                'doc_type': 'methodical',
                'semester': '2026–2027 o‘quv yili',
                'course_year': '4-kurs',
                'department': dept_objs['dasturiy-injiniring-kafedrasi'],
                'program': prog_objs['60610600-dasturiy-injiniring'],
                'description': 'BMI himoyasi, taqriz va texnik topshiriq tuzish bo‘yicha ko‘rsatmalar.',
            },
        ]

        for idx, doc_data in enumerate(docs_seed, start=1):
            doc, _ = AcademicDocument.objects.update_or_create(
                title=doc_data['title'],
                defaults=doc_data,
            )
            if not doc.file:
                pdf_bytes = make_pdf_bytes(
                    doc_data['title'],
                    [
                        f"Turi: {doc.get_doc_type_display()}",
                        f"O'quv davri: {doc_data['semester']}",
                        f"Bosqich: {doc_data['course_year']}",
                        doc_data['description'],
                    ],
                )
                doc.file.save(f"hujjat_{idx}.pdf", ContentFile(pdf_bytes), save=True)

        # 8. Talabalar hayoti
        student_items_seed = [
            {
                'title': 'Algoritmik dasturlash va ICPC olimpiada to‘garagi',
                'slug': 'icpc-olimpiada-togarak',
                'category': 'club',
                'summary': 'Xalqaro ICPC va respublika dasturlash olimpiadalariga tayyorlovchi haftalik mashg‘ulotlar.',
                'content': 'Har hafta tajribali murabbiylar ishtirokida graf algoritmlari, dinamik dasturlash va murakkab masalalar yechiladi.',
                'schedule_or_date': 'Seshanba va Payshanba, 16:00',
                'coordinator': 'dots. Karimov S.U.',
                'location': 'B-bino, 305-kompyuter sinfi',
                'order': 1,
            },
            {
                'title': 'Muhammad al-Xorazmiy va Prezident nomli stipendiyalar tanlovi',
                'slug': 'nomdor-stipendiyalar-tanlovi',
                'category': 'scholarship',
                'summary': 'A’lo baholar, ilmiy maqolalar va startap loyihalar bilan ajralib turgan talabalar uchun grantlar.',
                'content': 'Nomzodlar hujjatlari fakultet ilmiy kengashi tomonidan ko‘rib chiqilib, universitet bosqichiga tavsiya etiladi.',
                'schedule_or_date': 'Har yili sentabr–oktabr oylari',
                'coordinator': 'Nazarov O.R.',
                'location': 'Fakultet dekanati',
                'order': 2,
            },
            {
                'title': '«Digital Future Hackathon 2026» g‘oliblari',
                'slug': 'digital-future-hackathon-goliblari',
                'category': 'achievement',
                'summary': 'Fakultetimizning 3-kurs talabalari jamoasi respublika hakatonida 1-o‘rinni egalladi.',
                'content': 'Jamoa tomonidan yaratilgan o‘zbek tilidagi nutqni matnga o‘giruvchi intellektual servis hakamlar tomonidan yuqori baholandi.',
                'schedule_or_date': '2026-yil oktabr',
                'coordinator': 'Dasturiy injiniring fakulteti',
                'location': 'Toshkent IT-Park',
                'order': 3,
            },
            {
                'title': '24/7 Talabalar kovorking va innovatsion loyihalar markazi',
                'slug': 'talabalar-kovorking-markazi',
                'category': 'campus',
                'summary': 'Startap jamoalari va mustaqil izlanishlar uchun tezkor internetli zamonaviy kovorking hududi.',
                'content': 'Talabalar ID-karta orqali jamoaviy uchrashuvlar va loyiha taqdimotlari uchun markazdan bepul foydalanishlari mumkin.',
                'schedule_or_date': 'Dushanba–Shanba, 08:00 – 22:00',
                'coordinator': 'Toshmatova G.E.',
                'location': 'B-bino, 1-qavat',
                'order': 4,
            },
        ]

        for item_data in student_items_seed:
            obj, _ = StudentLifeItem.objects.update_or_create(slug=item_data['slug'], defaults=item_data)
            if not obj.image:
                obj.image.save(
                    f"{item_data['slug']}.png",
                    ContentFile(make_banner_png(800, 460, '#163859', '#D97706', 'TALABALAR HAYOTI')),
                    save=True,
                )

        # 9. Ilmiy faoliyat
        science_seed = [
            {
                'title': 'O‘zbek tili uchun neyrotarmoqli semantik qidiruv va tahlil platformasi',
                'slug': 'ozbek-tili-semantik-qidiruv',
                'activity_type': 'project',
                'department': dept_objs['suniy-intellekt-kafedrasi'],
                'lead_researcher': 'prof. Rahmatullayev J.T.',
                'year': '2025–2027',
                'grant_code': 'AL-45261108',
                'journal_or_venue': 'Innovatsion rivojlanish agentligi amaliy granti',
                'summary': 'Davlat hujjatlari va ilmiy maqolalar korpusida o‘zbek tilidagi semantik qidiruvni avtomatlashtirish loyihasi.',
                'is_featured': True,
            },
            {
                'title': '«Zamonaviy dasturiy injiniring va sun’iy intellekt muammolari» xalqaro konferensiyasi',
                'slug': 'xalqaro-konferensiya-2026',
                'activity_type': 'conference',
                'department': dept_objs['dasturiy-injiniring-kafedrasi'],
                'lead_researcher': 'prof. Rustamov B.A.',
                'year': '2026',
                'grant_code': 'ISBN 978-9943-12-450-1',
                'journal_or_venue': 'Toshkent, TATU Asosiy majlislar zali',
                'summary': 'Xorijiy va mahalliy olimlar ishtirokidagi yillik ilmiy-amaliy anjuman materiallari to‘plami.',
                'is_featured': True,
            },
            {
                'title': 'Hybrid Intrusion Detection Model for Cloud-Native Microservices',
                'slug': 'hybrid-intrusion-detection-cloud',
                'activity_type': 'publication',
                'department': dept_objs['kiberxavfsizlik-kafedrasi'],
                'lead_researcher': 'dots. Xolmatov D.M., Karimov S.U.',
                'year': '2026',
                'grant_code': 'DOI: 10.1109/ACCESS.2026.00412',
                'journal_or_venue': 'IEEE Access (Scopus Q1)',
                'summary': 'Bulutli mikroservis muhitlarida real vaqt rejimida tarmoq anomaliyalarini aniqlashning gibrid usuli.',
                'is_featured': True,
            },
            {
                'title': 'Yuqori unumli hisoblash va Sun’iy intellekt ilmiy laboratoriyasi',
                'slug': 'ai-hpc-laboratoriyasi',
                'activity_type': 'lab',
                'department': dept_objs['suniy-intellekt-kafedrasi'],
                'lead_researcher': 'dots. Nazarov O.R.',
                'year': '2026',
                'grant_code': 'LAB-DIF-02',
                'journal_or_venue': 'B-bino, 410-laboratoriya',
                'summary': 'Magistrantlar va doktorantlar uchun zamonaviy GPU serverlar bilan jihozlangan tadqiqot laboratoriyasi.',
                'is_featured': False,
            },
        ]

        for idx, sci_data in enumerate(science_seed, start=1):
            obj, _ = ScientificActivity.objects.update_or_create(slug=sci_data['slug'], defaults=sci_data)
            if not obj.document_pdf:
                pdf_bytes = make_pdf_bytes(
                    sci_data['title'],
                    [
                        f"Yo'nalish: {obj.get_activity_type_display()}",
                        f"Mas'ul: {sci_data['lead_researcher']}",
                        f"Shifr/DOI: {sci_data['grant_code']}",
                        sci_data['summary'],
                    ],
                )
                obj.document_pdf.save(f"ilmiy_{idx}.pdf", ContentFile(pdf_bytes), save=True)

        # 10. Yangilik ruknlari va Yangiliklar / E'lonlar
        cats_seed = [
            ('Tadbirlar', 'Мероприятия', 'Events', 'tadbirlar', 1),
            ('Ochiq darslar', 'Открытые уроки', 'Open Lessons', 'ochiq-darslar', 2),
            ('Tanlovlar', 'Конкурсы', 'Competitions', 'tanlovlar', 3),
            ('O‘quv e’lonlari', 'Учебные объявления', 'Academic Announcements', 'oquv-elonlari', 4),
        ]
        cat_objs = {}
        for name, name_ru, name_en, slug, order in cats_seed:
            c, _ = NewsCategory.objects.update_or_create(
                slug=slug,
                defaults={'name': name, 'name_ru': name_ru, 'name_en': name_en, 'order': order},
            )
            cat_objs[slug] = c

        now = timezone.now()
        news_seed = [
            {
                'title': 'Dasturiy injiniring fakultetida yangi o‘quv yili uchun zamonaviy laboratoriyalar ishga tushirildi',
                'slug': 'yangi-laboratoriyalar-ishga-tushirildi',
                'category': cat_objs['tadbirlar'],
                'summary': 'Talabalarning amaliy ko‘nikmalarini oshirish maqsadida 60 ta zamonaviy ishchi stansiyaga ega ikkita yangi laboratoriya ochildi.',
                'content': (
                    '<p>Yangi o‘quv laboratoriyalari zamonaviy server infratuzilmasi, konteynerlashtirish muhiti va '
                    'dasturiy tizimlarni testlash uskunalari bilan jihozlandi.</p>'
                    '<ul><li><strong>60 ta</strong> zamonaviy ishchi stansiya</li>'
                    '<li><strong>Cloud &amp; DevOps</strong> amaliy stendlari</li>'
                    '<li>Hamkor IT-kompaniyalar mentorlik dasturlari</li></ul>'
                ),
                'published_at': now - timedelta(days=1),
                'is_featured': True,
                'is_announcement': False,
            },
            {
                'title': 'Sun’iy intellekt va kompyuter ko‘rishi mavzusida professor-o‘qituvchilar ochiq darsi bo‘lib o‘tdi',
                'slug': 'suniy-intellekt-ochiq-dars',
                'category': cat_objs['ochiq-darslar'],
                'summary': 'Sun’iy intellekt kafedrasi professori tomonidan transformator arxitekturalari bo‘yicha amaliy ochiq dars o‘tkazildi.',
                'content': (
                    '<p>Ochiq dars davomida talabalar PyTorch muhitida tasvirlarni tasniflash va neyron tarmoqlarni '
                    'optimallashtirish bo‘yicha real misollar ustida ishlashdi.</p>'
                ),
                'published_at': now - timedelta(days=4),
                'is_featured': True,
                'is_announcement': False,
            },
            {
                'title': 'Xalqaro dasturlash olimpiadasi mintaqaviy bosqichida fakultet jamoasi sovrindor bo‘ldi',
                'slug': 'xalqaro-olimpiada-sovrindori',
                'category': cat_objs['tanlovlar'],
                'summary': 'DIF-204 va DIF-301 guruhi talabalaridan iborat terma jamoa mintaqaviy musobaqada kumush medalni qo‘lga kiritdi.',
                'content': (
                    '<p>Musobaqa davomida jamoamiz 12 ta murakkab algoritmik masaladan 9 tasini belgilangan vaqt ichida '
                    'muvaffaqiyatli yechib, keyingi bosqich yo‘llanmasiga ega bo‘ldi.</p>'
                ),
                'published_at': now - timedelta(days=7),
                'is_featured': False,
                'is_announcement': False,
            },
            {
                'title': 'Digital Future Hackaton 2026 tanloviga ro‘yxatdan o‘tish boshlandi',
                'slug': 'digital-future-hackathon-2026',
                'category': cat_objs['tanlovlar'],
                'summary': 'Fakultet talabalari o‘rtasida 48 soatlik dasturlash va startap loyihalar tanlovi e’lon qilindi.',
                'content': (
                    '<p>G‘olib jamoalar fakultetning innovatsiya jamg‘armasi hamda hamkor IT-kompaniyalar tomonidan '
                    'pul mukofotlari va stajirovka yo‘llanmalari bilan taqdirlanadi.</p>'
                ),
                'published_at': now - timedelta(days=8),
                'is_featured': False,
                'is_announcement': False,
            },
            {
                'title': 'Kiberxavfsizlik asoslari bo‘yicha sanoat mutaxassislari ishtirokida ochiq mahorat darsi',
                'slug': 'kiberxavfsizlik-ochiq-mahorat-darsi',
                'category': cat_objs['ochiq-darslar'],
                'summary': 'Tarmoq trafigini tahlil qilish va veb-ilovalardagi zaifliklarni aniqlash bo‘yicha amaliy mashg‘ulot tashkil etildi.',
                'content': (
                    '<p>Mahorat darsida OWASP Top-10 zaifliklari, himoya mexanizmlari va real incidentlarni tahlil qilish '
                    'usullari ko‘rsatib berildi.</p>'
                ),
                'published_at': now - timedelta(days=10),
                'is_featured': False,
                'is_announcement': False,
            },
            {
                'title': 'IT-Karyera va bitiruvchilar yarmarkasi muvaffaqiyatli tashkil etildi',
                'slug': 'it-karyera-yarmarkasi-2026',
                'category': cat_objs['tadbirlar'],
                'summary': '25 dan ortiq yetakchi texnologik kompaniyalar fakultet talabalari uchun bo‘sh ish o‘rinlari va amaliyot taklif etdi.',
                'content': (
                    '<p>Yarmarka doirasida rezyume tayyorlash, texnik suhbatdan o‘tish va stajirovka dasturlariga '
                    'hujjat topshirish bo‘yicha sessiyalar o‘tkazildi.</p>'
                ),
                'published_at': now - timedelta(days=12),
                'is_featured': False,
                'is_announcement': False,
            },
            {
                'title': '2026–2027 o‘quv yili kuzgi semestri yakuniy nazorat imtihonlari jadvali tasdiqlandi',
                'slug': 'yakuniy-nazorat-jadvali-elon',
                'category': cat_objs['oquv-elonlari'],
                'summary': 'Barcha bakalavriat va magistratura talabalari diqqatiga: yakuniy nazoratlar HEMIS tizimi orqali jadval asosida o‘tkaziladi.',
                'content': (
                    '<p>Talabalar o‘z guruhlari kesimidagi aniq imtihon sanalari va auditoriyalar ro‘yxatini HEMIS shaxsiy '
                    'kabineti hamda portalning «Talabalar hayoti» bo‘limidan ko‘rishlari mumkin.</p>'
                ),
                'published_at': now - timedelta(days=2),
                'is_featured': False,
                'is_announcement': True,
                'is_urgent': True,
            },
            {
                'title': 'Magistratura va PhD bosqichi uchun ilmiy seminarlar grafigi e’lon qilindi',
                'slug': 'ilmiy-seminarlar-grafigi',
                'category': cat_objs['oquv-elonlari'],
                'summary': 'Har juma kuni soat 15:00 da fakultet kengashlar zalida kafedralararo ilmiy seminar o‘tkaziladi.',
                'content': (
                    '<p>Seminarda dissertatsiya mavzulari muhokamasi, zamonaviy tadqiqot usullari va xalqaro grantlarga '
                    'ariza topshirish bo‘yicha amaliy tavsiyalar beriladi.</p>'
                ),
                'published_at': now - timedelta(days=5),
                'is_featured': False,
                'is_announcement': True,
                'is_urgent': True,
            },
            {
                'title': 'O‘qishni ko‘chirish va tiklash masalalari bo‘yicha dekanat qabul kunlari',
                'slug': 'oqishni-kochirish-qabul-kunlari',
                'category': cat_objs['oquv-elonlari'],
                'summary': 'Talabalar va ota-onalar uchun dekanat mas’ullarining haftalik qabul jadvali bilan tanishing.',
                'content': (
                    '<p>Hujjatlar belgilangan tartibda Dushanba–Juma kunlari soat 14:00 dan 17:00 gacha B-bino 201-xonada qabul qilinadi.</p>'
                ),
                'published_at': now - timedelta(days=9),
                'is_featured': False,
                'is_announcement': True,
                'is_urgent': True,
            },
            {
                'title': '2–4-kurs talabalari uchun kredit-modul tizimi bo‘yicha qayta o‘zlashtirish muddati',
                'slug': 'qayta-ozlashtirish-muddati',
                'category': cat_objs['oquv-elonlari'],
                'summary': 'Akademik qarzdorligi mavjud talabalar HEMIS tizimi orqali ariza topshirishlari so‘raladi.',
                'content': '<p>Arizalar joriy oyning 25-sanasiga qadar dekanat tomonidan ko‘rib chiqiladi.</p>',
                'published_at': now - timedelta(days=3),
                'is_featured': False,
                'is_announcement': True,
                'is_urgent': True,
            },
            {
                'title': 'Bitiruv malakaviy ishi (BMI) mavzularini tasdiqlash jadvali',
                'slug': 'bmi-mavzularini-tasdiqlash',
                'category': cat_objs['oquv-elonlari'],
                'summary': '4-kurs talabalari kafedra mudirlari bilan kelishilgan holda BMI mavzularini rasmiylashtirishlari lozim.',
                'content': '<p>Tasdiqlangan mavzular va ilmiy rahbarlar ro‘yxati fakultet kengashida ko‘rib chiqiladi.</p>',
                'published_at': now - timedelta(days=6),
                'is_featured': False,
                'is_announcement': True,
                'is_urgent': True,
            },
        ]

        for idx, n_data in enumerate(news_seed, start=1):
            art, _ = NewsArticle.objects.update_or_create(slug=n_data['slug'], defaults=n_data)
            if not art.image:
                art.image.save(
                    f"news_{idx}.png",
                    ContentFile(make_banner_png(900, 500, '#0F2942', '#D97706', 'FAKULTET MATBUOT XIZMATI')),
                    save=False,
                )
            if n_data['is_announcement'] and not art.attachment_pdf:
                pdf_bytes = make_pdf_bytes(
                    n_data['title'],
                    [n_data['summary'], n_data['content']],
                )
                art.attachment_pdf.save(f"elon_{idx}.pdf", ContentFile(pdf_bytes), save=False)
            art.save()

        NewsCategory.objects.filter(
            slug__in=['akademik-hayot', 'ilm-fan', 'talabalar-yutuqlari', 'elonlar']
        ).delete()

        # 11. Talabalar hayoti 5 ta tab ma'lumotlari
        class_schedules_seed = [
            {'course_year': 1, 'study_mode': 'full_time', 'group_name': 'DI-11'},
            {'course_year': 1, 'study_mode': 'full_time', 'group_name': 'SI-11'},
            {'course_year': 2, 'study_mode': 'full_time', 'group_name': 'DI-21'},
            {'course_year': 2, 'study_mode': 'part_time', 'group_name': 'DI-22S'},
            {'course_year': 3, 'study_mode': 'full_time', 'group_name': 'AX-31'},
            {'course_year': 4, 'study_mode': 'evening', 'group_name': 'VT-41K'},
        ]
        for cs_data in class_schedules_seed:
            cs, _ = ClassSchedule.objects.update_or_create(
                group_name=cs_data['group_name'],
                defaults={
                    'course_year': cs_data['course_year'],
                    'study_mode': cs_data['study_mode'],
                    'is_active': True,
                },
            )
            if not cs.schedule_pdf:
                pdf_bytes = make_pdf_bytes(
                    f"{cs_data['group_name']} Dars jadvali",
                    [
                        f"Guruh: {cs_data['group_name']}",
                        f"Kurs: {cs_data['course_year']}-kurs",
                        'Dushanba: 08:30 - Algoritmlar, 10:00 - Ma\'lumotlar bazasi',
                        'Seshanba: 08:30 - Veb dasturlash, 10:00 - Kompyuter tarmoqlari',
                    ],
                )
                cs.schedule_pdf.save(
                    f"jadval_{cs_data['group_name'].lower()}.pdf",
                    ContentFile(pdf_bytes),
                    save=False,
                )
            cs.save()

        exam_schedules_seed = [
            {
                'group_name': 'DI-21',
                'subject_name': "Ma'lumotlar bazasi va SQL",
                'exam_type': 'final',
                'exam_date': date(2026, 6, 10),
                'exam_time': time(9, 0),
                'room_number': 'B-304',
                'examiner': 'Dots. B. Rustamov',
            },
            {
                'group_name': 'DI-11',
                'subject_name': 'Dasturlash asoslari (Python)',
                'exam_type': 'midterm',
                'exam_date': date(2026, 5, 18),
                'exam_time': time(10, 30),
                'room_number': 'A-210',
                'examiner': 'Katta o‘qituvchi S. Karimov',
            },
            {
                'group_name': 'SI-11',
                'subject_name': 'Chiziqli algebra va analitik geometriya',
                'exam_type': 'final',
                'exam_date': date(2026, 6, 12),
                'exam_time': time(14, 0),
                'room_number': 'B-108',
                'examiner': 'Prof. A. Toshmatov',
            },
            {
                'group_name': 'AX-31',
                'subject_name': 'Kriptografiya va axborot xavfsizligi',
                'exam_type': 'final',
                'exam_date': date(2026, 6, 15),
                'exam_time': time(9, 0),
                'room_number': 'C-402',
                'examiner': 'Dots. M. Abdullayeva',
            },
        ]
        for ex_data in exam_schedules_seed:
            ExamSchedule.objects.update_or_create(
                group_name=ex_data['group_name'],
                subject_name=ex_data['subject_name'],
                defaults=ex_data,
            )

        tutors_seed = [
            {
                'full_name': 'Normatov Azizbek Baxtiyorovich',
                'assigned_groups': 'DI-11, DI-12, DI-21',
                'phone': '+998 90 345 11 22',
                'telegram_username': '@azizbek_tyutor',
                'order': 1,
            },
            {
                'full_name': 'Qosimova Dilnoza Rustamovna',
                'assigned_groups': 'SI-11, SI-21, AX-31',
                'phone': '+998 91 512 44 88',
                'telegram_username': '@dilnoza_tyutor',
                'order': 2,
            },
            {
                'full_name': 'Tursunov Javohir Alisherovich',
                'assigned_groups': 'VT-41K, DI-22S, AX-21',
                'phone': '+998 93 778 09 10',
                'telegram_username': '@javohir_tyutor',
                'order': 3,
            },
        ]
        for idx, t_data in enumerate(tutors_seed, start=1):
            tutor, _ = Tutor.objects.update_or_create(
                full_name=t_data['full_name'],
                defaults=t_data,
            )
            if not tutor.photo:
                tutor.photo.save(
                    f'tutor_{idx}.png',
                    ContentFile(make_banner_png(400, 480, '#0F2942', '#D97706', 'TYUTOR')),
                    save=False,
                )
            tutor.save()

        talented_seed = [
            {
                'full_name': 'Sultonov Muhammadali Dilshod o‘g‘li',
                'course_year': 4,
                'achievement_type': 'president',
                'achievement_description': (
                    'O‘zbekiston Respublikasi Prezidenti davlat stipendiyasi sovrindori, '
                    'sun’iy intellekt va kompyuter ko‘rishi yo‘nalishida 6 ta ilmiy maqola muallifi.'
                ),
                'order': 1,
            },
            {
                'full_name': 'Ergasheva Madinabonu Shavkat qizi',
                'course_year': 3,
                'achievement_type': 'named',
                'achievement_description': (
                    'Beruniy nomidagi davlat stipendiyasi sohibasi, '
                    'kiberxavfsizlik bo‘yicha respublika ilmiy-amaliy tanlovi g‘olibasi.'
                ),
                'order': 2,
            },
            {
                'full_name': 'Xolmirzayev Jasurbek Ulug‘bek o‘g‘li',
                'course_year': 2,
                'achievement_type': 'olympiad',
                'achievement_description': (
                    'ICPC Markaziy Osiyo mintaqaviy bosqichi kumush medali sovrindori va '
                    'Respublika informatika olimpiadasi 1-o‘rin g‘olibi.'
                ),
                'order': 3,
            },
        ]
        for idx, ts_data in enumerate(talented_seed, start=1):
            ts, _ = TalentedStudent.objects.update_or_create(
                full_name=ts_data['full_name'],
                defaults=ts_data,
            )
            if not ts.photo:
                ts.photo.save(
                    f'talented_{idx}.png',
                    ContentFile(make_banner_png(400, 480, '#163859', '#D97706', 'STIPENDIAT')),
                    save=False,
                )
            ts.save()

        society, _ = StudentSociety.objects.update_or_create(
            leader_name='Abdurahmonov Bekzod Farhodovich',
            defaults={
                'title': 'Talabalar ilmiy jamiyati (TIJ)',
                'description': (
                    'Fakultet Talabalar ilmiy jamiyati (TIJ) iqtidorli talabalarni ilmiy-tadqiqot ishlariga jalb etish, '
                    'startap loyihalar, xakatonlar, ilmiy seminarlar va respublika olimpiadalariga tayyorgarlikni '
                    'muvofiqlashtiruvchi talabalar birlashmasidir.'
                ),
                'phone': '+998 90 888 22 33',
                'telegram_url': 'https://t.me/fakultet_tij',
                'is_active': True,
            },
        )
        if not society.leader_photo:
            society.leader_photo.save(
                'tij_leader.png',
                ContentFile(make_banner_png(400, 480, '#0F2942', '#D97706', 'TIJ SARDORI')),
                save=False,
            )
        society.save()

        # 12. Ilmiy faoliyat (/science) 4 ta blok ma'lumotlari
        conferences_seed = [
            {
                'title': 'Raqamli texnologiyalar va sun’iy intellekt muammolari — 2026 xalqaro ilmiy-amaliy anjumani',
                'event_date': date(2026, 12, 18),
                'submission_deadline': date(2026, 12, 10),
                'status': 'open',
            },
            {
                'title': 'Zamonaviy kiberxavfsizlik va tarmoq infratuzilmalari respublika konferensiyasi',
                'event_date': date(2026, 4, 24),
                'submission_deadline': date(2026, 4, 15),
                'status': 'closed',
            },
        ]
        for idx, c_data in enumerate(conferences_seed, start=1):
            conf, _ = Conference.objects.update_or_create(
                title=c_data['title'],
                defaults=c_data,
            )
            if not conf.info_letter_pdf:
                pdf_bytes = make_pdf_bytes(
                    c_data['title'],
                    [
                        f"O'tkazilish sanasi: {c_data['event_date']}",
                        f"Oxirgi muddat: {c_data['submission_deadline']}",
                        'Maqola talablari: IMRAD formati, 4-6 bet, IEEE uslubida adabiyotlar.',
                    ],
                )
                conf.info_letter_pdf.save(f'axborot_xati_{idx}.pdf', ContentFile(pdf_bytes), save=False)
            conf.save()

        clubs_seed = [
            {
                'name': 'AI & Data Science Lab',
                'department': dept_objs.get('suniy-intellekt-kafedrasi'),
                'supervisor': 'Prof. A. Toshmatov',
                'schedule_time': 'Seshanba va Payshanba, 15:00',
                'room_number': 'B-305',
            },
            {
                'name': 'CyberShield (CTF jamoasi)',
                'department': dept_objs.get('kiberxavfsizlik-kafedrasi'),
                'supervisor': 'Dots. M. Abdullayeva',
                'schedule_time': 'Chorshanba, 16:00',
                'room_number': 'C-204',
            },
            {
                'name': 'Full-Stack & Cloud Engineering',
                'department': dept_objs.get('dasturiy-injiniring-kafedrasi'),
                'supervisor': 'Katta o‘qituvchi S. Karimov',
                'schedule_time': 'Juma, 14:30',
                'room_number': 'A-312',
            },
        ]
        for cl_data in clubs_seed:
            ScientificClub.objects.update_or_create(
                name=cl_data['name'],
                defaults=cl_data,
            )

        projects_seed = [
            {
                'title': 'O‘zbek tili uchun neyron tarmoqqa asoslangan nutqni tanish va matnga aylantirish tizimi',
                'project_type': 'state_grant',
                'leader': 'Prof. A. Toshmatov',
                'years': '2024–2026',
                'abstract': (
                    'Davlat ilmiy-texnika dasturi doirasida o‘zbek tilining fonetik va morfologik xususiyatlarini '
                    'inobatga oluvchi ASR modelini ishlab chiqish va ochiq API shaklida joriy etish.'
                ),
            },
            {
                'title': 'Korporativ axborot tizimlarida nol-ishonch (Zero Trust) arxitekturasini joriy etish',
                'project_type': 'economic_contract',
                'leader': 'Dots. M. Abdullayeva',
                'years': '2025–2026',
                'abstract': (
                    'Sanoat korxonalari bilan tuzilgan xo‘jalik shartnomasi asosida ichki tarmoq trafigini '
                    'real vaqt rejimida tahlil qilish va anomal ulanishlarni bloklash moduli.'
                ),
            },
        ]
        for pr_data in projects_seed:
            ResearchProject.objects.update_or_create(
                title=pr_data['title'],
                defaults=pr_data,
            )

        publications_seed = [
            {
                'title': 'Algoritmlar va ma’lumotlar tuzilmasi (Darslik)',
                'pub_type': 'textbook',
                'authors': 'B. Rustamov, S. Karimov',
                'department': dept_objs.get('dasturiy-injiniring-kafedrasi'),
                'publish_year': 2025,
                'isbn': '978-9943-12-456-1',
            },
            {
                'title': 'Mashinaviy o‘qitish va chuqur neyron tarmoqlar asoslari',
                'pub_type': 'study_guide',
                'authors': 'A. Toshmatov, G. Toshmatova',
                'department': dept_objs.get('suniy-intellekt-kafedrasi'),
                'publish_year': 2026,
                'isbn': '978-9943-12-789-0',
            },
            {
                'title': 'Kriptografik protokollar va tarmoq xavfsizligi',
                'pub_type': 'monograph',
                'authors': 'M. Abdullayeva',
                'department': dept_objs.get('kiberxavfsizlik-kafedrasi'),
                'publish_year': 2024,
                'isbn': '978-9943-12-321-2',
            },
        ]
        for idx, pub_data in enumerate(publications_seed, start=1):
            pub, _ = Publication.objects.update_or_create(
                title=pub_data['title'],
                defaults=pub_data,
            )
            if not pub.cover_image:
                pub.cover_image.save(
                    f'pub_cover_{idx}.png',
                    ContentFile(make_banner_png(400, 560, '#0F2942', '#D97706', pub_data['pub_type'].upper())),
                    save=False,
                )
            if not pub.file_pdf:
                pdf_bytes = make_pdf_bytes(
                    pub_data['title'],
                    [
                        f"Mualliflar: {pub_data['authors']}",
                        f"Nashr yili: {pub_data['publish_year']}",
                        f"ISBN: {pub_data['isbn']}",
                    ],
                )
                pub.file_pdf.save(f'nashr_{idx}.pdf', ContentFile(pdf_bytes), save=False)
            pub.save()

        # 13. Aloqa bo'limi sozlamalari (ContactInfo)
        ContactInfo.objects.update_or_create(
            email='dif@tuit.uz',
            defaults={
                'building_address': 'Toshkent shahri, Yunusobod tumani, Amir Temur shoh ko‘chasi, 108-uy (B-bino)',
                'landmark': 'Bodomzor masjidi va TATU bosh o‘quv binosi ro‘parasi',
                'transport_info': 'Metro: Bodomzor bekati (3 daqiqa piyoda); Avtobuslar: 24, 38, 72, 93',
                'dean_phones': '+998 71 238 64 15, +998 71 238 64 20',
                'working_hours': 'Dushanba–Shanba, 08:30 – 18:00 (Tushlik: 13:00 – 14:00)',
                'telegram_channel_url': 'https://t.me/tuit_dif_official',
                'telegram_bot_url': 'https://t.me/tuit_dif_murojaat_bot',
                'map_iframe': 'https://maps.google.com/maps?q=41.3409,69.2867&z=15&output=embed',
                'is_active': True,
            },
        )

        self.stdout.write(
            self.style.SUCCESS(
                "Muvaffaqiyatli yakunlandi: fakultet sozlamalari, kafedralar, o'qituvchilar, "
                "ta'lim yo'nalishlari, PDF hujjatlar va yangiliklar bazaga yuklandi."
            )
        )
