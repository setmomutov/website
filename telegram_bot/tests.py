from datetime import date, time
import os
from unittest.mock import AsyncMock, MagicMock, patch

from aiogram.types import URLInputFile
from django.core.cache import cache
from django.test import TestCase

from portal.models import (
    AcademicProgram,
    Conference,
    ContactInfo,
    Department,
    ExamSchedule,
    FacultyMember,
    FacultySettings,
    NewsArticle,
    Publication,
    ResearchProject,
    ScientificClub,
    StudentAppeal,
    StudentLifeItem,
    Tutor,
)
from telegram_bot.bot.keyboards import main_menu_keyboard
from telegram_bot.bot.loader import get_dispatcher, get_webhook_secret
from telegram_bot.bot.services import (
    create_student_appeal,
    get_conference_detail,
    get_conferences_page,
    get_contact_info,
    get_department_detail,
    get_departments,
    get_exam_schedules_page,
    get_faculty_overview,
    get_news_detail,
    get_news_page,
    get_or_create_user,
    get_program_detail,
    get_programs_by_level,
    get_publication_detail,
    get_publications_page,
    get_research_project_detail,
    get_research_projects_page,
    get_scientific_clubs,
    get_staff_page,
    get_student_life_detail,
    get_student_life_page,
    get_tutors,
    set_user_language,
)
from telegram_bot.bot.texts import t
from telegram_bot.bot.utils import _resolve_document_filename, send_pdf_document
from telegram_bot.models import TelegramUser


