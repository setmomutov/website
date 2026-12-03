"""Yangiliklar va ilmiy faoliyat (konferensiyalar, loyihalar, nashrlar, to'garaklar) handlerlari."""

from aiogram import F, Router
from aiogram.types import CallbackQuery, InlineKeyboardButton, InlineKeyboardMarkup, Message
from django.utils.html import escape

from ..keyboards import (
    detail_with_pdf_keyboard,
    news_list_keyboard,
    paginated_list_keyboard,
    science_root_keyboard,
)
from ..services import (
    get_conference_detail,
    get_conference_pdf_file,
    get_conferences_page,
    get_news_detail,
    get_news_page,
    get_news_pdf_file,
    get_publication_detail,
    get_publication_pdf_file,
    get_publications_page,
    get_research_project_detail,
    get_research_projects_page,
    get_scientific_clubs,
    get_user_language,
)
from ..texts import all_button_texts, t
from ..utils import send_pdf_document

router = Router(name='news_science')


# --- Yangiliklar ---

@router.message(F.text.in_(all_button_texts('btn_news')))
async def show_news_menu(message: Message) -> None:
    if not message.from_user:
        return
    lang = await get_user_language(message.from_user.id)
    items, has_prev, has_next = await get_news_page(mode='all', page=0, lang=lang)
    if not items:
        await message.answer(t(lang, 'no_data'))
        return
    await message.answer(
        t(lang, 'news_header'),
        reply_markup=news_list_keyboard(items, 'all', 0, has_prev, has_next, lang),
    )


@router.callback_query(F.data.startswith('news:list:'))
async def cb_news_list(callback: CallbackQuery) -> None:
    if not callback.from_user or not callback.data or not callback.message:
        return
    lang = await get_user_language(callback.from_user.id)
    _, _, mode, page_str = callback.data.split(':')
    page = int(page_str)
    items, has_prev, has_next = await get_news_page(mode=mode, page=page, lang=lang)
    if not items:
        await callback.answer(t(lang, 'no_data'), show_alert=True)
        return
    await callback.message.edit_text(
        t(lang, 'news_header'),
        reply_markup=news_list_keyboard(items, mode, page, has_prev, has_next, lang),
    )
    await callback.answer()


@router.callback_query(F.data.startswith('news:detail:'))
async def cb_news_detail(callback: CallbackQuery) -> None:
    if not callback.from_user or not callback.data or not callback.message:
        return
    lang = await get_user_language(callback.from_user.id)
    _, _, article_id_str, mode = callback.data.split(':')
    article_id = int(article_id_str)
    article = await get_news_detail(article_id, lang)
    if not article:
        await callback.answer(t(lang, 'no_data'), show_alert=True)
        return

    lines = [f"📰 <b>{escape(article['title'])}</b>", f"🗓 {article['date']}"]
    if article['category']:
        lines[1] += f" · 🏷 {escape(article['category'])}"
    body = article['content'][:900] + ('...' if len(article['content']) > 900 else '')
    if body:
        lines.extend(['', escape(body)])

    kb = detail_with_pdf_keyboard(
        pdf_cb=f'news:pdf:{article_id}' if article['has_pdf'] else None,
        pdf_label_key='news_pdf_btn',
        back_cb=f'news:list:{mode}:0',
        lang=lang,
    )
    await callback.message.edit_text('\n'.join(lines), reply_markup=kb)
    await callback.answer()


@router.callback_query(F.data.startswith('news:pdf:'))
async def cb_news_pdf(callback: CallbackQuery) -> None:
    if not callback.from_user or not callback.data:
        return
    lang = await get_user_language(callback.from_user.id)
    article_id = int(callback.data.split(':')[2])
    path, caption, filename = await get_news_pdf_file(article_id, lang)
    await send_pdf_document(callback, path, caption, lang, filename=filename)


# --- Ilmiy faoliyat ---

@router.message(F.text.in_(all_button_texts('btn_science')))
async def show_science_menu(message: Message) -> None:
    if not message.from_user:
        return
    lang = await get_user_language(message.from_user.id)
    await message.answer(
        t(lang, 'sci_menu_title'),
        reply_markup=science_root_keyboard(lang),
    )


