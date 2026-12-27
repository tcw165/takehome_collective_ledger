import os
import unittest

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "ledger_api.config.settings")

import django
from django.conf import settings

django.setup()


class SettingsTest(unittest.TestCase):
    def test_rest_framework_is_installed(self):
        self.assertIn("rest_framework", settings.INSTALLED_APPS)

    def test_vendor_url_default(self):
        self.assertTrue(settings.VENDOR_URL)

    def test_ledger_app_is_installed(self):
        self.assertIn("ledger_api.ledger.apps.LedgerAppConfig", settings.INSTALLED_APPS)

    def test_ledger_app_path_is_the_ledger_package(self):
        from django.apps import apps

        app_config = apps.get_app_config("ledger_data")
        self.assertTrue(app_config.path.endswith("ledger"))


if __name__ == "__main__":
    unittest.main()
