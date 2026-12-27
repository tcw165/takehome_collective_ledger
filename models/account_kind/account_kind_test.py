import unittest

from models.account_kind.account_kind import AccountKind, parse_account_kind


class AccountKindTest(unittest.TestCase):
    def test_parse_known_values(self) -> None:
        self.assertEqual(parse_account_kind("checking"), AccountKind.checking)
        self.assertEqual(parse_account_kind("card"), AccountKind.card)

    def test_parse_unknown_value_raises(self) -> None:
        with self.assertRaises(ValueError):
            parse_account_kind("savings")


if __name__ == "__main__":
    unittest.main()
