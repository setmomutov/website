# Generated manually for admin label cleanup

from django.db import migrations


class Migration(migrations.Migration):

    dependencies = [
        ('portal', '0008_contactinfo_studentappeal'),
    ]

    operations = [
        migrations.AlterModelOptions(
            name='contactmessage',
            options={
                'ordering': ['-created_at'],
                'verbose_name': 'Eski aloqa murojaati',
                'verbose_name_plural': 'Eski aloqa murojaatlari',
            },
        ),
        migrations.AlterModelOptions(
            name='studentappeal',
            options={
                'ordering': ['-created_at'],
                'verbose_name': 'Kelgan murojaat',
                'verbose_name_plural': 'Kelgan murojaatlar',
            },
        ),
    ]
