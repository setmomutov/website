from django.db import models


class TelegramUser(models.Model):
    """Telegram bot foydalanuvchilari va ularning tanlangan tili."""

    class Language(models.TextChoices):
        UZ = 'uz', "O'zbekcha"
        RU = 'ru', 'Русский'
        EN = 'en', 'English'

    telegram_id = models.BigIntegerField('Telegram ID', unique=True, db_index=True)
    username = models.CharField('Username', max_length=150, blank=True)
    full_name = models.CharField('F.I.Sh.', max_length=255, blank=True)
    language = models.CharField(
        'Til',
        max_length=2,
        choices=Language.choices,
        default=Language.UZ,
    )
    is_active = models.BooleanField('Faol', default=True)
    created_at = models.DateTimeField("Ro'yxatdan o'tgan sana", auto_now_add=True)
    updated_at = models.DateTimeField('Yangilangan sana', auto_now=True)

    class Meta:
        ordering = ['-created_at']
        verbose_name = 'Telegram foydalanuvchi'
        verbose_name_plural = 'Telegram foydalanuvchilari'

    def __str__(self) -> str:
        label = self.full_name or self.username or str(self.telegram_id)
        return f'{label} ({self.language})'
