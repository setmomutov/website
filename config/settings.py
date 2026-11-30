"""Django settings for the Faculty Web Portal (config project)."""

import os
from pathlib import Path
from dotenv import load_dotenv
from django.templatetags.static import static
from django.urls import reverse_lazy

BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BASE_DIR / '.env')

SECRET_KEY = os.getenv(
    'SECRET_KEY',
    'django-insecure-faculty-portal-dev-key-2026',
)

DEBUG = os.getenv('DEBUG', 'True').lower() in ('1', 'true', 'yes')

ALLOWED_HOSTS = [
    h.strip()
    for h in os.getenv('ALLOWED_HOSTS', 'localhost,127.0.0.1').split(',')
    if h.strip()
]

INSTALLED_APPS = [
    'unfold',
    'unfold.contrib.filters',
    'unfold.contrib.forms',
    'django.contrib.admin',
    'django.contrib.auth',
    'django.contrib.contenttypes',
    'django.contrib.sessions',
    'django.contrib.messages',
    'django.contrib.staticfiles',
    'portal',
]

MIDDLEWARE = [
    'django.middleware.security.SecurityMiddleware',
    'django.contrib.sessions.middleware.SessionMiddleware',
    'django.middleware.locale.LocaleMiddleware',
    'django.middleware.common.CommonMiddleware',
    'django.middleware.csrf.CsrfViewMiddleware',
    'django.contrib.auth.middleware.AuthenticationMiddleware',
    'django.contrib.messages.middleware.MessageMiddleware',
    'django.middleware.clickjacking.XFrameOptionsMiddleware',
]

ROOT_URLCONF = 'config.urls'

TEMPLATES = [
    {
        'BACKEND': 'django.template.backends.django.DjangoTemplates',
        'DIRS': [BASE_DIR / 'templates'],
        'APP_DIRS': True,
        'OPTIONS': {
            'context_processors': [
                'django.template.context_processors.request',
                'django.contrib.auth.context_processors.auth',
                'django.contrib.messages.context_processors.messages',
                'django.template.context_processors.i18n',
                'portal.context_processors.faculty_context',
            ],
        },
    },
]

WSGI_APPLICATION = 'config.wsgi.application'

DB_ENGINE = os.getenv('DB_ENGINE', 'sqlite').lower()

if DB_ENGINE == 'postgresql':
    DATABASES = {
        'default': {
            'ENGINE': 'django.db.backends.postgresql',
            'NAME': os.getenv('DB_NAME', 'faculty_portal'),
            'USER': os.getenv('DB_USER', 'postgres'),
            'PASSWORD': os.getenv('DB_PASSWORD', ''),
            'HOST': os.getenv('DB_HOST', 'localhost'),
            'PORT': os.getenv('DB_PORT', '5432'),
        }
    }
else:
    DATABASES = {
        'default': {
            'ENGINE': 'django.db.backends.sqlite3',
            'NAME': BASE_DIR / 'db.sqlite3',
        }
    }

AUTH_PASSWORD_VALIDATORS = [
    {'NAME': 'django.contrib.auth.password_validation.UserAttributeSimilarityValidator'},
    {'NAME': 'django.contrib.auth.password_validation.MinimumLengthValidator'},
    {'NAME': 'django.contrib.auth.password_validation.CommonPasswordValidator'},
    {'NAME': 'django.contrib.auth.password_validation.NumericPasswordValidator'},
]

LANGUAGE_CODE = 'uz'
LANGUAGES = [
    ('uz', "O'zbekcha"),
    ('ru', 'Русский'),
    ('en', 'English'),
]
LOCALE_PATHS = [BASE_DIR / 'locale']

TIME_ZONE = 'Asia/Tashkent'
USE_I18N = True
USE_TZ = True

STATIC_URL = '/static/'
STATICFILES_DIRS = [BASE_DIR / 'static']
STATIC_ROOT = BASE_DIR / 'staticfiles'

MEDIA_URL = '/media/'
MEDIA_ROOT = BASE_DIR / 'media'

DEFAULT_AUTO_FIELD = 'django.db.models.BigAutoField'

# Upload limitlari (rasm va PDF hujjatlar uchun)
DATA_UPLOAD_MAX_MEMORY_SIZE = 20 * 1024 * 1024  # 20 MB
FILE_UPLOAD_MAX_MEMORY_SIZE = 20 * 1024 * 1024

