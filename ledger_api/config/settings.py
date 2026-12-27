import importlib
import os
import sys
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
REPO_ROOT = BASE_DIR.parent if BASE_DIR.name == "ledger_api" else Path("/src")
MODELS_DIR = Path(os.environ.get("MODELS_DIR", str(REPO_ROOT / "models")))
if str(MODELS_DIR) not in sys.path:
    sys.path.insert(0, str(MODELS_DIR))
if str(BASE_DIR) not in sys.path:
    sys.path.insert(0, str(BASE_DIR))
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))


def _regularize_namespace_package(module_name: str) -> None:
    """Give a namespace package a ``__file__`` so Django loads its migrations.

    Bazel may synthesize ``__init__.py``. Compose mounts the source tree as-is,
    and Django skips migration packages whose ``__file__`` is missing.
    """
    try:
        module = importlib.import_module(module_name)
    except ModuleNotFoundError:
        return
    if getattr(module, "__file__", None) is None and hasattr(module, "__path__"):
        package_dir = next(iter(module.__path__))
        module.__file__ = str(Path(package_dir) / "__init__.py")
        module.__path__ = list(module.__path__)


_regularize_namespace_package("ledger_api")
_regularize_namespace_package("ledger_api.ledger")
_regularize_namespace_package("ledger_api.ledger.migrations")
_regularize_namespace_package("ledger_api.ledger.management")
_regularize_namespace_package("ledger_api.ledger.management.commands")

SECRET_KEY = "exercise-only-not-a-secret"
DEBUG = True
ALLOWED_HOSTS = ["*"]

VENDOR_URL = os.environ.get("VENDOR_URL", "http://vendor:8080")

INSTALLED_APPS = [
    "django.contrib.contenttypes",
    "django.contrib.auth",
    "rest_framework",
    "ledger_api.config.apps.LedgerConfig",
    "ledger_api.ledger.apps.LedgerAppConfig",
]

MIDDLEWARE = [
    "django.middleware.common.CommonMiddleware",
]

ROOT_URLCONF = "ledger_api.config.urls"
WSGI_APPLICATION = "ledger_api.config.wsgi.application"

DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.postgresql",
        "NAME": os.environ.get("POSTGRES_DB", "ledger"),
        "USER": os.environ.get("POSTGRES_USER", "ledger"),
        "PASSWORD": os.environ.get("POSTGRES_PASSWORD", "ledger"),
        "HOST": os.environ.get("POSTGRES_HOST", "db"),
        "PORT": os.environ.get("POSTGRES_PORT", "5432"),
    }
}

USE_TZ = True
TIME_ZONE = "UTC"
DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

REST_FRAMEWORK = {
    "DEFAULT_AUTHENTICATION_CLASSES": [],
    "DEFAULT_PERMISSION_CLASSES": [],
    "UNAUTHENTICATED_USER": None,
    "DEFAULT_RENDERER_CLASSES": ["rest_framework.renderers.JSONRenderer"],
}
