from datetime import date, time
import concurrent.futures
import os
from unittest.mock import AsyncMock, MagicMock, patch

from aiogram.fsm.state import State, StatesGroup
from aiogram.fsm.storage.base import StorageKey
from aiogram.types import ReplyKeyboardMarkup, URLInputFile
from django.core.cache import cache
from django.db import OperationalError
from django.test import TestCase

from portal.models import (
    AcademicProgram,
    ContactInfo,
    Department,
    ExamSchedule,
    FacultyMember,
    FacultySettings,
    StudentAppeal,
    StudentLifeItem,
    Tutor,
)
from telegram_bot.bot.keyboards import (
    appeal_topics_keyboard,
    departments_root_keyboard,
    faculty_menu_keyboard,
    language_keyboard,
    main_menu_keyboard,
    students_root_keyboard,
)
from telegram_bot.bot.db import db_sync_to_async
from telegram_bot.bot.loader import DjangoCacheStorage, get_dispatcher, get_webhook_secret
from telegram_bot.bot.services import (
    create_student_appeal,
    get_contact_info,
    get_department_detail,
    get_departments,
    get_exam_schedules_page,
    get_faculty_overview,
    get_or_create_user,
    get_program_detail,
    get_programs_by_level,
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
        self.assertNotIn('news_science', router_names)
        self.assertIn('contact_appeal', router_names)
        self.assertIn('start', router_names)

    def test_keyboards_and_texts(self):
        kb = main_menu_keyboard('uz')
        self.assertIsInstance(kb, ReplyKeyboardMarkup)
        self.assertEqual(len(kb.keyboard), 3)
        button_texts = [btn.text for row in kb.keyboard for btn in row]
        self.assertNotIn('📰 Yangiliklar', button_texts)
        self.assertNotIn('🔬 Ilmiy faoliyat', button_texts)
        self.assertIn('Fakultet haqida', t('uz', 'btn_faculty'))

        for sub_kb in (
            language_keyboard(),
            faculty_menu_keyboard('uz', has_website=True),
            departments_root_keyboard('uz'),
            students_root_keyboard('uz', has_hemis=True),
            appeal_topics_keyboard('uz'),
        ):
            self.assertIsInstance(sub_kb, ReplyKeyboardMarkup)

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

        message = MagicMock()
        message.answer_document = AsyncMock()

        await send_pdf_document(
            target=message,
            file_ref='https://cdn.example.com/gu5AE5G1s7i_Vw',
            caption='Test',
            lang='uz',
            filename='reja_2026.pdf',
        )

        message.answer_document.assert_awaited_once()
        sent_doc = message.answer_document.call_args.kwargs['document']
        self.assertIsInstance(sent_doc, URLInputFile)
        self.assertEqual(sent_doc.filename, 'reja_2026.pdf')

    def test_head_requests_omit_body_bytes(self):
        health_head = self.client.head('/telegram/health/')
        self.assertEqual(health_head.status_code, 200)
        self.assertEqual(health_head.content, b'')

        home_head = self.client.head('/')
        self.assertEqual(home_head.status_code, 200)
        self.assertEqual(home_head.content, b'')

    async def test_db_sync_to_async_retries_on_closed_connection(self):
        fake_conn = MagicMock()
        fake_conn.in_atomic_block = False

        attempts = {'count': 0}

        @db_sync_to_async
        def flaky_query():
            attempts['count'] += 1
            if attempts['count'] == 1:
                raise OperationalError('consuming input failed: SSL connection has been closed unexpectedly')
            return 'ok'

        with patch('telegram_bot.bot.db.connections.all', return_value=[fake_conn]):
            result = await flaky_query()

        self.assertEqual(result, 'ok')
        self.assertEqual(attempts['count'], 2)
        self.assertEqual(fake_conn.close_if_unusable_or_obsolete.call_count, 2)
        fake_conn.close.assert_called_once()

    async def test_django_cache_storage_persists_state_and_data(self):
        class SampleForm(StatesGroup):
            step1 = State()

        dp = get_dispatcher()
        self.assertIsInstance(dp.storage, DjangoCacheStorage)

        storage = DjangoCacheStorage()
        key = StorageKey(bot_id=1, chat_id=10, user_id=20)

        self.assertIsNone(await storage.get_state(key))
        self.assertEqual(await storage.get_data(key), {})

        await storage.set_state(key, SampleForm.step1)
        await storage.set_data(key, {'full_name': 'Ali'})
        await storage.update_data(key, {'topic': 'schedule'})

        # Boshqa worker / yangi storage instance ham shu holatni ko'rishi kerak
        other_worker_storage = DjangoCacheStorage()
        self.assertEqual(await other_worker_storage.get_state(key), SampleForm.step1.state)
        self.assertEqual(
            await other_worker_storage.get_data(key),
            {'full_name': 'Ali', 'topic': 'schedule'},
        )

        await other_worker_storage.set_state(key, None)
        await other_worker_storage.set_data(key, {})
        self.assertIsNone(await storage.get_state(key))
        self.assertEqual(await storage.get_data(key), {})

    def test_webhook_deduplication_and_timeout_handling(self):
        with patch.dict(os.environ, {'TELEGRAM_BOT_TOKEN': '12345:TEST_TOKEN'}):
            secret = get_webhook_secret()

            with patch('telegram_bot.views._feed_update') as mock_feed:
                for payload in ('{"update_id": 100}', '{"update_id": 100}'):
                    resp = self.client.post(
                        '/telegram/webhook/',
                        data=payload,
                        content_type='application/json',
                        HTTP_X_TELEGRAM_BOT_API_SECRET_TOKEN=secret,
                    )
                    self.assertEqual(resp.status_code, 200)
                    self.assertTrue(resp.json()['ok'])
                mock_feed.assert_called_once()

            with patch('telegram_bot.views._feed_update') as mock_feed:
                for payload in ('{"update_id": 0}', '{"update_id": 0}'):
                    resp = self.client.post(
                        '/telegram/webhook/',
                        data=payload,
                        content_type='application/json',
                        HTTP_X_TELEGRAM_BOT_API_SECRET_TOKEN=secret,
                    )
                    self.assertEqual(resp.status_code, 200)
                mock_feed.assert_called_once()

            with patch('telegram_bot.views._feed_update', side_effect=concurrent.futures.TimeoutError) as mock_feed:
                timeout_resp = self.client.post(
                    '/telegram/webhook/',
                    data='{"update_id": 200}',
                    content_type='application/json',
                    HTTP_X_TELEGRAM_BOT_API_SECRET_TOKEN=secret,
                )
                self.assertEqual(timeout_resp.status_code, 500)
                retry_resp = self.client.post(
                    '/telegram/webhook/',
                    data='{"update_id": 200}',
                    content_type='application/json',
                    HTTP_X_TELEGRAM_BOT_API_SECRET_TOKEN=secret,
                )
                self.assertEqual(retry_resp.status_code, 200)
                mock_feed.assert_called_once()

    def test_worker_runtime_cleans_up_old_loop_on_token_change(self):
        from telegram_bot import views as tg_views

        loop1, bot1 = tg_views._get_worker_runtime('11111:TOKEN_ONE')
        with patch.object(bot1.session, 'close', new=AsyncMock()) as mock_close:
            loop2, bot2 = tg_views._get_worker_runtime('22222:TOKEN_TWO')

        self.assertIsNot(loop1, loop2)
        self.assertIsNot(bot1, bot2)
        self.assertTrue(loop1.is_closed())
        mock_close.assert_awaited_once()

        # Testdan keyin joriy runtime'ni tozalab qo'yamiz
        with tg_views._worker_lock:
            tg_views._cleanup_worker_runtime(
                tg_views._worker_pid,
                os.getpid(),
                tg_views._worker_loop,
                tg_views._worker_thread,
                tg_views._worker_bot,
            )
            tg_views._worker_pid = None
            tg_views._worker_loop = None
            tg_views._worker_thread = None
            tg_views._worker_bot = None
            tg_views._worker_bot_token = None

    async def test_lang_saved_localized_on_language_selection(self):
        from telegram_bot.bot.handlers.start import on_language_selected
        from telegram_bot.bot.keyboards import LANG_BUTTONS

        for btn_text, expected_lang in LANG_BUTTONS.items():
            message = MagicMock()
            message.from_user = MagicMock(id=555001, username='languser', full_name='Lang User')
            message.text = btn_text
            message.answer = AsyncMock()
            state = MagicMock()
            state.clear = AsyncMock()

            await on_language_selected(message, state)

            state.clear.assert_awaited_once()
            first_reply = message.answer.await_args_list[0].args[0]
            self.assertEqual(first_reply, t(expected_lang, 'lang_saved'))

    async def test_invalid_choice_and_faculty_empty_state_clear(self):
        from telegram_bot.bot.handlers.academic import select_doc_type, select_program_level, show_department_detail
        from telegram_bot.bot.handlers.contact_appeal import AppealForm, appeal_non_text_message
        from telegram_bot.bot.handlers.faculty import show_faculty_overview
        from telegram_bot.bot.handlers.students import select_schedule_course, show_student_life_detail

        await set_user_language(555002, 'ru')

        # 1) Faculty overview bo'sh bo'lganda state tozalanishi
        msg_faculty = MagicMock()
        msg_faculty.from_user = MagicMock(id=555002)
        msg_faculty.answer = AsyncMock()
        state_faculty = MagicMock()
        state_faculty.clear = AsyncMock()
        await show_faculty_overview(msg_faculty, state_faculty)
        state_faculty.clear.assert_awaited_once()
        msg_faculty.answer.assert_awaited_once_with(t('ru', 'no_data'))

        # 2) Catch-all F.text handler'larda invalid_choice javobi
        for handler, state_data in (
            (show_department_detail, {'dept_map': {}}),
            (select_program_level, {}),
            (select_doc_type, {}),
            (select_schedule_course, {}),
            (show_student_life_detail, {'life_map': {}}),
        ):
            msg = MagicMock()
            msg.from_user = MagicMock(id=555002)
            msg.text = 'Noma\'lum matn'
            msg.answer = AsyncMock()
            state = MagicMock()
            state.get_data = AsyncMock(return_value=state_data)

            await handler(msg, state)
            msg.answer.assert_awaited_once_with(t('ru', 'invalid_choice'))

        # 3) Appeal form'da media/fayl xabarga matn so'rash javobi
        msg_media = MagicMock()
        msg_media.from_user = MagicMock(id=555002)
        msg_media.text = None
        msg_media.answer = AsyncMock()
        state_appeal = MagicMock()
        state_appeal.get_state = AsyncMock(return_value=AppealForm.full_name.state)

        await appeal_non_text_message(msg_media, state_appeal)
        msg_media.answer.assert_awaited_once()
        self.assertEqual(msg_media.answer.call_args.args[0], t('ru', 'appeal_text_only'))
        self.assertIsInstance(msg_media.answer.call_args.kwargs['reply_markup'], ReplyKeyboardMarkup)

    async def test_stage3_limits_escaping_username_and_unique_labels(self):
        from telegram_bot.bot.utils import build_unique_label_map, format_bounded_list

        # 1) format_bounded_list 4000 belgi chegarasi
        entries = ['X' * 1200 for _ in range(5)]
        bounded = format_bounded_list('Header', entries, 'uz')
        self.assertLessEqual(len(bounded), 4000)
        self.assertIn('…va yana 2 ta', bounded)

        # 2) send_pdf_document caption escape va 1024 belgi kesish
        msg = MagicMock()
        msg.answer_document = AsyncMock()
        long_raw = '<script>' + ('A' * 1100)
        await send_pdf_document(
            target=msg,
            file_ref='https://cdn.example.com/doc.pdf',
            caption=long_raw,
            lang='uz',
        )
        sent_caption = msg.answer_document.call_args.kwargs['caption']
        self.assertTrue(sent_caption.startswith('&lt;script&gt;'))
        self.assertEqual(len(sent_caption), 1024)
        self.assertTrue(sent_caption.endswith('...'))

        # 3) get_or_create_user username=None bo'lganda bo'sh qatorga yangilanishi
        await get_or_create_user(777001, 'olduser', 'Test User')
        await get_or_create_user(777001, None, 'Test User')
        refreshed = await TelegramUser.objects.aget(telegram_id=777001)
        self.assertEqual(refreshed.username, '')

        # 4) t() noto'g'ri format placeholderda yiqilmasligi
        self.assertEqual(t('uz', 'appeal_saved', wrong_key=1), t('uz', 'appeal_saved'))

        # 5) Takrorlangan tugma nomlarida ID saqlanib qolishi
        label_map = build_unique_label_map(
            [{'id': 10, 'name': 'Kafedra'}, {'id': 20, 'name': 'Kafedra'}],
            'name',
        )
        self.assertEqual(label_map, {'Kafedra': 10, 'Kafedra (#20)': 20})

    def test_texts_parity_and_placeholders_across_languages(self):
        import string
        from telegram_bot.bot.texts import TEXTS

        uz_keys = set(TEXTS['uz'].keys())
        ru_keys = set(TEXTS['ru'].keys())
        en_keys = set(TEXTS['en'].keys())
        self.assertEqual(uz_keys, ru_keys)
        self.assertEqual(uz_keys, en_keys)

        formatter = string.Formatter()
        for key in uz_keys:
            uz_fields = {f for _, f, _, _ in formatter.parse(TEXTS['uz'][key]) if f}
            ru_fields = {f for _, f, _, _ in formatter.parse(TEXTS['ru'][key]) if f}
            en_fields = {f for _, f, _, _ in formatter.parse(TEXTS['en'][key]) if f}
            self.assertEqual(uz_fields, ru_fields, f'Placeholder mismatch in ru for {key}')
            self.assertEqual(uz_fields, en_fields, f'Placeholder mismatch in en for {key}')

    async def test_send_pdf_document_handles_remote_error_and_raw_html_truncation(self):
        # 1) URL/Supabase 400/404 xatosida bot qotib qolmasdan file_not_found qaytarishi
        msg = MagicMock()
        msg.answer_document = AsyncMock(side_effect=RuntimeError('HTTP 404 Not Found'))
        msg.answer = AsyncMock()

        await send_pdf_document(
            target=msg,
            file_ref='https://cdn.example.com/missing.pdf',
            caption='Test',
            lang='uz',
        )
        msg.answer.assert_awaited_once_with(t('uz', 'file_not_found'))

        # 2) raw_html=True bo'lganda 1024+ caption xavfsiz kesilishi (ochiq teg qolmasligi)
        msg2 = MagicMock()
        msg2.answer_document = AsyncMock()
        long_html = f"📄 <b>{'A' * 1100}</b>"
        await send_pdf_document(
            target=msg2,
            file_ref='https://cdn.example.com/doc.pdf',
            caption=long_html,
            lang='uz',
            raw_html=True,
        )
        sent_caption = msg2.answer_document.call_args.kwargs['caption']
        self.assertLessEqual(len(sent_caption), 1024)
        self.assertNotIn('<b>', sent_caption)
        self.assertTrue(sent_caption.endswith('...'))

    async def test_appeal_cancel_clears_fsm_and_empty_db_returns_no_data(self):
        from aiogram.fsm.context import FSMContext
        from telegram_bot.bot.handlers.academic import academic_invalid_choice
        from telegram_bot.bot.handlers.contact_appeal import AppealForm, cancel_appeal
        from telegram_bot.bot.handlers.start import choose_language_menu
        from telegram_bot.bot.handlers.students import show_tutors_list, students_invalid_choice

        storage = DjangoCacheStorage()
        key = StorageKey(bot_id=1, chat_id=999, user_id=999)
        ctx = FSMContext(storage=storage, key=key)
        await ctx.set_state(AppealForm.contact)
        await ctx.set_data({'full_name': 'Test', 'status_or_group': 'DI-21'})

        msg = MagicMock()
        msg.from_user = MagicMock(id=999)
        msg.text = t('uz', 'cancel_btn')
        msg.answer = AsyncMock()

        await cancel_appeal(msg, ctx)
        self.assertIsNone(await ctx.get_state())
        self.assertEqual(await ctx.get_data(), {})
        self.assertEqual(msg.answer.call_args.args[0], t('uz', 'appeal_cancelled'))
        self.assertIsInstance(msg.answer.call_args.kwargs['reply_markup'], ReplyKeyboardMarkup)

        # Bo'sh DB holatida tyutorlar ro'yxati no_data qaytarishi
        msg_empty = MagicMock()
        msg_empty.from_user = MagicMock(id=999)
        msg_empty.answer = AsyncMock()
        await show_tutors_list(msg_empty)
        msg_empty.answer.assert_awaited_once_with(t('uz', 'no_data'))

        # Root/detail state'larda noma'lum matn -> invalid_choice
        await academic_invalid_choice(msg_empty)
        await students_invalid_choice(msg_empty)
        self.assertEqual(msg_empty.answer.await_count, 3)

        # choose_language_menu from_user=None bo'lganda xavfsiz qaytishi
        msg_no_user = MagicMock()
        msg_no_user.from_user = None
        msg_no_user.answer = AsyncMock()
        state_mock = MagicMock()
        state_mock.clear = AsyncMock()
        await choose_language_menu(msg_no_user, state_mock)
        state_mock.clear.assert_not_awaited()
        msg_no_user.answer.assert_not_awaited()
