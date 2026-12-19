"""
resume_screener/settings.py
----------------------------
WHY THESE SETTINGS?
  Django requires a settings file to configure everything — database,
  installed apps, file upload paths, etc. We keep this minimal and focused
  on what our project actually needs.
"""

from pathlib import Path
import os

BASE_DIR = Path(__file__).resolve().parent.parent

# SECURITY — change this in production, never commit the real key to GitHub
SECRET_KEY = 'django-insecure-replace-this-key-in-production-abc123xyz'

DEBUG = True  # Set False when deploying to production

ALLOWED_HOSTS = ['*']  # Allows localhost and 127.0.0.1 during development


# INSTALLED APPS
# WHY list 'screener'? Django needs to know about our app to find models,
# templates, and static files inside it.
INSTALLED_APPS = [
    'django.contrib.admin',
    'django.contrib.auth',
    'django.contrib.contenttypes',
    'django.contrib.sessions',
    'django.contrib.messages',
    'django.contrib.staticfiles',
    'screener',   # Our custom app
]

MIDDLEWARE = [
    'django.middleware.security.SecurityMiddleware',
    'django.contrib.sessions.middleware.SessionMiddleware',
    'django.middleware.common.CommonMiddleware',
    'django.middleware.csrf.CsrfViewMiddleware',
    'django.contrib.auth.middleware.AuthenticationMiddleware',
    'django.contrib.messages.middleware.MessageMiddleware',
    'django.middleware.clickjacking.XFrameOptionsMiddleware',
]

ROOT_URLCONF = 'resume_screener.urls'

# TEMPLATES — tells Django where to look for HTML files
TEMPLATES = [
    {
        'BACKEND': 'django.template.backends.django.DjangoTemplates',
        'DIRS': [],          # App-level templates are auto-discovered
        'APP_DIRS': True,    # Looks inside each app's /templates/ folder
        'OPTIONS': {
            'context_processors': [
                'django.template.context_processors.debug',
                'django.template.context_processors.request',
                'django.contrib.auth.context_processors.auth',
                'django.contrib.messages.context_processors.messages',
            ],
        },
    },
]

WSGI_APPLICATION = 'resume_screener.wsgi.application'

# DATABASE — SQLite is perfect for mini projects
# WHY SQLite? Zero configuration. The database is a single file (db.sqlite3).
# No need to install MySQL or PostgreSQL for a mini project.
DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.sqlite3',
        'NAME': BASE_DIR / 'db.sqlite3',
    }
}

# FILE UPLOADS
# WHY MEDIA settings? When users upload resumes, Django saves them here.
# MEDIA_ROOT = where files are saved on disk
# MEDIA_URL  = the URL prefix to serve them via HTTP
MEDIA_URL = '/media/'
MEDIA_ROOT = BASE_DIR / 'media'

# Static files (CSS, JavaScript, Images bundled with the app)
STATIC_URL = '/static/'

DEFAULT_AUTO_FIELD = 'django.db.models.BigAutoField'

# Max upload size: 10 MB — prevents massive files crashing the server
DATA_UPLOAD_MAX_MEMORY_SIZE = 10 * 1024 * 1024