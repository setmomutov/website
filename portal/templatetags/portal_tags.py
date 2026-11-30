"""Model maydonlarini faol tilga mos ko'rsatish uchun shablon filtrlari."""

import re

from django import template
from django.utils import translation
from django.utils.html import linebreaks
from django.utils.safestring import mark_safe

register = template.Library()

HTML_TAG_RE = re.compile(r'<\s*(p|h[1-6]|ul|ol|li|strong|em|b|i|br|a|blockquote|div|span)\b', re.IGNORECASE)


@register.filter(name='tr')
def translate_field(obj, field_name: str):
    """Model obyektidan faol tilga mos maydon qiymatini qaytaradi."""
    if obj is None:
        return ''
    lang = (translation.get_language() or 'uz')[:2].lower()
    if hasattr(obj, 'get_localized'):
        return obj.get_localized(field_name, lang)
    return getattr(obj, field_name, '')


@register.filter(name='rich_text')
def render_rich_text(value: str):
    """Rich Text HTML yoki oddiy matnni xavfsiz va chiroyli ko'rinishda chiqaradi."""
    if not value:
        return ''
    if HTML_TAG_RE.search(value):
        return mark_safe(value)
    return mark_safe(linebreaks(value))


@register.filter(name='map_embed')
def render_map_embed(value: str):
    """Google/Yandex xarita iframe kodi yoki embed URL manzilini iframe sifatida chiqaradi."""
    raw = (value or '').strip()
    if not raw:
        return ''
    if '<iframe' in raw.lower():
        return mark_safe(raw)
    if raw.startswith(('https://', 'http://')):
        return mark_safe(
            f'<iframe src="{raw}" class="w-full h-72 border-0 rounded-xl" '
            'loading="lazy" allowfullscreen referrerpolicy="no-referrer-when-downgrade"></iframe>'
        )
    return ''
