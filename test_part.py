"""Tests of part.py. What the fitter does with a string is written out again here.

usage: python -m unittest test_part, beside turn_numbers.py"""

import gzip
import json
import math
import pathlib
import random
import subprocess
import sys
import tempfile
import unittest

import numpy as np

import part
import turn_numbers

HEIGHTS = [110, 500, 120, 130, 900, 140]  # of the points of one string, in the order of its turns


def string(heights):
    """A string outward that crosses one turn between two points."""
    points = {str(1000 + k): {"p": [1.0 + k, 2.0, z], "wind_a": float(k)} for k, z in enumerate(heights)}
    return {"name": "turn numbers 1", "metadata": {"winding_is_absolute": False}, "points": points}


def ring(sectors, chance):
    """A string around that stops once in every one of these sectors, anywhere in it."""
    points = {}
    for k, sector in enumerate(sectors):
        angle = (sector + chance.random()) / part.SECTORS * math.tau
        away = chance.uniform(100, 900)
        place = [away * math.cos(angle), away * math.sin(angle), chance.uniform(0, 1000)]
        points[str(1000 + k)] = {"p": place, "wind_a": float(chance.randrange(40))}
    return {"name": f"{part.AROUND} 1", "points": points}


def kept(points, low, high):
    """The turns at the points that the fitter keeps: the longest unbroken run in the slices."""
    best, run = [], []
    for _, point in sorted(points.items(), key=lambda one: int(one[0])):
        run = [*run, point["wind_a"]] if low <= np.float32(point["p"][2]) < high else []
        best = max(best, run, key=len)
    return best if len(best) > 1 else []


def followed(points):
    """The angle of every point around the center in turns, by the short way from one to the next."""
    found, last = {}, None
    for key, point in points.items():
        angle = math.atan2(point["p"][1], point["p"][0]) / math.tau
        if last is not None:
            angle += round(last - angle)
        found[key] = last = angle
    return found


class Part(unittest.TestCase):
    """Strings that go up and down."""

    def test_the_fitter_keeps_every_point(self):
        whole = string(HEIGHTS)
        self.assertEqual(kept(whole["points"], 100, 200), [2, 3])
        cut = part.part({"7": whole}, 100, 200)["7"]
        self.assertEqual(kept(cut["points"], 100, 200), [0, 2, 3, 5])
        self.assertEqual(cut["metadata"], whole["metadata"])
        self.assertEqual(len(whole["points"]), len(HEIGHTS))

    def test_a_single_point_says_nothing(self):
        """The first slice counts and the last does not, as in the fitter."""
        cut = part.part({"7": string([110, 500]), "8": string([200, 199, 100])}, 100, 200)
        self.assertEqual({name: list(one["points"]) for name, one in cut.items()}, {"8": ["1001", "1002"]})

    def test_heights_are_rounded_as_in_the_fitter(self):
        """A point just below the last slice is on it for the fitter, and would break the run."""
        whole = string([110, 199.999999, 120, 99.999999])
        self.assertEqual(kept(whole["points"], 100, 200), [2, 3])
        self.assertEqual(kept(part.part({"7": whole}, 100, 200)["7"]["points"], 100, 200), [0, 2, 3])

    def test_the_longest_piece_stays(self):
        """A string around is cut where 16 of its 48 stops or more are left out in a row."""
        for inside, stay in (([0, 16, 32], [0, 16, 32]), ([0, 1, 2, 19, 20], [0, 1, 2]), ([5, 30, 31], [30, 31])):
            whole = ring(range(part.SECTORS), random.Random(93))
            for k, point in enumerate(whole["points"].values()):
                point["p"][2] = 150 if k in inside else 250
            self.assertEqual(list(part.longest(whole, 100, 200)), [str(1000 + k) for k in stay])

    def test_the_short_way_stays_the_right_one(self):
        """Also where sectors are empty. A gap of less than half a turn may lie within a string."""
        chance = random.Random(93)
        for empty in (range(0), range(20, 28), range(10, 32)):
            sectors = [sector for sector in range(part.SECTORS) if sector not in empty]
            shorter = 0
            for _ in range(500):
                whole = ring(sectors, chance)
                self.assertEqual(part.longest(whole, 0, 1001), whole["points"])
                cut = part.longest(whole, 100, 200)
                before, after = followed(whole["points"]), followed(cut)
                whole_turns = {round(before[key] - after[key], 6) for key in cut}
                self.assertLessEqual(len(whole_turns), 1)
                shorter += len(cut) < sum(100 <= point["p"][2] < 200 for point in whole["points"].values())
            self.assertGreater(shorter, 100)  # or nothing was tested

    def test_the_strings_are_those_of_the_program(self):
        self.assertEqual((part.AROUND, part.SECTORS), (turn_numbers.AROUND, turn_numbers.SECTORS))

    def test_the_command(self):
        """It reads a packed file, writes a plain one, and writes over nothing."""
        with tempfile.TemporaryDirectory() as folder:
            packed, out = pathlib.Path(folder) / "all.json.gz", pathlib.Path(folder) / "part.json"
            data = {"version": "1", "collections": {"7": string(HEIGHTS)}}
            packed.write_bytes(gzip.compress(json.dumps(data).encode()))
            words = [sys.executable, "-B", part.__file__, packed, "100", "200", out]
            told = subprocess.run(words, capture_output=True, text=True, check=True).stdout
            self.assertIn("1 of 1 strings stay, with 4 of the 4 points", told)
            data = json.loads(out.read_text())
            self.assertEqual((data["version"], len(data["collections"]["7"]["points"])), ("1", 4))
            self.assertNotEqual(subprocess.run(words, capture_output=True).returncode, 0)

    def test_files_of_others_are_refused(self):
        """Their names and order do not say where a string may be cut."""
        with tempfile.TemporaryDirectory() as folder:
            marks, out = pathlib.Path(folder) / "marks.json", pathlib.Path(folder) / "part.json"
            marks.write_text(json.dumps({"collections": {"7": string(HEIGHTS) | {"name": "by hand"}}}))
            told = subprocess.run([sys.executable, "-B", part.__file__, marks, "100", "200", out], capture_output=True, text=True)
            self.assertIn("Only for files as turn_numbers.py writes them", told.stderr)
            self.assertFalse(out.exists())


if __name__ == "__main__":
    unittest.main()