@router.callback_query(F.data == 'sci:menu')
async def cb_science_menu(callback: CallbackQuery) -> None:
    if not callback.from_user or not callback.message:
        return
    lang = await get_user_language(callback.from_user.id)
    await callback.message.edit_text(
        t(lang, 'sci_menu_title'),
        reply_markup=science_root_keyboard(lang),
    )
    await callback.answer()


@router.callback_query(F.data.startswith('sci:conf:'))
async def cb_conferences_list(callback: CallbackQuery) -> None:
    if not callback.from_user or not callback.data or not callback.message:
        return
    lang = await get_user_language(callback.from_user.id)
    page = int(callback.data.split(':')[2])
    items, has_prev, has_next = await get_conferences_page(page=page, lang=lang)
    if not items:
        await callback.answer(t(lang, 'no_data'), show_alert=True)
        return
    kb = paginated_list_keyboard(
        items=[(item['label'], f"sci:conf_detail:{item['id']}") for item in items],
        page=page,
        has_prev=has_prev,
        has_next=has_next,
        page_prefix='sci:conf',
        back_cb='sci:menu',
        lang=lang,
    )
    await callback.message.edit_text(t(lang, 'choose_conf'), reply_markup=kb)
    await callback.answer()


@router.callback_query(F.data.startswith('sci:conf_detail:'))
async def cb_conference_detail(callback: CallbackQuery) -> None:
    if not callback.from_user or not callback.data or not callback.message:
        return
    lang = await get_user_language(callback.from_user.id)
    conf_id = int(callback.data.split(':')[2])
    conf = await get_conference_detail(conf_id, lang)
    if not conf:
        await callback.answer(t(lang, 'no_data'), show_alert=True)
        return
    lines = [
        f"🎤 <b>{escape(conf['title'])}</b>",
        f"📌 {escape(conf['status'])}",
        f"🗓 <b>{t(lang, 'conf_date')}:</b> {conf['event_date']}",
        f"⏳ <b>{t(lang, 'conf_deadline')}:</b> {conf['deadline']}",
    ]
    kb = detail_with_pdf_keyboard(
        pdf_cb=f'sci:conf_pdf:{conf_id}' if conf['has_pdf'] else None,
        pdf_label_key='conf_pdf_btn',
        back_cb='sci:conf:0',
        lang=lang,
    )
    await callback.message.edit_text('\n'.join(lines), reply_markup=kb)
    await callback.answer()


@router.callback_query(F.data.startswith('sci:conf_pdf:'))
async def cb_conference_pdf(callback: CallbackQuery) -> None:
    if not callback.from_user or not callback.data:
        return
    lang = await get_user_language(callback.from_user.id)
    conf_id = int(callback.data.split(':')[2])
    path, caption, filename = await get_conference_pdf_file(conf_id, lang)
    await send_pdf_document(callback, path, caption, lang, filename=filename)


@router.callback_query(F.data.startswith('sci:proj:'))
async def cb_projects_list(callback: CallbackQuery) -> None:
    if not callback.from_user or not callback.data or not callback.message:
        return
    lang = await get_user_language(callback.from_user.id)
    page = int(callback.data.split(':')[2])
    items, has_prev, has_next = await get_research_projects_page(page=page, lang=lang)
    if not items:
        await callback.answer(t(lang, 'no_data'), show_alert=True)
        return
    kb = paginated_list_keyboard(
        items=[(item['label'], f"sci:proj_detail:{item['id']}") for item in items],
        page=page,
        has_prev=has_prev,
        has_next=has_next,
        page_prefix='sci:proj',
        back_cb='sci:menu',
        lang=lang,
    )
    await callback.message.edit_text(t(lang, 'choose_project'), reply_markup=kb)
    await callback.answer()


