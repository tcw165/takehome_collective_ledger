import json
import unittest

from decoy import Decoy

from agents_platform.agent_tools.ledger_tools.ledger_tools import LedgerTools
from agents_platform.clients.ledger_api.protocol import LedgerApi


class LedgerToolsTest(unittest.TestCase):
    def test_list_transactions_passes_limit_and_cursor(self) -> None:
        decoy = Decoy()
        ledger_api = decoy.mock(cls=LedgerApi)
        decoy.when(
            ledger_api.list_transactions(
                limit=2,
                cursor="abc",
                categories=["meals"],
                include_uncategorized=False,
                posted_from=None,
                posted_to=None,
                account_id=None,
                status=None,
            )
        ).then_return({"transactions": [], "next_cursor": None})
        tools = LedgerTools(ledger_api=ledger_api)
        body = json.loads(
            tools.list_transactions(limit=2, cursor="abc", category="meals")
        )
        self.assertEqual(body["transactions"], [])
        decoy.verify(
            ledger_api.list_transactions(
                limit=2,
                cursor="abc",
                categories=["meals"],
                include_uncategorized=False,
                posted_from=None,
                posted_to=None,
                account_id=None,
                status=None,
            ),
            times=1,
        )

    def test_unsettled_inbox_keeps_pending_and_uncategorized(self) -> None:
        decoy = Decoy()
        ledger_api = decoy.mock(cls=LedgerApi)
        decoy.when(
            ledger_api.list_transactions(
                limit=100,
                cursor=None,
                categories=[],
                include_uncategorized=False,
                posted_from=None,
                posted_to=None,
                account_id=None,
                status=None,
            )
        ).then_return(
            {
                "transactions": [
                    {
                        "id": "txn_000001",
                        "status": "posted",
                        "category": "meals",
                        "business_purpose": "business",
                    },
                    {
                        "id": "txn_000004",
                        "status": "pending",
                        "category": None,
                        "business_purpose": "unknown",
                    },
                ],
                "next_cursor": None,
            }
        )
        tools = LedgerTools(ledger_api=ledger_api)
        body = json.loads(tools.unsettled_inbox())
        self.assertEqual([row["id"] for row in body["transactions"]], ["txn_000004"])

    def test_recategorize_writes_through_the_ledger_api(self) -> None:
        decoy = Decoy()
        ledger_api = decoy.mock(cls=LedgerApi)
        decoy.when(
            ledger_api.recategorize(transaction_id="txn_000004", category="travel")
        ).then_return({"id": "txn_000004", "category": "travel"})
        tools = LedgerTools(ledger_api=ledger_api)
        body = json.loads(
            tools.recategorize(transaction_id="txn_000004", category="travel")
        )
        self.assertEqual(body["category"], "travel")
        decoy.verify(
            ledger_api.recategorize(transaction_id="txn_000004", category="travel"),
            times=1,
        )


if __name__ == "__main__":
    unittest.main()
