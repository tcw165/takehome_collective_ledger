"""Check the vendor seed rows against the Ledgerly contract fields."""

import json
import os
import unittest

REQUIRED_FIELDS = {
    "id",
    "account_id",
    "posted_on",
    "amount_cents",
    "direction",
    "currency",
    "merchant",
    "category",
    "description",
    "status",
    "updated_at",
}


def _runfile(path: str) -> str:
    srcdir = os.environ.get("TEST_SRCDIR", "")
    workspace = os.environ.get("TEST_WORKSPACE", "")
    candidate = os.path.join(srcdir, workspace, path)
    if os.path.exists(candidate):
        return candidate
    return path


class SeedContractTest(unittest.TestCase):
    def test_seed_rows_match_contract_fields(self):
        with open(_runfile("vendor/seed.json"), encoding="utf-8") as handle:
            rows = json.load(handle)
        self.assertEqual(len(rows), 5)
        for row in rows:
            self.assertEqual(set(row), REQUIRED_FIELDS)
            self.assertIn(row["direction"], ("debit", "credit"))
            self.assertIn(row["status"], ("pending", "posted"))
            self.assertGreater(row["amount_cents"], 0)
            self.assertEqual(row["currency"], "USD")

    def test_contract_doc_is_present(self):
        with open(_runfile("CONTRACT.md"), encoding="utf-8") as handle:
            text = handle.read()
        self.assertIn("Ledgerly API contract", text)
        self.assertIn("amount_cents", text)


if __name__ == "__main__":
    unittest.main()
