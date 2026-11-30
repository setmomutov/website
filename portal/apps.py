import logging
import os

from django.apps import AppConfig, apps
from django.core.management.color import no_style
from django.db import connection
from django.db.utils import Error as DatabaseError

logger = logging.getLogger(__name__)


def reset_postgres_sequences():
    """Move Postgres ID counters past rows inserted with explicit primary keys.

    loaddata keeps the original IDs, but the sequence stays at 1. The next
    admin save then collides with an existing row and returns HTTP 500.
    """
    if connection.vendor != 'postgresql':
        return
    model_list = [
        model
        for model in apps.get_models()
        if model._meta.managed and not model._meta.proxy
    ]
    statements = connection.ops.sequence_reset_sql(no_style(), model_list)
    with connection.cursor() as cursor:
        for statement in statements:
            cursor.execute(statement)


class PortalConfig(AppConfig):
    name = 'portal'

    def ready(self):
        if os.environ.get('RENDER', '').lower() not in ('1', 'true', 'yes'):
            return
        try:
            reset_postgres_sequences()
        except DatabaseError:
            logger.exception('PostgreSQL ID hisoblagichini yangilab bo‘lmadi')
