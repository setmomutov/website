from django.contrib import admin
from unfold.admin import ModelAdmin

from .models import TelegramUser


@admin.register(TelegramUser)
class TelegramUserAdmin(ModelAdmin):
    list_display = ('telegram_id', 'full_name', 'username', 'language', 'is_active', 'created_at')
    list_filter = ('language', 'is_active', 'created_at')
    search_fields = ('telegram_id', 'full_name', 'username')
    readonly_fields = ('created_at', 'updated_at')