@router.callback_query(F.data.startswith('sci:proj_detail:'))
async def cb_project_detail(callback: CallbackQuery) -> None:
    if not callback.from_user or not callback.data or not callback.message:
        return
    lang = await get_user_language(callback.from_user.id)
    proj_id = int(callback.data.split(':')[2])
    proj = await get_research_project_detail(proj_id, lang)
    if not proj:
        await callback.answer(t(lang, 'no_data'), show_alert=True)
        return
    abstract = proj['abstract'][:750] + ('...' if len(proj['abstract']) > 750 else '')
    lines = [
        f"🧪 <b>{escape(proj['title'])}</b>",
        f"🏷 <i>{escape(proj['type'])}</i>",
        f"👤 <b>{t(lang, 'proj_leader')}:</b> {escape(proj['leader'])}",
        f"🗓 <b>{t(lang, 'proj_years')}:</b> {escape(proj['years'])}",
        '',
        escape(abstract),
    ]
    kb = detail_with_pdf_keyboard(None, 'conf_pdf_btn', 'sci:proj:0', lang=lang)
    await callback.message.edit_text('\n'.join(lines), reply_markup=kb)
    await callback.answer()


@router.callback_query(F.data.startswith('sci:pub:'))
async def cb_publications_list(callback: CallbackQuery) -> None:
    if not callback.from_user or not callback.data or not callback.message:
        return
    lang = await get_user_language(callback.from_user.id)
    page = int(callback.data.split(':')[2])
    items, has_prev, has_next = await get_publications_page(page=page, lang=lang)
    if not items:
        await callback.answer(t(lang, 'no_data'), show_alert=True)
        return
    kb = paginated_list_keyboard(
        items=[(item['label'], f"sci:pub_detail:{item['id']}") for item in items],
        page=page,
        has_prev=has_prev,
        has_next=has_next,
        page_prefix='sci:pub',
        back_cb='sci:menu',
        lang=lang,
    )
    await callback.message.edit_text(t(lang, 'choose_pub'), reply_markup=kb)
    await callback.answer()


@router.callback_query(F.data.startswith('sci:pub_detail:'))
async def cb_publication_detail(callback: CallbackQuery) -> None:
    if not callback.from_user or not callback.data or not callback.message:
        return
    lang = await get_user_language(callback.from_user.id)
    pub_id = int(callback.data.split(':')[2])
    pub = await get_publication_detail(pub_id, lang)
    if not pub:
        await callback.answer(t(lang, 'no_data'), show_alert=True)
        return
    lines = [
        f"📖 <b>{escape(pub['title'])}</b>",
        f"🏷 <i>{escape(pub['type'])}</i>",
        f"✍️ <b>{t(lang, 'pub_authors')}:</b> {escape(pub['authors'])}",
        f"🗓 <b>{t(lang, 'pub_year')}:</b> {pub['year']}",
    ]
    if pub['isbn']:
        lines.append(f"🔖 ISBN: {escape(pub['isbn'])}")
    kb = detail_with_pdf_keyboard(
        pdf_cb=f'sci:pub_pdf:{pub_id}' if pub['has_pdf'] else None,
        pdf_label_key='pub_pdf_btn',
        back_cb='sci:pub:0',
        lang=lang,
    )
    await callback.message.edit_text('\n'.join(lines), reply_markup=kb)
    await callback.answer()


@router.callback_query(F.data.startswith('sci:pub_pdf:'))
async def cb_publication_pdf(callback: CallbackQuery) -> None:
    if not callback.from_user or not callback.data:
        return
    lang = await get_user_language(callback.from_user.id)
    pub_id = int(callback.data.split(':')[2])
    path, caption, filename = await get_publication_pdf_file(pub_id, lang)
    await send_pdf_document(callback, path, caption, lang, filename=filename)


@router.callback_query(F.data == 'sci:clubs')
async def cb_scientific_clubs(callback: CallbackQuery) -> None:
    if not callback.from_user or not callback.message:
        return
    lang = await get_user_language(callback.from_user.id)
    clubs = await get_scientific_clubs(lang)
    if not clubs:
        await callback.answer(t(lang, 'no_data'), show_alert=True)
        return
    lines = [t(lang, 'clubs_header')]
    for idx, c in enumerate(clubs, start=1):
        lines.append(
            f"{idx}. <b>{escape(c['name'])}</b>\n"
            f"   👤 {escape(c['supervisor'])} | 🕒 {escape(c['schedule'])} | 🚪 {escape(c['room'])}\n"
        )
    await callback.message.edit_text(
        '\n'.join(lines),
        reply_markup=InlineKeyboardMarkup(
            inline_keyboard=[[InlineKeyboardButton(text=t(lang, 'back_btn'), callback_data='sci:menu')]]
        ),
    )
    await callback.answer()
