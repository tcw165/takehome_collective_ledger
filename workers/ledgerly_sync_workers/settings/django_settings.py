"""Django settings for the Ledgerly sync worker.

This process writes the ledger cache. It does not bind the ledger API container.
"""

import importlib
import os
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[3]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))


def _regularize_namespace_package(module_name: str) -> None:
    """Give a namespace package a ``__file__`` so Django loads its migrations."""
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

SECRET_KEY = "exercise-only-not-a-secret"
DEBUG = True
ALLOWED_HOSTS = ["*"]
USE_TZ = True
TIME_ZONE = "UTC"
DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

INSTALLED_APPS = [
    "django.contrib.contenttypes",
    "django.contrib.auth",
    "ledger_api.ledger.apps.LedgerAppConfig",
]

if os.environ.get("LEDGERLY_SYNC_SQLITE") == "1":
    DATABASES = {
        "default": {
            "ENGINE": "django.db.backends.sqlite3",
            "NAME": ":memory:",
        }
    }
else:
    DATABASES = {
        "default": {
            "ENGINE": "django.db.backends.postgresql",
            "NAME": os.environ.get("POSTGRES_DB", "ledger"),
            "USER": os.environ.get("POSTGRES_USER", "ledger"),
            "PASSWORD": os.environ.get("POSTGRES_PASSWORD", "ledger"),
            "HOST": os.environ.get("POSTGRES_HOST", "postgresdb"),
            "PORT": os.environ.get("POSTGRES_PORT", "5432"),
        }
    }
