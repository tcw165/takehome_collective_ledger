import unittest

from decoy import Decoy

from ledger_api.money.money_query.protocol import MoneyQuery
from models.month_summary.month_summary import MonthSummary


class MoneyQueryProtocolTest(unittest.TestCase):
    def test_decoy_matches_protocol(self) -> None:
        decoy = Decoy()
        query = decoy.mock(cls=MoneyQuery)
        decoy.when(
            query.month_summary(user_id="user_seed", month="2026-10")
        ).then_return(
            MonthSummary(
                user_id="user_seed",
                month="2026-10",
                income_cents=0,
                spend_cents=0,
                spend_by_category=[],
                pending_count=0,
                uncategorized_count=0,
                unknown_purpose_count=0,
            )
        )
        summary = query.month_summary(user_id="user_seed", month="2026-10")
        self.assertEqual(summary.month, "2026-10")


if __name__ == "__main__":
    unittest.main()
