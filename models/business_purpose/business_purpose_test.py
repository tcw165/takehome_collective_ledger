import unittest

from models.business_purpose.business_purpose import BusinessPurpose, parse_business_purpose


class BusinessPurposeTest(unittest.TestCase):
    def test_parse_known_values(self) -> None:
        self.assertEqual(parse_business_purpose("unknown"), BusinessPurpose.unknown)
        self.assertEqual(parse_business_purpose("business"), BusinessPurpose.business)
        self.assertEqual(parse_business_purpose("personal"), BusinessPurpose.personal)

    def test_parse_unknown_value_raises(self) -> None:
        with self.assertRaises(ValueError):
            parse_business_purpose("maybe")


if __name__ == "__main__":
    unittest.main()
