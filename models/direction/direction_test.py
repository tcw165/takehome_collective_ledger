import unittest

from models.direction.direction import Direction, parse_direction


class DirectionTest(unittest.TestCase):
    def test_parse_known_values(self) -> None:
        self.assertEqual(parse_direction("debit"), Direction.debit)
        self.assertEqual(parse_direction("credit"), Direction.credit)

    def test_parse_unknown_value_raises(self) -> None:
        with self.assertRaises(ValueError):
            parse_direction("out")


if __name__ == "__main__":
    unittest.main()
