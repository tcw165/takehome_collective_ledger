import unittest

from decoy import Decoy

from ledger_api.stores.transaction_store.protocol import TransactionStore
from models.transaction_page.transaction_page import TransactionPage


class TransactionStoreProtocolTest(unittest.TestCase):
    def test_decoy_matches_protocol(self) -> None:
        decoy = Decoy()
        store = decoy.mock(cls=TransactionStore)
        decoy.when(
            store.list_transactions(
                user_id="user_seed",
                limit=50,
                cursor=None,
                categories=[],
                include_uncategorized=False,
                posted_from=None,
                posted_to=None,
                account_id=None,
                status=None,
            )
        ).then_return(TransactionPage(transactions=[], next_cursor=None))
        page = store.list_transactions(
            user_id="user_seed",
            limit=50,
            cursor=None,
            categories=[],
            include_uncategorized=False,
            posted_from=None,
            posted_to=None,
            account_id=None,
            status=None,
        )
        self.assertEqual(page.transactions, [])
        self.assertIsNone(page.next_cursor)


if __name__ == "__main__":
    unittest.main()
