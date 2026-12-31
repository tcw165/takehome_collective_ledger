import unittest

from models.category.category import Category
from models.category_filter.category_filter import (
    CategoryFilterOptions,
    parse_category_filters,
)


class CategoryFilterTest(unittest.TestCase):
    def test_chip_values_include_uncategorized_when_present(self) -> None:
        options = CategoryFilterOptions(
            categories=["meals", "software"],
            has_uncategorized=True,
        )
        self.assertEqual(
            options.chip_values(),
            ["meals", "software", "uncategorized"],
        )

    def test_parse_repeated_categories_and_uncategorized(self) -> None:
        categories, include_uncategorized = parse_category_filters(
            ["meals", "uncategorized", "meals"]
        )
        self.assertEqual(categories, [Category.meals])
        self.assertTrue(include_uncategorized)

    def test_parse_unknown_category_raises(self) -> None:
        with self.assertRaises(ValueError):
            parse_category_filters(["office"])


if __name__ == "__main__":
    unittest.main()
