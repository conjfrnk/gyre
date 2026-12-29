"""Tests of team_inputs.py on a small SQLite file with the tables of the team's fiber file, without the network.

usage: python -m unittest test_team_inputs"""

import contextlib
import io
import json
import pathlib
import sqlite3
import tempfile
import unittest

import numpy as np

import team_inputs

PAGE = 512  # bytes: small, so that every tree has several levels and every block of points goes on in other pages
BLOCK = 32  # segments of a block


def make(file, curves):
    """An SQLite file of fibers {number: (family, points x y z)}, cut into blocks as the team cuts them."""
    base = sqlite3.connect(file)
    base.executescript(f"""
        PRAGMA page_size = {PAGE};
        CREATE TABLE fibers(id INTEGER PRIMARY KEY, name TEXT NOT NULL, family TEXT NOT NULL);
        CREATE TABLE blocks(id INTEGER PRIMARY KEY, fiber_id INTEGER NOT NULL, first_segment INTEGER NOT NULL, points BLOB NOT NULL, UNIQUE(fiber_id, first_segment));
        CREATE VIRTUAL TABLE block_bounds USING rtree(id, min_x, max_x, min_y, max_y, min_z, max_z);""")
    number = 0
    for fiber, (family, points) in curves.items():
        base.execute("INSERT INTO fibers VALUES (?, ?, ?)", (fiber, f"fiber {fiber}", family))
        for first in range(0, len(points) - 1, BLOCK):
            part, number = points[first : first + BLOCK + 1], number + 1
            base.execute("INSERT INTO blocks VALUES (?, ?, ?, ?)", (number, fiber, first, part.astype("<f8").tobytes()))
            box = np.column_stack([part.min(0), part.max(0)]).ravel()
            base.execute("INSERT INTO block_bounds VALUES (?, ?, ?, ?, ?, ?, ?)", (number, *box.tolist()))
    base.commit()
    base.close()


def ranges(file):
    """What team_inputs.ranges gives for an address, for a file here."""
    data = file.read_bytes()
    return lambda start, length: data[start : start + length]


class SmallFile(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.out = pathlib.Path(folder.name)
        self.file = self.out / "fibers.afv"

    def test_reads_what_sqlite_reads(self):
        random = np.random.default_rng(1)
        make(self.file, {k: ("hv"[k % 2], random.uniform(0, 4000, 3) + random.normal(0, 40, (random.integers(2, 300), 3)).cumsum(0)) for k in range(1, 201)})
        low, high = (-1e9, -1e9, 1500.0), (1e9, 1e9, 2500.0)
        with contextlib.redirect_stdout(io.StringIO()):
            found = team_inputs.curves(ranges(self.file), low, high)

        base = sqlite3.connect(self.file)
        self.addCleanup(base.close)
        self.assertGreater(base.execute("SELECT rtreedepth(data) FROM block_bounds_node WHERE nodeno = 1").fetchone()[0], 0)
        rows = base.execute("""SELECT f.id, f.family, b.first_segment, b.points FROM block_bounds n JOIN blocks b ON b.id = n.id JOIN fibers f ON f.id = b.fiber_id
                               WHERE n.min_z <= ? AND n.max_z >= ? ORDER BY f.id, b.first_segment""", (high[2], low[2])).fetchall()
        expected, ends = {}, {}
        for fiber, family, first, points in rows:
            part = np.frombuffer(points, "<f8").reshape(-1, 3)
            stretches = expected.setdefault(fiber, (family, []))[1]
            if ends.get(fiber) == first:
                stretches[-1] = np.concatenate([stretches[-1], part[1:]])
            else:
                stretches.append(part)
            ends[fiber] = first + len(part) - 1
        self.assertGreater(len(expected), 20)
        self.assertLess(len(expected), 200)
        self.assertEqual(sorted(found), sorted(expected))
        for fiber, (family, stretches) in expected.items():
            self.assertEqual(found[fiber][0], family)
            self.assertEqual(len(found[fiber][1]), len(stretches))
            for mine, theirs in zip(found[fiber][1], stretches):
                np.testing.assert_array_equal(mine, theirs)

    def test_leaves_out_short_pieces(self):
        def straight(length):
            """Along x in the slice 100 of ours, in the file's voxels."""
            x = np.linspace(0, length * team_inputs.FINER, 50)
            return np.column_stack([x, np.zeros_like(x), np.full_like(x, 100 * team_inputs.FINER)])

        make(self.file, {1: ("h", straight(team_inputs.SHORT - 1)), 2: ("v", straight(team_inputs.SHORT + 1))})
        with contextlib.redirect_stdout(io.StringIO()):
            team_inputs.fibers(self.out, 50, 150, ranges(self.file))
        written = list((self.out / "fibers").iterdir())
        self.assertEqual([file.name for file in written], ["000001.json"])
        told = json.loads(written[0].read_text())
        self.assertEqual(told["hv_classification"]["automatic_tag"], "v")
        self.assertEqual(told["control_points"], [told["line_points"][0], told["line_points"][-1]])
        self.assertEqual(told["line_points"][-1], [(team_inputs.SHORT + 1) * team_inputs.FINER, 0, 400])


if __name__ == "__main__":
    unittest.main()