class TelegramBotPart1Tests(TestCase):
    def setUp(self):
        cache.clear()

    def test_dispatcher_creates_with_routers(self):
        dp = get_dispatcher()
        router_names = [r.name for r in dp.sub_routers]
        self.assertIn('faculty', router_names)
        self.assertIn('academic', router_names)
        self.assertIn('students', router_names)
        self.assertIn('news_science', router_names)
        self.assertIn('contact_appeal', router_names)
        self.assertIn('start', router_names)

    def test_keyboards_and_texts(self):
        kb = main_menu_keyboard('uz')
        self.assertEqual(len(kb.keyboard), 4)
        self.assertIn('Fakultet haqida', t('uz', 'btn_faculty'))

    async def test_user_and_faculty_services(self):
        user = await get_or_create_user(123456789, 'testuser', 'Test User')
        self.assertEqual(user.telegram_id, 123456789)
        await set_user_language(123456789, 'ru')
        refreshed = await TelegramUser.objects.aget(telegram_id=123456789)
        self.assertEqual(refreshed.language, 'ru')

        await FacultySettings.objects.acreate(
            university_name='TUIT',
            faculty_name='Dasturiy injiniring',
            hero_subtitle='Test subtitle',
            dean_welcome_title='Salom',
            dean_welcome_text='Matn',
            dean_name='A. Karimov',
            dean_position='Dekan',
        )
        overview, url = await get_faculty_overview('uz')
        self.assertIn('Dasturiy injiniring', overview)
        self.assertEqual(url, 'https://tuit.uz')

    async def test_part2_academic_services(self):
        dept = await Department.objects.acreate(
            name='Dasturiy injiniring kafedrasi',
            code='DI-01',
            short_description='Kafedra tavsifi',
            description="To'liq tavsif",
            head_name='B. Alimov',
            head_degree='PhD, dotsent',
        )
        depts = await get_departments('uz')
        self.assertEqual(len(depts), 1)
        detail = await get_department_detail(dept.id, 'uz')
        self.assertEqual(detail['head_name'], 'B. Alimov')

        await FacultyMember.objects.acreate(
            full_name='S. Valiyev',
            position='Dotsent',
            academic_degree='PhD',
            department=dept,
        )
        staff_items, has_prev, has_next = await get_staff_page(0, 6, 'uz')
        self.assertEqual(len(staff_items), 1)
        self.assertFalse(has_prev)
        self.assertFalse(has_next)

        prog = await AcademicProgram.objects.acreate(
            code='60610100',
            name='Kompyuter injiniringi',
            degree_level='bachelor',
            department=dept,
            description="Yo'nalish tavsifi",
        )
        progs = await get_programs_by_level('bachelor', 'uz')
        self.assertEqual(len(progs), 1)
        prog_detail = await get_program_detail(prog.id, 'uz')
        self.assertEqual(prog_detail['code'], '60610100')

    async def test_part3_student_services(self):
        await ExamSchedule.objects.acreate(
            group_name='DI-21',
            subject_name='Algoritmlar',
            exam_date=date(2026, 12, 20),
            exam_time=time(10, 0),
            room_number='A-204',
            examiner='Prof. Karimov',
        )
        exams, _, _ = await get_exam_schedules_page(0, 6, 'uz')
        self.assertEqual(len(exams), 1)
        self.assertEqual(exams[0]['group'], 'DI-21')

        await Tutor.objects.acreate(
            full_name='M. Toshmatova',
            assigned_groups='DI-21, DI-22',
            phone='+998901234567',
            telegram_username='@mtoshmatova',
        )
        tutors = await get_tutors()
        self.assertEqual(len(tutors), 1)
        self.assertEqual(tutors[0]['tg_username'], 'mtoshmatova')

        life_item = await StudentLifeItem.objects.acreate(
            title='RoboClub',
            summary='Robototexnika',
            content='Haftada ikki marta',
        )
        items, _, _ = await get_student_life_page(0, 6, 'uz')
        self.assertEqual(len(items), 1)
        detail = await get_student_life_detail(life_item.id, 'uz')
        self.assertEqual(detail['title'], 'RoboClub')

    def test_webhook_and_health_endpoints(self):
        self.assertIs(get_dispatcher(), get_dispatcher())

        health_resp = self.client.get('/telegram/health/')
        self.assertEqual(health_resp.status_code, 200)
        self.assertEqual(health_resp.json()['status'], 'ok')

        with patch.dict(os.environ, {'TELEGRAM_BOT_TOKEN': '12345:TEST_TOKEN'}):
            forbidden = self.client.post(
                '/telegram/webhook/',
                data='{}',
                content_type='application/json',
                HTTP_X_TELEGRAM_BOT_API_SECRET_TOKEN='wrong-secret',
            )
            self.assertEqual(forbidden.status_code, 403)

            with patch('telegram_bot.views._feed_update') as mock_feed:
                ok_resp = self.client.post(
                    '/telegram/webhook/',
                    data='{"update_id": 1}',
                    content_type='application/json',
                    HTTP_X_TELEGRAM_BOT_API_SECRET_TOKEN=get_webhook_secret(),
                )
                self.assertEqual(ok_resp.status_code, 200)
                self.assertTrue(ok_resp.json()['ok'])
                mock_feed.assert_called_once()

    async def test_part4_news_and_science_services(self):
        article = await NewsArticle.objects.acreate(
            title='Yangi laboratoriya ochildi',
            summary='Qisqa mazmun',
            content="Batafsil ma'lumot",
            is_announcement=True,
        )
        news_items, _, _ = await get_news_page('ann', 0, 6, 'uz')
        self.assertEqual(len(news_items), 1)
        news_detail = await get_news_detail(article.id, 'uz')
        self.assertEqual(news_detail['title'], 'Yangi laboratoriya ochildi')

        conf = await Conference.objects.acreate(
            title='AI Conference 2026',
            event_date=date(2026, 12, 25),
            submission_deadline=date(2026, 12, 15),
        )
        confs, _, _ = await get_conferences_page(0, 6, 'uz')
        self.assertEqual(len(confs), 1)
        conf_detail = await get_conference_detail(conf.id, 'uz')
        self.assertEqual(conf_detail['title'], 'AI Conference 2026')

        proj = await ResearchProject.objects.acreate(
            title='Smart Campus',
            leader='Prof. Xolmatov',
            years='2025-2027',
            abstract='Loyiha annotatsiyasi',
        )
        projs, _, _ = await get_research_projects_page(0, 6, 'uz')
        self.assertEqual(len(projs), 1)
        proj_detail = await get_research_project_detail(proj.id, 'uz')
        self.assertEqual(proj_detail['leader'], 'Prof. Xolmatov')

        pub = await Publication.objects.acreate(
            title='Python asoslari',
            authors='A. Karimov',
            publish_year=2026,
        )
        pubs, _, _ = await get_publications_page(0, 6, 'uz')
        self.assertEqual(len(pubs), 1)
        pub_detail = await get_publication_detail(pub.id, 'uz')
        self.assertEqual(pub_detail['year'], 2026)

        await ScientificClub.objects.acreate(
            name='Data Science Club',
            supervisor='D. Rustamov',
            schedule_time='Chorshanba 15:00',
            room_number='B-102',
        )
        clubs = await get_scientific_clubs('uz')
        self.assertEqual(len(clubs), 1)
        self.assertEqual(clubs[0]['room'], 'B-102')

    async def test_part5_contact_and_appeal_services(self):
        await ContactInfo.objects.acreate(
            building_address='Toshkent sh., Amir Temur 108',
            dean_phones='+998 71 238 64 15',
            email='dean@tuit.uz',
            working_hours='Dush-Shanba 09:00-18:00',
            telegram_channel_url='https://t.me/tsue_tf_official',
        )
        contact = await get_contact_info('uz')
        self.assertIsNotNone(contact)
        self.assertEqual(contact['email'], 'dean@tuit.uz')

        with patch('telegram_bot.bot.services.send_appeal_to_telegram') as mock_notify:
            appeal_id = await create_student_appeal(
                full_name='Azizbek Karimov',
                status_or_group='DI-21',
                contact='+998901112233',
                topic='schedule',
                message='Dars jadvali boyicha savol',
            )
            mock_notify.assert_called_once()
        saved = await StudentAppeal.objects.aget(id=appeal_id)
        self.assertEqual(saved.full_name, 'Azizbek Karimov')
        self.assertEqual(saved.topic, 'schedule')

        await set_user_language(987654321, 'en')
        self.assertEqual(cache.get('tg_lang:987654321'), 'en')

    async def test_send_pdf_document_preserves_original_filename(self):
        self.assertEqual(
            _resolve_document_filename('https://cdn.example.com/gu5AE5G1s7i_Vw', 'hujjat_1.pdf'),
            'hujjat_1.pdf',
        )
        self.assertEqual(
            _resolve_document_filename('https://cdn.example.com/gu5AE5G1s7i_Vw', None),
            'gu5AE5G1s7i_Vw.pdf',
        )

        callback = MagicMock()
        callback.answer = AsyncMock()
        callback.message = MagicMock()
        callback.message.answer_document = AsyncMock()

        await send_pdf_document(
            callback=callback,
            file_ref='https://cdn.example.com/gu5AE5G1s7i_Vw',
            caption='Test',
            lang='uz',
            filename='reja_2026.pdf',
        )

        callback.message.answer_document.assert_awaited_once()
        sent_doc = callback.message.answer_document.call_args.kwargs['document']
        self.assertIsInstance(sent_doc, URLInputFile)
        self.assertEqual(sent_doc.filename, 'reja_2026.pdf')
        callback.answer.assert_awaited_once()
