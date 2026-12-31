"""Category filter chips registered on a user's ledger."""

from pydantic import BaseModel, ConfigDict

from models.category.category import Category, parse_category

UNCATEGORIZED_FILTER = "uncategorized"


class CategoryFilterOptions(BaseModel):
    """Distinct categories present for one user, plus uncategorized when needed."""

    model_config = ConfigDict(frozen=True)

    categories: list[str]
    has_uncategorized: bool

    def chip_values(self) -> list[str]:
        """Chip labels for the transactions filter."""
        values = list(self.categories)
        if self.has_uncategorized:
            values.append(UNCATEGORIZED_FILTER)
        return values


def parse_category_filters(
    values: list[str],
) -> tuple[list[Category], bool]:
    """Parse repeated category query values.

    ``uncategorized`` sets the null-category flag. Unknown strings raise
    ValueError.
    """
    categories: list[Category] = []
    include_uncategorized = False
    seen: set[str] = set()
    for value in values:
        if value == "":
            continue
        if value in seen:
            continue
        seen.add(value)
        if value == UNCATEGORIZED_FILTER:
            include_uncategorized = True
            continue
        parsed = parse_category(value)
        if parsed is None:
            raise ValueError("unknown category")
        categories.append(parsed)
    return categories, include_uncategorized
