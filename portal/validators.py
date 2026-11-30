"""Fayl yuklash uchun tekshiruvchilar (validators)."""

from django.core.exceptions import ValidationError


def validate_file_size_20mb(value):
    """PDF va hujjat fayllari hajmini 20 MB gacha cheklash."""
    if not value:
        return
    limit = 20 * 1024 * 1024
    try:
        file_size = value.size
    except FileNotFoundError:
        return

    if file_size > limit:
        raise ValidationError("Fayl hajmi 20 MB dan oshmasligi kerak.")


def validate_image_size_10mb(value):
    """Rasm fayllari hajmini 10 MB gacha cheklash."""
    if not value:
        return
    limit = 10 * 1024 * 1024
    try:
        file_size = value.size
    except FileNotFoundError:
        return

    if file_size > limit:
        raise ValidationError("Rasm hajmi 10 MB dan oshmasligi kerak.")