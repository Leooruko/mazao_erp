"""Settings for the Mazao Capital demo ERP.

A slim copy of the live ERP: only the sign-in (authentication), Power BI embed
(powerbi) and org-structure (loans.models) pieces the web app and the AI
backend use, pointed at the Supabase demo database. Everything is read from
.env (see .env.example).
"""
import os
from pathlib import Path

from corsheaders.defaults import default_headers
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BASE_DIR / '.env', override=False)


def _env(name, default=''):
    value = os.environ.get(name)
    return value.strip() if value is not None else default


def _env_bool(name, default=False):
    raw = _env(name).lower()
    if not raw:
        return default
    return raw in {'1', 'true', 'yes', 'on'}


APP_ENV = _env('APP_ENV', 'development')
# The web app's development/preview builds only talk to a backend that reports
# a test/development database, so the demo identifies itself as development.
DATABASE_ENVIRONMENT = _env('DATABASE_ENVIRONMENT', 'development')
MOBILE_APP_ENVIRONMENT = _env('MOBILE_APP_ENVIRONMENT', 'development')
APP_ENVIRONMENT = MOBILE_APP_ENVIRONMENT
SERVICE_NAME = 'mazao-demo-erp'
SERVICE_VERSION = '1.0.0-demo'

SECRET_KEY = _env('DJANGO_SECRET_KEY')
if not SECRET_KEY:
    raise RuntimeError('Set DJANGO_SECRET_KEY in .env (any long random string).')

DEBUG = _env_bool('DEBUG', False)
ALLOWED_HOSTS = [h.strip() for h in _env('ALLOWED_HOSTS', 'localhost,127.0.0.1').split(',') if h.strip()]

INSTALLED_APPS = [
    'django.contrib.admin',
    'django.contrib.auth',
    'django.contrib.contenttypes',
    'django.contrib.sessions',
    'django.contrib.messages',
    'django.contrib.staticfiles',
    'rest_framework',
    'rest_framework.authtoken',
    'corsheaders',
    'authentication',
    'loans',
    'powerbi',
]

MIDDLEWARE = [
    'django.middleware.security.SecurityMiddleware',
    'whitenoise.middleware.WhiteNoiseMiddleware',
    'django.contrib.sessions.middleware.SessionMiddleware',
    'corsheaders.middleware.CorsMiddleware',
    'django.middleware.common.CommonMiddleware',
    'django.middleware.csrf.CsrfViewMiddleware',
    'django.contrib.auth.middleware.AuthenticationMiddleware',
    'django.contrib.messages.middleware.MessageMiddleware',
    'django.middleware.clickjacking.XFrameOptionsMiddleware',
]

ROOT_URLCONF = 'mazao_erp.urls'
WSGI_APPLICATION = 'mazao_erp.wsgi.application'

TEMPLATES = [
    {
        'BACKEND': 'django.template.backends.django.DjangoTemplates',
        'DIRS': [],
        'APP_DIRS': True,
        'OPTIONS': {
            'context_processors': [
                'django.template.context_processors.request',
                'django.contrib.auth.context_processors.auth',
                'django.contrib.messages.context_processors.messages',
            ],
        },
    },
]

# Supabase demo database through the session pooler, with the mazao_erp login
# (can write only the sign-in tables; reads staff/roles/branches/regions).
DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.postgresql',
        'HOST': _env('MAZAO_DB_HOST', 'localhost'),
        'PORT': _env('MAZAO_DB_PORT', '5432'),
        'NAME': _env('MAZAO_DB_NAME', 'postgres'),
        'USER': _env('MAZAO_DB_USER', 'postgres'),
        'PASSWORD': _env('MAZAO_DB_PASSWORD'),
        'OPTIONS': {'sslmode': _env('MAZAO_DB_SSLMODE', 'prefer')},
        'CONN_MAX_AGE': 60,
    }
}

AUTH_PASSWORD_VALIDATORS = []
LANGUAGE_CODE = 'en-us'
TIME_ZONE = 'Africa/Nairobi'
USE_I18N = True
USE_TZ = True
STATIC_URL = 'static/'
STATIC_ROOT = BASE_DIR / 'staticfiles'
DEFAULT_AUTO_FIELD = 'django.db.models.BigAutoField'

CORS_ALLOW_ALL_ORIGINS = True
CORS_ALLOW_HEADERS = list(default_headers) + [
    'bypass-tunnel-reminder',
    'x-app-version',
    'x-app-environment',
]

REST_FRAMEWORK = {
    'DEFAULT_AUTHENTICATION_CLASSES': [
        'rest_framework.authentication.TokenAuthentication',
    ],
    'DEFAULT_PERMISSION_CLASSES': [
        'rest_framework.permissions.IsAuthenticated',
    ],
}

# Sign-in. Codes are never emailed in the demo.
EMAIL_ENABLED = False
EMAIL_BACKEND = 'django.core.mail.backends.console.EmailBackend'
EMAIL_HOST_USER = ''
DEMO_LOGIN_CODE = _env('DEMO_LOGIN_CODE', '246810')
TEST_USERNAME = 'testuser'
TEST_USER_EMAIL = 'testuser@mazao.demo'
TEST_USER_VERIFICATION_CODE = DEMO_LOGIN_CODE or '456782'

# Accounts created by `python manage.py seed_demo_users` (staff usernames).
DEMO_ADMIN_USERNAMES = [u.strip() for u in _env(
    'DEMO_ADMIN_USERNAMES', 'amani.wanjiru,lilian.langat,patience.opiyo'
).split(',') if u.strip()]

# Power BI "app owns data" embedding for the Mazao demo report. Leave blank
# until the demo report is published; the web app then shows a placeholder.
POWERBI_TENANT_ID = _env('POWERBI_TENANT_ID')
POWERBI_CLIENT_ID = _env('POWERBI_CLIENT_ID')
POWERBI_CLIENT_SECRET = _env('POWERBI_CLIENT_SECRET')
POWERBI_WORKSPACE_ID = _env('POWERBI_WORKSPACE_ID')
POWERBI_REPORT_ID = _env('POWERBI_REPORT_ID')
POWERBI_DATASET_ID = _env('POWERBI_DATASET_ID')
