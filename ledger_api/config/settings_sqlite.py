"""SQLite settings used by the migrate schema test."""

import ledger_api.config.settings as base_settings

SECRET_KEY = base_settings.SECRET_KEY
DEBUG = base_settings.DEBUG
ALLOWED_HOSTS = base_settings.ALLOWED_HOSTS
VENDOR_URL = base_settings.VENDOR_URL
INSTALLED_APPS = base_settings.INSTALLED_APPS
MIDDLEWARE = base_settings.MIDDLEWARE
ROOT_URLCONF = base_settings.ROOT_URLCONF
WSGI_APPLICATION = base_settings.WSGI_APPLICATION
USE_TZ = base_settings.USE_TZ
TIME_ZONE = base_settings.TIME_ZONE
DEFAULT_AUTO_FIELD = base_settings.DEFAULT_AUTO_FIELD
REST_FRAMEWORK = base_settings.REST_FRAMEWORK
BASE_DIR = base_settings.BASE_DIR

DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.sqlite3",
        "NAME": ":memory:",
    }
}
