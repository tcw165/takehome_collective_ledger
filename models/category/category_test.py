import unittest

from models.category.category import Category, parse_category


class CategoryTest(unittest.TestCase):
    def test_parse_known_values(self) -> None:
        self.assertEqual(parse_category("meals"), Category.meals)
        self.assertEqual(parse_category("income"), Category.income)
        self.assertEqual(parse_category("software"), Category.software)
        self.assertEqual(parse_category("travel"), Category.travel)

    def test_parse_null_is_uncategorized(self) -> None:
        self.assertIsNone(parse_category(None))

    def test_parse_unknown_value_raises(self) -> None:
        with self.assertRaises(ValueError):
            parse_category("office")


if __name__ == "__main__":
    unittest.main()
