"""Tests of check_fit.py on made-up fits whose slips are known. python -m unittest test_check_fit"""

import json
import pathlib
import tempfile
import unittest
from unittest import mock

import check_fit
import numpy as np

LOW, HIGH = 0, 600  # slices of the made-up fit


def made(slip):
    """(strings around, what grade_fit.turns gives for them in a fit that lies slip(sector, z) turns off)"""
    chance = np.random.default_rng(3)
    lines, fitted = [], []
    for _ in range(400):
        angle = (np.arange(48) + 0.5) / 48
        height = chance.uniform(LOW, HIGH, 48)
        said = chance.integers(1, 20, 48).astype(float)
        points = np.column_stack([height, angle, angle])
        lines.append((points, said))
        off = [slip(int(a * check_fit.SECTORS), z) for a, z in zip(angle, height)]
        fitted.append((said + angle + off, angle))
    return lines, fitted


def checked(slip):
    """(median offset of each sector, how much each sector changes from the lower to the higher slices)"""
    lines, fitted = made(slip)
    with mock.patch.object(check_fit.grade_fit, "turns", return_value=fitted):
        away, sector = check_fit.differences(None, None, lines)
    changes = check_fit.by_height(lines, away, sector, (LOW + HIGH) / 2)
    offsets = np.array([np.median(away[sector == k]) for k in range(check_fit.SECTORS)])
    return offsets, np.array([np.median(some) for some in changes])


class CheckFit(unittest.TestCase):
    def test_good_fit(self):
        for found in checked(lambda sector, z: 0):
            np.testing.assert_allclose(found, 0, atol=1e-9)

    def test_slip_at_all_heights(self):
        offsets, changes = checked(lambda sector, z: 7 <= sector <= 12)
        np.testing.assert_allclose(offsets - offsets[0], [7 <= k <= 12 for k in range(16)], atol=1e-9)
        np.testing.assert_allclose(changes, 0, atol=1e-9)

    def test_slip_in_the_higher_slices(self):
        """The medians over all heights can miss it. The last column does not."""
        _, changes = checked(lambda sector, z: 7 <= sector <= 12 and z > 300)
        self.assertGreater(changes[7:13].min() - np.delete(changes, range(7, 13)).max(), 0.9)

    def test_missing_sector(self):
        self.assertEqual(check_fit.summary([]), "?")

    def test_order_of_the_points(self):
        """Points are read in the order of their numbers, as the fitter does. Strings that leave the slices do not count."""
        points = {str(k): {"p": [k, 0, 10], "wind_a": k} for k in (10, 9, 2)}
        outside = {"1": {"p": [0, 0, 10], "wind_a": 0}, "2": {"p": [0, 0, HIGH], "wind_a": 1}}
        kinds = {"1": ("turn numbers 1", points), "2": ("turn numbers around 1", points), "3": ("turn numbers 2", outside)}
        with tempfile.TemporaryDirectory() as folder:
            file = pathlib.Path(folder) / "numbers.json"
            file.write_text(json.dumps({"collections": {k: {"name": name, "points": some} for k, (name, some) in kinds.items()}}))
            found = check_fit.strings(file, LOW, HIGH)
        self.assertEqual([said.tolist() for _, said in found["outward"]], [[2, 9, 10]])
        self.assertEqual(len(found["around"]), 1)


if __name__ == "__main__":
    unittest.main()
