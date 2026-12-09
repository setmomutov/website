"""Fakultet veb-portali marshrutlari, dinamik ma'lumotlar, HTMX va i18n testlari."""

import html as html_lib
import shutil
import tempfile

from django.core.management import call_command
from django.test import Client, TestCase, override_settings

from portal.models import (
    AcademicDocument,
    AcademicProgram,
    ContactInfo,
    ContactMessage,
    CurriculumSubject,
    Department,
    FacultySettings,
    NewsArticle,
    StudentAppeal,
)


class PortalIntegrationTests(TestCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.temp_media = tempfile.mkdtemp(prefix='portal_test_media_')
        cls.media_override = override_settings(MEDIA_ROOT=cls.temp_media)
        cls.media_override.enable()
        call_command('seed_data')

    @classmethod
    def tearDownClass(cls):
        cls.media_override.disable()
        shutil.rmtree(cls.temp_media, ignore_errors=True)
        super().tearDownClass()

    def setUp(self):
        self.client = Client()

    def test_all_eight_main_routes_return_200(self):
        routes = [
            '/',
            '/about',
            '/departments',
            '/programs',
            '/students',
            '/science',
            '/news',
            '/contact',
        ]
        for route in routes:
            response = self.client.get(route)
            self.assertEqual(response.status_code, 200, f'Route {route} failed with {response.status_code}')

    def test_layout_contains_topbar_navbar_and_footer_from_db(self):
        settings_obj = FacultySettings.objects.first()
        response = self.client.get('/')
        html = html_lib.unescape(response.content.decode('utf-8'))
        self.assertIn(settings_obj.faculty_name, html)
        self.assertIn(settings_obj.motto, html)
        self.assertIn(str(settings_obj.students_count), html)
        self.assertIn(f'{settings_obj.scientific_potential_percent}', html)
        self.assertIn('/students#schedule', html)
        self.assertIn('/contact#appeal', html)
        self.assertIn(settings_obj.hemis_url, html)
        self.assertIn(settings_obj.phone_dean, html)
        self.assertIn(settings_obj.telegram_url, html)
        for nav_url in ['/about', '/departments', '/programs', '/students', '/science', '/news', '/contact']:
            self.assertIn(f'href="{nav_url}"', html)
        self.assertEqual(NewsArticle.objects.filter(is_published=True, is_urgent=True).count(), 5)

    def test_detail_pages_return_200(self):
        dept = Department.objects.first()
        news = NewsArticle.objects.first()
        dept_res = self.client.get(f'/departments/{dept.slug}')
        self.assertEqual(dept_res.status_code, 200)
        dept_body = html_lib.unescape(dept_res.content.decode('utf-8'))
        self.assertIn('Google Scholar', dept_body)
        self.assertIn('Scopus', dept_body)
        self.assertIn('Bakalavriat', dept_body)
        self.assertIn('Magistratura', dept_body)

        htmx_prof = self.client.get(f'/departments/{dept.slug}?position=professor', HTTP_HX_REQUEST='true')
        self.assertEqual(htmx_prof.status_code, 200)
        self.assertIn('Professor', htmx_prof.content.decode('utf-8'))

        self.assertEqual(self.client.get(news.get_absolute_url()).status_code, 200)

    def test_about_page_renders_timeline_dean_office_council_and_org_chart(self):
        res = self.client.get('/about')
        self.assertEqual(res.status_code, 200)
        body = html_lib.unescape(res.content.decode('utf-8'))
        self.assertIn('2013', body)
        self.assertIn('Qodirov Jasur Shuxratovich', body)
        self.assertIn('B-bino, 201-xona', body)
        self.assertIn('Kengash raisi', body)
        self.assertIn('Tyutorlar guruhi', body)
        self.assertIn('Talabalar kengashi', body)

    def test_htmx_filters_return_partials(self):
        res_dept = self.client.get('/departments?q=Sun', HTTP_HX_REQUEST='true')
        self.assertEqual(res_dept.status_code, 200)
        body = res_dept.content.decode('utf-8')
        self.assertIn('intellekt', body)

        res_docs = self.client.get('/programs?target=documents&doc_type=schedule', HTTP_HX_REQUEST='true')
        self.assertEqual(res_docs.status_code, 200)
        self.assertIn('dars jadvali', res_docs.content.decode('utf-8').lower())

        res_sci = self.client.get('/science?type=publication', HTTP_HX_REQUEST='true')
        self.assertEqual(res_sci.status_code, 200)
        self.assertIn('IEEE Access', res_sci.content.decode('utf-8'))

    def test_contact_form_saves_to_db(self):
        response = self.client.post(
            '/contact',
            data={
                'full_name': 'Dilshod Alimov',
                'status_or_group': 'DI-21 guruh talabasi',
                'contact': '+998901234567',
                'topic': 'schedule',
                'message': 'Kuzgi semestr dars jadvalini qayerdan yuklab olsam bo‘ladi?',
            },
            HTTP_HX_REQUEST='true',
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(StudentAppeal.objects.count(), 1)
        appeal = StudentAppeal.objects.first()
        self.assertEqual(appeal.status, 'new')
        self.assertEqual(appeal.topic, 'schedule')
        self.assertIn('muvaffaqiyatli', response.content.decode('utf-8').lower())

    def test_contact_page_renders_contact_info_and_validation(self):
        res = self.client.get('/contact')
        self.assertEqual(res.status_code, 200)
        body = html_lib.unescape(res.content.decode('utf-8'))
        info = ContactInfo.objects.first()
        self.assertIn(info.building_address, body)
        self.assertIn(info.telegram_bot_url, body)
        self.assertIn('<iframe', body)

        bad_res = self.client.post(
            '/contact',
            data={
                'full_name': 'Al',
                'status_or_group': 'DI-21',
                'contact': '123',
                'topic': 'schedule',
                'message': 'Qisqa',
            },
            HTTP_HX_REQUEST='true',
        )
        self.assertEqual(bad_res.status_code, 200)
        self.assertEqual(StudentAppeal.objects.count(), 0)
        self.assertIn('kamida 10 ta', html_lib.unescape(bad_res.content.decode('utf-8')))

    def test_language_switcher_updates_ui_and_db_content(self):
        self.client.post('/i18n/setlang/', {'language': 'en', 'next': '/'})
        res_en = self.client.get('/')
        self.assertIn('Faculty of Software Engineering', res_en.content.decode('utf-8'))
        self.assertIn('Departments', res_en.content.decode('utf-8'))

    def test_seeded_pdf_files_exist(self):
        doc = AcademicDocument.objects.first()
        self.assertTrue(doc.file.storage.exists(doc.file.name))

    # ----- Yangi testlar: Ta'lim yo'nalishlari bo'limi -----

    def test_programs_page_has_degree_and_mode_filters(self):
        """Programs sahifasida Bakalavriat/Magistratura tablari va ta'lim shakli filtrlari bor."""
        res = self.client.get('/programs')
        self.assertEqual(res.status_code, 200)
        body = res.content.decode('utf-8')
        self.assertIn('degree=bachelor', body)
        self.assertIn('degree=master', body)
        self.assertIn('full_time', body)
        self.assertIn('part_time', body)
        self.assertIn('evening', body)

    def test_programs_htmx_degree_filter(self):
        """HTMX filtri orqali faqat bakalavriat yo'nalishlari qaytishi."""
        res = self.client.get('/programs?degree=bachelor', HTTP_HX_REQUEST='true')
        self.assertEqual(res.status_code, 200)
        body = res.content.decode('utf-8')
        self.assertIn('60610600', body)  # Dasturiy injiniring bakalavriat
        self.assertNotIn('70610601', body)  # Magistratura yo'q

    def test_programs_htmx_master_filter(self):
        """HTMX filtri orqali faqat magistratura yo'nalishlari qaytishi."""
        res = self.client.get('/programs?degree=master', HTTP_HX_REQUEST='true')
        self.assertEqual(res.status_code, 200)
        body = res.content.decode('utf-8')
        self.assertIn('70610601', body)
        self.assertNotIn('60610600', body)

    def test_program_detail_page_shows_curriculum_semesters(self):
        """Ta'lim yo'nalishi batafsil sahifasida semestrlar bo'yicha o'quv reja jadvali ko'rinadi."""
        prog = AcademicProgram.objects.filter(slug='60610600-dasturiy-injiniring').first()
        self.assertIsNotNone(prog)
        res = self.client.get(f'/programs/{prog.slug}/')
        self.assertEqual(res.status_code, 200)
        body = html_lib.unescape(res.content.decode('utf-8'))
        # Semestr raqamlari
        self.assertIn('1-semestr', body)
        self.assertIn('8-semestr', body)
        # Fan nomlari
        self.assertIn('Informatika va dasturlash asoslari', body)
        self.assertIn('Bitiruv malakaviy ishi (BMI)', body)
        # ECTS ko'rsatkichi
        self.assertIn('ECTS', body)

    def test_program_detail_shows_qualification_requirements(self):
        """Batafsil sahifada malaka talablari bloki ko'rinadi."""
        prog = AcademicProgram.objects.filter(slug='60610600-dasturiy-injiniring').first()
        res = self.client.get(f'/programs/{prog.slug}/')
        body = html_lib.unescape(res.content.decode('utf-8'))
        self.assertIn('malaka talablari', body.lower())
        self.assertIn('dasturiy mahsulotlar hayotiy tsikli', body)

    def test_program_detail_shows_career_positions_and_partners(self):
        """Batafsil sahifada karyera imkoniyatlari va hamkor tashkilotlar bloki ko'rinadi."""
        prog = AcademicProgram.objects.filter(slug='60610600-dasturiy-injiniring').first()
        res = self.client.get(f'/programs/{prog.slug}/')
        body = html_lib.unescape(res.content.decode('utf-8'))
        # Lavozimlar
        self.assertIn('Backend dasturchi', body)
        self.assertIn('DevOps muhandis', body)
        # Hamkor tashkilotlar
        self.assertIn('EPAM Systems', body)
        self.assertIn('IT Park Toshkent', body)

    def test_program_detail_shows_syllabus_download_button(self):
        """Batafsil sahifada PDF yuklab olish tugmasi mavjud."""
        prog = AcademicProgram.objects.filter(slug='60610600-dasturiy-injiniring').first()
        res = self.client.get(f'/programs/{prog.slug}/')
        body = res.content.decode('utf-8')
        self.assertIn('Sillabusni yuklab olish', body)
        self.assertIn('.pdf', body)

    def test_curriculum_subjects_created_in_db(self):
        """Seed skript CurriculumSubject yozuvlarini bazaga yozgan."""
        prog = AcademicProgram.objects.filter(slug='60610600-dasturiy-injiniring').first()
        subjects = CurriculumSubject.objects.filter(program=prog)
        self.assertGreater(subjects.count(), 20)
        # 8 ta semestr bo'lishi kerak
        semester_set = set(subjects.values_list('semester', flat=True))
        self.assertIn(1, semester_set)
        self.assertIn(8, semester_set)

    # ----- Yangi testlar: Talabalar hayoti 5 ta tab -----

    def test_students_page_renders_all_five_tabs_from_db(self):
        res = self.client.get('/students')
        self.assertEqual(res.status_code, 200)
        body = html_lib.unescape(res.content.decode('utf-8'))
        # 5 ta tab nomlari
        self.assertIn('1. Dars jadvallari', body)
        self.assertIn('2. Imtihon grafiklari', body)
        self.assertIn('3. Tyutorlar ro‘yxati', body)
        self.assertIn('4. Nomdor stipendiatlar', body)
        self.assertIn('5. Talabalar ilmiy jamiyati', body)
        # Bazadagi ma'lumotlar
        self.assertIn('DI-21', body)
        self.assertIn("Ma'lumotlar bazasi va SQL", body)
        self.assertIn('Normatov Azizbek Baxtiyorovich', body)
        self.assertIn('https://t.me/azizbek_tyutor', body)
        self.assertIn('Sultonov Muhammadali Dilshod o‘g‘li', body)
        self.assertIn('Abdurahmonov Bekzod Farhodovich', body)
        self.assertIn('https://t.me/fakultet_tij', body)

    def test_students_htmx_filters_schedules_and_exams(self):
        res_sched = self.client.get('/students?section=schedules&course=2', HTTP_HX_REQUEST='true')
        self.assertEqual(res_sched.status_code, 200)
        sched_body = html_lib.unescape(res_sched.content.decode('utf-8'))
        self.assertIn('DI-21', sched_body)
        self.assertNotIn('AX-31', sched_body)

        res_exam = self.client.get('/students?section=exams&exam_q=AX-31', HTTP_HX_REQUEST='true')
        self.assertEqual(res_exam.status_code, 200)
        exam_body = html_lib.unescape(res_exam.content.decode('utf-8'))
        self.assertIn('Kriptografiya', exam_body)
        self.assertNotIn("Ma'lumotlar bazasi va SQL", exam_body)

    # ----- Yangi testlar: Ilmiy faoliyat (/science) 4 ta blok -----

    def test_science_page_renders_all_four_blocks_from_db(self):
        res = self.client.get('/science')
        self.assertEqual(res.status_code, 200)
        body = html_lib.unescape(res.content.decode('utf-8'))
        # 1. Konferensiyalar
        self.assertIn('Qabul ochiq', body)
        self.assertIn('Yakunlangan', body)
        self.assertIn('Axborot xatini yuklab olish', body)
        # 2. Ilmiy to'garaklar
        self.assertIn('AI & Data Science Lab', body)
        self.assertIn('B-305', body)
        # 3. Tadqiqot loyihalari
        self.assertIn('Davlat granti', body)
        self.assertIn("Xo'jalik shartnomasi", body)
        # 4. Darslik va o'quv qo'llanmalar arxivi
        self.assertIn('Algoritmlar va ma’lumotlar tuzilmasi (Darslik)', body)
        self.assertIn('978-9943-12-456-1', body)

    def test_science_publications_htmx_search_and_dept_filter(self):
        res_q = self.client.get('/science?section=publications&pub_q=Kriptografik', HTTP_HX_REQUEST='true')
        self.assertEqual(res_q.status_code, 200)
        q_body = html_lib.unescape(res_q.content.decode('utf-8'))
        self.assertIn('Kriptografik protokollar', q_body)
        self.assertNotIn('Algoritmlar va ma’lumotlar tuzilmasi', q_body)

        res_dept = self.client.get(
            '/science?section=publications&pub_dept=suniy-intellekt-kafedrasi',
            HTTP_HX_REQUEST='true',
        )
        self.assertEqual(res_dept.status_code, 200)
        dept_body = html_lib.unescape(res_dept.content.decode('utf-8'))
        self.assertIn('Mashinaviy o‘qitish', dept_body)
        self.assertNotIn('Kriptografik protokollar', dept_body)

    # ----- Yangi testlar: Yangiliklar va E'lonlar (/news va /news/<slug>) -----

    def test_news_page_renders_urgent_panel_categories_and_pagination_9(self):
        res = self.client.get('/news')
        self.assertEqual(res.status_code, 200)
        body = html_lib.unescape(res.content.decode('utf-8'))
        # Tezkor e'lonlar paneli
        self.assertIn("Tezkor o'quv e'lonlari", body)
        self.assertIn('Tezkor e’lon', body)
        # 4 ta kategoriya tugmalari
        for cat_name in ['Tadbirlar', 'Ochiq darslar', 'Tanlovlar', 'O‘quv e’lonlari']:
            self.assertIn(cat_name, body)
        # Har sahifada 9 tadan + 2-sahifa mavjud
        self.assertEqual(len(res.context['page_obj']), 9)
        self.assertTrue(res.context['page_obj'].has_next())

        res_p2 = self.client.get('/news?page=2', HTTP_HX_REQUEST='true')
        self.assertEqual(res_p2.status_code, 200)
        self.assertEqual(len(res_p2.context['page_obj']), 2)

    def test_news_htmx_category_filter_and_search(self):
        res_cat = self.client.get('/news?category=tanlovlar', HTTP_HX_REQUEST='true')
        self.assertEqual(res_cat.status_code, 200)
        cat_body = html_lib.unescape(res_cat.content.decode('utf-8'))
        self.assertIn('Digital Future Hackaton 2026', cat_body)
        self.assertNotIn('yangi o‘quv yili uchun zamonaviy laboratoriyalar', cat_body)

        res_q = self.client.get('/news?q=kiberxavfsizlik', HTTP_HX_REQUEST='true')
        self.assertEqual(res_q.status_code, 200)
        q_body = html_lib.unescape(res_q.content.decode('utf-8'))
        self.assertIn('Kiberxavfsizlik asoslari', q_body)

    def test_news_detail_increments_views_and_renders_sidebar(self):
        art = NewsArticle.objects.get(slug='yangi-laboratoriyalar-ishga-tushirildi')
        initial_views = art.views_count
        res = self.client.get(art.get_absolute_url())
        self.assertEqual(res.status_code, 200)
        body = html_lib.unescape(res.content.decode('utf-8'))
        self.assertIn('So‘nggi boshqa yangiliklar', body)
        self.assertIn('<li><strong>60 ta</strong>', body)
        art.refresh_from_db()
        self.assertEqual(art.views_count, initial_views + 1)


class FastMediaUploadTests(TestCase):
    """Admin panelidagi tezkor rasm/PDF yuklash mexanizmi testlari."""

    def setUp(self):
        from django.contrib.auth import get_user_model

        User = get_user_model()
        self.staff_user = User.objects.create_superuser(
            username='admin_media_test',
            email='admin@example.com',
            password='testpassword123',
        )

    def test_presign_pdf_requires_staff(self):
        res = self.client.post(
            '/admin-api/presign-pdf/',
            data='{"filename":"doc.pdf","file_size":1024}',
            content_type='application/json',
        )
        self.assertEqual(res.status_code, 302)

    def test_presign_pdf_rejects_oversized_and_non_pdf(self):
        self.client.force_login(self.staff_user)
        res_ext = self.client.post(
            '/admin-api/presign-pdf/',
            data='{"filename":"malware.exe","file_size":1024}',
            content_type='application/json',
        )
        self.assertEqual(res_ext.status_code, 400)

        res_big = self.client.post(
            '/admin-api/presign-pdf/',
            data=f'{{"filename":"huge.pdf","file_size":{26 * 1024 * 1024}}}',
            content_type='application/json',
        )
        self.assertEqual(res_big.status_code, 400)

    def test_presign_pdf_local_mode_returns_direct_upload_false(self):
        from django.test import override_settings

        self.client.force_login(self.staff_user)
        with override_settings(USE_SUPABASE_STORAGE=False):
            res = self.client.post(
                '/admin-api/presign-pdf/',
                data='{"filename":"Dars Jadvali.pdf","file_size":102400,"upload_to":"documents/schedules/"}',
                content_type='application/json',
            )
        self.assertEqual(res.status_code, 200)
        payload = res.json()
        self.assertFalse(payload['direct_upload'])
        self.assertTrue(payload['object_key'].startswith('documents/schedules/dars-jadvali_'))
        self.assertTrue(payload['object_key'].endswith('.pdf'))

    def test_presign_pdf_supabase_mode_returns_presigned_url(self):
        from unittest.mock import MagicMock, patch
        from django.test import override_settings

        self.client.force_login(self.staff_user)
        mock_s3 = MagicMock()
        mock_s3.generate_presigned_url.return_value = 'https://example.supabase.co/presigned-put'

        with override_settings(
            USE_SUPABASE_STORAGE=True,
            AWS_ACCESS_KEY_ID='key',
            AWS_SECRET_ACCESS_KEY='secret',
            AWS_S3_ENDPOINT_URL='https://proj.supabase.co/storage/v1/s3',
            AWS_STORAGE_BUCKET_NAME='media',
            MEDIA_URL='https://proj.supabase.co/storage/v1/object/public/media/',
        ):
            with patch('boto3.client', return_value=mock_s3):
                res = self.client.post(
                    '/admin-api/presign-pdf/',
                    data='{"filename":"Sillabus.pdf","file_size":2048000,"upload_to":"documents/academic/"}',
                    content_type='application/json',
                )
        self.assertEqual(res.status_code, 200)
        payload = res.json()
        self.assertTrue(payload['direct_upload'])
        self.assertEqual(payload['presigned_url'], 'https://example.supabase.co/presigned-put')
        self.assertTrue(payload['object_key'].startswith('documents/academic/sillabus_'))
        self.assertTrue(payload['public_url'].startswith('https://proj.supabase.co/storage/v1/object/public/media/'))

    def test_admin_media_and_direct_pdf_field_accepts_key(self):
        from django.contrib import admin as django_admin
        from django.test import RequestFactory
        from portal.admin import AcademicDocumentAdmin
        from portal.models import AcademicDocument

        ma = AcademicDocumentAdmin(AcademicDocument, django_admin.site)
        self.assertIn('admin/js/fast_media_upload.js', ma.media._js)

        req = RequestFactory().get('/admin/portal/academicdocument/add/')
        req.user = self.staff_user
        form_cls = ma.get_form(request=req)
        form = form_cls(
            data={
                'title': 'Test Hujjat',
                'doc_type': 'syllabus',
                'semester': '1-semestr',
                'course_year': 1,
                'published_at': '2026-12-09',
                'is_active': True,
                'file__direct_key': 'documents/academic/test_1234abcd.pdf',
            },
            files={},
        )
        self.assertTrue(form.is_valid(), form.errors)
        self.assertEqual(form.cleaned_data['file'], 'documents/academic/test_1234abcd.pdf')
