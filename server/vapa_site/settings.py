from pathlib import Path
import os

BASE_DIR = Path(__file__).resolve().parent.parent


def _read_secret():
    path = os.environ.get('VAPA_SECRET_FILE', '/etc/vapa/secret_key')
    try:
        with open(path) as fh:
            return fh.read().strip()
    except OSError:
        return 'insecure-development-only-' + os.urandom(8).hex()


SECRET_KEY = _read_secret()
DEBUG = os.environ.get('VAPA_DEBUG', '0') == '1'

ALLOWED_HOSTS = [
    '130.162.194.39',
    'vapacoach.au',
    'www.vapacoach.au',
    'localhost',
    '127.0.0.1',
]

CSRF_TRUSTED_ORIGINS = [
    'https://vapacoach.au',
    'https://www.vapacoach.au',
]

LANGUAGE_CODE = 'en-au'
TIME_ZONE = 'Australia/Melbourne'
USE_I18N = True
USE_TZ = True
DEFAULT_AUTO_FIELD = 'django.db.models.BigAutoField'

SECURE_PROXY_SSL_HEADER = ('HTTP_X_FORWARDED_PROTO', 'https')
if not DEBUG:
    SECURE_SSL_REDIRECT = True
    SESSION_COOKIE_SECURE = True
    CSRF_COOKIE_SECURE = True
    SECURE_HSTS_SECONDS = 31536000
    SECURE_HSTS_INCLUDE_SUBDOMAINS = True
    SECURE_HSTS_PRELOAD = True
SESSION_COOKIE_HTTPONLY = True
SESSION_COOKIE_SAMESITE = 'Lax'
CSRF_COOKIE_SAMESITE = 'Lax'
SECURE_CONTENT_TYPE_NOSNIFF = True
SECURE_REFERRER_POLICY = 'same-origin'
X_FRAME_OPTIONS = 'DENY'

INSTALLED_APPS = [
    'jazzmin',
    'django.contrib.admin',
    'django.contrib.auth',
    'django.contrib.contenttypes',
    'django.contrib.sessions',
    'django.contrib.messages',
    'django.contrib.staticfiles',
    'core',
    'files',
    'rest_framework',
    'rest_framework.authtoken',
    'coaching',
]

MIDDLEWARE = [
    'django.middleware.security.SecurityMiddleware',
    'whitenoise.middleware.WhiteNoiseMiddleware',
    'django.middleware.clickjacking.XFrameOptionsMiddleware',
    'django.contrib.sessions.middleware.SessionMiddleware',
    'django.middleware.common.CommonMiddleware',
    'django.middleware.csrf.CsrfViewMiddleware',
    'django.contrib.auth.middleware.AuthenticationMiddleware',
    'django.contrib.messages.middleware.MessageMiddleware',
]

ROOT_URLCONF = 'vapa_site.urls'

TEMPLATES = [{
    'BACKEND': 'django.template.backends.django.DjangoTemplates',
    'DIRS': [BASE_DIR / 'templates'],
    'APP_DIRS': True,
    'OPTIONS': {
        'context_processors': [
            'django.template.context_processors.debug',
            'django.template.context_processors.request',
            'django.contrib.auth.context_processors.auth',
            'django.contrib.messages.context_processors.messages',
        ],
    },
}]

WSGI_APPLICATION = 'vapa_site.wsgi.application'

DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.sqlite3',
        'NAME': BASE_DIR / 'db.sqlite3',
    }
}

STATIC_URL = '/static/'
STATIC_ROOT = BASE_DIR / 'staticfiles'
STATICFILES_STORAGE = 'whitenoise.storage.CompressedManifestStaticFilesStorage'

MEDIA_URL = '/media/'
MEDIA_ROOT = BASE_DIR / 'media'

LOGIN_URL = '/members/login/'
LOGIN_REDIRECT_URL = '/members/'
LOGOUT_REDIRECT_URL = '/'

# Jazzmin
LOGGING = {
    'version': 1,
    'disable_existing_loggers': False,
    'formatters': {
        'verbose': {
            'format': '[{asctime}] {levelname} {name} {message}',
            'style': '{',
        },
    },
    'handlers': {
        'console': {
            'class': 'logging.StreamHandler',
            'formatter': 'verbose',
        },
    },
    'root': {
        'handlers': ['console'],
        'level': 'INFO',
    },
    'loggers': {
        'django.request': {
            'handlers': ['console'],
            'level': 'ERROR',
            'propagate': False,
        },
        'django.security.csrf': {
            'handlers': ['console'],
            'level': 'WARNING',
            'propagate': False,
        },
    },
}

JAZZMIN_SETTINGS = {
    'site_title': 'VAPA Coach Admin',
    'site_header': 'VAPA Coach',
    'site_brand': 'VAPA Coach',
    'welcome_sign': 'VAPA Coach administration',
    'copyright': 'VAPA Inc.',
    'show_ui_builder': False,
    # All-coaches dashboard + reports, reachable from inside the admin.
    'topmenu_links': [
        {'name': 'Coaching Dashboard', 'url': 'coaching_dashboard',
         'icon': 'fas fa-chart-line',
         'permissions': ['coaching.view_coachingsession']},
    ],
    'custom_links': {
        'coaching': [
            {'name': 'Dashboard (all coaches)', 'url': 'coaching_dashboard',
             'icon': 'fas fa-chart-line',
             'permissions': ['coaching.view_coachingsession']},
            {'name': 'Export sessions CSV', 'url': 'coaching_export_csv',
             'icon': 'fas fa-file-csv',
             'permissions': ['coaching.view_coachingsession']},
        ],
    },
    'icons': {
        'coaching.CoachingSession': 'fas fa-clipboard-list',
        'coaching.CoachProfile': 'fas fa-user-tie',
        'coaching.SessionAttendee': 'fas fa-users',
    },
}

# Django REST Framework (VAPA Coach app API) — token auth only, no CORS.
REST_FRAMEWORK = {
    'DEFAULT_AUTHENTICATION_CLASSES': [
        'rest_framework.authentication.TokenAuthentication',
    ],
    'DEFAULT_PERMISSION_CLASSES': [
        'rest_framework.permissions.IsAuthenticated',
    ],
    'DEFAULT_RENDERER_CLASSES': ['rest_framework.renderers.JSONRenderer'],
    'DEFAULT_PARSER_CLASSES': ['rest_framework.parsers.JSONParser'],
    'DEFAULT_THROTTLE_RATES': {
        'auth': '5/min',
        'sessions': '60/min',
    },
}
