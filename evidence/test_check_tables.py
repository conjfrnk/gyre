"""Tests of check_tables.py on made-up sheets whose points lie at known distances. python -m unittest test_check_tables"""

import unittest

import check_tables
import numpy as np

HALF = check_tables.FINE // 2  # half a turn as it is stored
HEIGHTS = range(-15 * check_tables.FINE, 15 * check_tables.FINE, 25)  # every constant that the checker tries over 30 turns


def points(*away):
    """Stored turns of ten points for each distance."""
    return np.repeat(away, 10).astype(np.int16)


class HalfATurn(unittest.TestCase):
    """A point exactly half a turn off is wrong. Worked out in fractions of a turn, such points came out right at some heights and wrong at others."""

    def test_group_of_sheets(self):
        """Half of the points lie just less than half a turn below a constant that is tried, the others exactly half a turn above it. So no constant gets both."""
        for height in HEIGHTS:
            value = points(height - HALF + 1, height + HALF).astype(int)
            self.assertAlmostEqual(check_tables.on_sheets(value, np.full(20, 40), [40], {}), 0.5, msg=height)

    def test_whole_sheet(self):
        """Three groups of points, each half a turn from the next. One constant gets two of them."""
        for height in HEIGHTS:
            grades = check_tables.whole({"fit/turns": points(height - HALF, height, height + HALF), "turns/gone": np.zeros(30)}, "fit")
            self.assertAlmostEqual(grades["right"], 2 / 3, msg=height)
            self.assertAlmostEqual(grades["every turn alike"], 2 / 3, msg=height)


class Labels(unittest.TestCase):
    def test_correction(self):
        """Sheets 41 and 42 are the same turn. One constant gets both only if the number of the second is corrected."""
        value, sheet = points(0, -check_tables.FINE).astype(int), np.repeat([41, 42], 10)
        self.assertAlmostEqual(check_tables.on_sheets(value, sheet, [41, 42], {42: -1}), 1)
        self.assertAlmostEqual(check_tables.on_sheets(value, sheet, [41, 42], {}), 0.5)


if __name__ == "__main__":
    unittest.main()
