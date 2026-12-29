"""Tests of spacing.py on a made-up scroll whose spacing is known: python -m unittest test_spacing"""

import json
import pathlib
import subprocess
import sys
import tempfile
import unittest

import numpy as np

HERE = pathlib.Path(__file__).parent
WIDE, DEEP, MIDDLE = 160, 40, 80  # voxels of the field
APART = 20  # voxels of the numbers from one turn to the next


def made(folder, factor, hole=0, turns=14, rise=0):
    """A field that is right with the given factor, with a hole of so many voxels around the center, and
    strings of points that run outward across turns 1 to turns and up by rise with every turn."""
    store = folder / "field.zarr/4"
    store.mkdir(parents=True)
    about = {"shape": [DEEP, WIDE, WIDE], "chunks": [DEEP, WIDE, WIDE], "dtype": "|u1", "order": "C", "fill_value": 0,
             "compressor": None, "filters": None, "zarr_format": 2}
    (store / ".zarray").write_text(json.dumps(about))
    field = np.full((DEEP, WIDE, WIDE), round(1000 / (factor * 4 * APART)), np.uint8)
    y, x = np.mgrid[:WIDE, :WIDE] - MIDDLE
    field[:, np.hypot(y, x) < hole] = 0
    (store / "0.0.0").write_bytes(field.tobytes())
    strings = {}
    for k in range(12):
        way = np.array([np.sin(k / 12 * 2 * np.pi), np.cos(k / 12 * 2 * np.pi)])
        rows = {}
        for turn in range(1, turns + 1):
            down, right = MIDDLE * 4 + way * turn * APART
            rows[str(turn)] = {"p": [right, down, 20.0 + k + rise * turn], "wind_a": float(turn - 1)}
        strings[str(k)] = {"points": rows}
    first, *_, last = rows.values()  # a string around, whose straight line says nothing
    strings["around"] = {"name": "turn numbers around 1", "points": {"0": first, "1": last | {"wind_a": 99.0}}}
    (folder / "numbers.json").write_text(json.dumps({"collections": strings}))


def answer(folder):
    """What the program prints."""
    words = [sys.executable, "-B", HERE / "spacing.py", folder / "numbers.json", folder / "field.zarr"]
    return subprocess.run(list(map(str, words)), capture_output=True, text=True, cwd=HERE)


class Spacing(unittest.TestCase):
    """The program as a user runs it."""

    def factor(self, **more):
        """Its answer for a made-up scroll."""
        with tempfile.TemporaryDirectory() as folder:
            made(pathlib.Path(folder), **more)
            told = answer(pathlib.Path(folder))
            self.assertEqual(told.returncode, 0, told.stderr)
            return float(told.stdout.split()[-1])

    def test_finds_the_factor(self):
        for factor in (0.17, 0.25):
            self.assertAlmostEqual(self.factor(factor=factor), factor, delta=0.02 * factor)

    def test_a_gap_in_the_field_counts_as_its_mean(self):
        self.assertAlmostEqual(self.factor(factor=0.17, hole=20), 0.17, delta=0.02 * 0.17)

    def test_slanting_strings(self):
        """Sheets stand upright: a string that also climbs crosses no more of them."""
        self.assertAlmostEqual(self.factor(factor=0.17, rise=9), 0.17, delta=0.02 * 0.17)

    def test_says_so_if_nothing_can_be_used(self):
        with tempfile.TemporaryDirectory() as folder:
            made(pathlib.Path(folder), 0.17, turns=5)
            told = answer(pathlib.Path(folder))
        self.assertNotEqual(told.returncode, 0)
        self.assertIn("No string crosses", told.stderr)


if __name__ == "__main__":
    unittest.main()
