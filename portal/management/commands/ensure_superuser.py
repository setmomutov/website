"""Create the first admin from environment variables when the server starts.

Used on hosts where an interactive shell is unavailable (for example Render
free plan). If the variables are missing or the user already exists, the
command exits successfully so the site still boots.
"""

import os

from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand


class Command(BaseCommand):
    help = 'Create a superuser from DJANGO_SUPERUSER_* env vars if missing.'

    def handle(self, *args, **options):
        username = os.getenv('DJANGO_SUPERUSER_USERNAME', '').strip()
        email = os.getenv('DJANGO_SUPERUSER_EMAIL', '').strip()
        password = os.getenv('DJANGO_SUPERUSER_PASSWORD', '')

        if not username or not password:
            self.stdout.write(
                'DJANGO_SUPERUSER_USERNAME yoki DJANGO_SUPERUSER_PASSWORD yoq. Admin yaratilmadi.'
            )
            return

        User = get_user_model()
        if User.objects.filter(username=username).exists():
            self.stdout.write(f'Admin "{username}" allaqachon bor.')
            return

        User.objects.create_superuser(username, email, password)
        self.stdout.write(self.style.SUCCESS(f'Admin "{username}" yaratildi.'))