UNFOLD = {
    'SITE_TITLE': 'Fakultet Boshqaruv Paneli',
    'SITE_HEADER': 'Fakultet Portal Admin',
    'SITE_SUBHEADER': 'Rasmiy akademik boshqaruv tizimi',
    'SITE_URL': '/',
    'SHOW_HISTORY': True,
    'SHOW_VIEW_ON_SITE': True,
    'THEME': 'light',
    'COLORS': {
        'primary': {
            '50': '239 246 255',
            '100': '219 234 254',
            '200': '191 219 254',
            '300': '147 197 253',
            '400': '96 165 250',
            '500': '30 64 110',
            '600': '15 41 66',
            '700': '12 34 55',
            '800': '9 26 42',
            '900': '6 18 30',
            '950': '4 12 20',
        },
    },
    'SIDEBAR': {
        'show_search': True,
        'show_all_applications': False,
        'navigation': [
            {
                'title': 'Asosiy sozlamalar',
                'separator': True,
                'items': [
                    {
                        'title': 'Boshqaruv paneli',
                        'icon': 'dashboard',
                        'link': reverse_lazy('admin:index'),
                    },
                    {
                        'title': 'Fakultet sozlamalari',
                        'icon': 'tune',
                        'link': reverse_lazy('admin:portal_facultysettings_changelist'),
                    },
                    {
                        'title': "Ko'rsatkichlar (Statistika)",
                        'icon': 'analytics',
                        'link': reverse_lazy('admin:portal_facultystat_changelist'),
                    },
                    {
                        'title': 'Tarixiy bosqichlar',
                        'icon': 'timeline',
                        'link': reverse_lazy('admin:portal_historymilestone_changelist'),
                    },
                    {
                        'title': 'Dekanat tarkibi',
                        'icon': 'badge',
                        'link': reverse_lazy('admin:portal_deanofficemember_changelist'),
                    },
                    {
                        'title': 'Fakultet kengashi',
                        'icon': 'gavel',
                        'link': reverse_lazy('admin:portal_facultycouncilmember_changelist'),
                    },
                ],
            },
            {
                'title': 'Akademik tuzilma',
                'separator': True,
                'items': [
                    {
                        'title': 'Kafedralar',
                        'icon': 'apartment',
                        'link': reverse_lazy('admin:portal_department_changelist'),
                    },
                    {
                        'title': "Kafedra o'qituvchilari",
                        'icon': 'person_search',
                        'link': reverse_lazy('admin:portal_teacher_changelist'),
                    },
                    {
                        'title': 'Kafedra fanlari',
                        'icon': 'menu_book',
                        'link': reverse_lazy('admin:portal_subject_changelist'),
                    },
                    {
                        'title': "Professor-o'qituvchilar",
                        'icon': 'groups',
                        'link': reverse_lazy('admin:portal_facultymember_changelist'),
                    },
                    {
                        'title': "Ta'lim yo'nalishlari",
                        'icon': 'school',
                        'link': reverse_lazy('admin:portal_academicprogram_changelist'),
                    },
                    {
                        'title': 'Dars jadvali va Sillabuslar (PDF)',
                        'icon': 'picture_as_pdf',
                        'link': reverse_lazy('admin:portal_academicdocument_changelist'),
                    },
                    {
                        'title': "O'quv reja fanlari (Curriculum)",
                        'icon': 'list_alt',
                        'link': reverse_lazy('admin:portal_curriculumsubject_changelist'),
                    },
                ],
            },
            {
                'title': 'Talabalar va Ilmiy faoliyat',
                'separator': True,
                'items': [
                    {
                        'title': 'Talabalar hayoti',
                        'icon': 'diversity_3',
                        'link': reverse_lazy('admin:portal_studentlifeitem_changelist'),
                    },
                    {
                        'title': 'Ilmiy faoliyat',
                        'icon': 'science',
                        'link': reverse_lazy('admin:portal_scientificactivity_changelist'),
                    },
                ],
            },
            {
                'title': 'Matbuot va Murojaatlar',
                'separator': True,
                'items': [
                    {
                        'title': 'Yangiliklar va E’lonlar',
                        'icon': 'newspaper',
                        'link': reverse_lazy('admin:portal_newsarticle_changelist'),
                    },
                    {
                        'title': 'Yangilik ruknlari',
                        'icon': 'category',
                        'link': reverse_lazy('admin:portal_newscategory_changelist'),
                    },
                    {
                        'title': 'Kelgan murojaatlar',
                        'icon': 'mail',
                        'link': reverse_lazy('admin:portal_contactmessage_changelist'),
                    },
                ],
            },
        ],
    },
}

MAILERS = {
    'default': {
        'BACKEND': 'django.core.mail.backends.console.EmailBackend',
    },
}
