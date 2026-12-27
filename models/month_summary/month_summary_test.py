import unittest

from models.month_summary.month_summary import CategorySpend, MonthSummary


class MonthSummaryTest(unittest.TestCase):
    def test_to_api_includes_unsettled_counts(self) -> None:
        summary = MonthSummary(
            user_id="user_seed",
            month="2026-10",
            income_cents=850000,
            spend_cents=4599,
            spend_by_category=[
                CategorySpend(
                    category="meals",
                    spend_cents=4599,
                    deductible_hint_cents=None,
                ),
                CategorySpend(
                    category="software",
                    spend_cents=0,
                    deductible_hint_cents=None,
                ),
            ],
            pending_count=1,
            uncategorized_count=1,
            unknown_purpose_count=5,
        )
        body = summary.to_api()
        self.assertEqual(body["income_cents"], 850000)
        self.assertEqual(body["spend_cents"], 4599)
        self.assertEqual(body["unsettled"]["pending_count"], 1)


if __name__ == "__main__":
    unittest.main()
