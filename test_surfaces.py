"""Tests of surfaces.py that need no data of a scroll.

run: python -m unittest -v test_surfaces

The last ones make a small scroll whose sheet is known, with a hole in it and with a piece whose
number is wrong, wound either way, and run the whole command."""

import json
import pathlib
import subprocess
import sys
import tempfile
import types
import unittest

import numpy as np

import sheets
import surfaces
from making import cut, flat, lines, order, smooth, start, support, tifxyz, touching
from test_turn_numbers import store

HERE = pathlib.Path(__file__).resolve().parent


def grid(height, width, step=32.0):
    """A flat sheet in the plane y = 0: rows x columns x 3, as x, y, z."""
    row, column = np.mgrid[:height, :width] * step
    return np.stack([column, np.zeros_like(row), row + step], -1)


class Lines(unittest.TestCase):
    """Where along the sheet the points of a line lie."""

    along = np.linspace(1.1, 3.4, 60)  # a line that winds more than twice around a small core

    def counted(self, points, nodes, number, angle=None):
        """followed() for one line. nodes: which of its points have a number; each is the node of
        the points up to halfway to the next one."""
        node = np.abs(np.arange(len(points))[:, None] - nodes).argmin(1)
        found = types.SimpleNamespace(trace=points, node=node, points=points[nodes])
        angle = -self.along % 1 if angle is None else angle
        return lines.followed(found, np.array([0, len(points)]), np.array(number, float), angle)

    def points(self):
        """The points z, y, x of the line, wound counterclockwise around 0, 0."""
        far, around = 3 + self.along, 2 * np.pi * self.along
        return np.stack([0 * far, -far * np.sin(around), far * np.cos(around)], -1)

    def test_small_core(self):
        """One number in the middle is enough, though the line goes on for more than a turn."""
        along, goes_on = self.counted(self.points(), [30], [3])
        np.testing.assert_allclose(along, self.along)
        self.assertEqual(goes_on.tolist(), [True] * 59 + [False])

    def test_jump(self):
        """No number is carried across a jump, and the line does not go on there."""
        points = self.points()
        points[40:, 1] += 50
        along, goes_on = self.counted(points, [30], [3])
        np.testing.assert_allclose(along[:40], self.along[:40])
        self.assertTrue(np.isnan(along[40:]).all())
        self.assertEqual(np.flatnonzero(~goes_on).tolist(), [39, 59])

    def test_wrong_sense(self):
        """Numbers of the other sense are refused."""
        nodes = [5, 30, 55]
        number = np.ceil(self.along[nodes])
        np.testing.assert_allclose(self.counted(self.points(), nodes, number)[0], self.along)
        with self.assertRaisesRegex(SystemExit, "sense"):
            self.counted(self.points(), nodes, number, self.along % 1)


class Order(unittest.TestCase):
    """Turns stay in their order."""

    def test_any_shape(self):
        """Turns in a complete muddle get into their order, and an order that is there stays."""
        chance = np.random.default_rng(1)
        along = np.arange(0, 4 + 1e-9, 1 / 300)
        rays = order.Rays(along)
        clean = 50 + 12 * np.tile(along, (3, 1))
        least = np.full(clean.shape, 3.0)
        weight = np.ones(clean.shape)
        np.testing.assert_allclose(rays.in_order(clean, least, weight), clean, atol=1e-9)
        muddle = clean + np.repeat(chance.normal(0, 20, (3, 41)), 30, axis=1)[:, : len(along)]
        self.assertGreater(rays.too_close(muddle, least).max(), 10)
        found = rays.in_order(muddle, least, weight)
        self.assertLess(rays.too_close(found, least).max(), 3.0)

    def test_weight(self):
        """What rests on papyrus stays, and what rests on nothing gives way."""
        along = np.arange(0, 2 + 1e-9, 1 / 100)
        radius = np.where(along < 1, 60.0, 50.0)[None]
        weight = np.where(along < 1, 1.0, 0.01)[None]
        found = order.Rays(along).in_order(radius, np.full(radius.shape, 3.0), weight)
        self.assertLess(np.abs(found - radius)[0, 5:95].max(), 0.2)
        self.assertGreater(found[0, 105:195].min(), 62)


class Blocks(unittest.TestCase):
    """Blocks of height."""

    def test_cover(self):
        """Every row lies in a block, whatever their number, and all blocks but one are full."""
        for rows in (5, surfaces.BLOCK, surfaces.BLOCK + 1, 72, 808):
            spans = surfaces.blocks(rows)
            self.assertEqual((spans[0][0], spans[-1][1]), (0, rows))
            for (first, last), (later, _) in zip(spans, spans[1:]):
                self.assertEqual(last - first, surfaces.BLOCK)
                self.assertLess(later, last)

    def test_blend(self):
        """Equal blocks give the same shape; different ones pass over without a step."""
        spans = surfaces.blocks(72)
        whole = np.random.default_rng(2).random((72, 7))
        shape, apart = surfaces.blended([whole[a:b] for a, b in spans], spans, 72)
        np.testing.assert_allclose(shape, whole)
        self.assertEqual(apart.max(), 0)
        parts = [np.full((b - a, 7), float(k)) for k, (a, b) in enumerate(spans)]
        shape, apart = surfaces.blended(parts, spans, 72)
        self.assertLess(np.abs(np.diff(shape, axis=0)).max(), 0.1)
        self.assertEqual(apart.max(), 1)


class Cut(unittest.TestCase):
    """What is kept."""

    def test_kinds(self):
        """A short hole is filled, a wide one stays; papyrus counts beside a line only; places with
        two lines of one number go, except in a short hole with the sheet on one of them."""
        rests = np.full((30, 60), support.LINE, np.uint8)
        twice = np.zeros(rests.shape, bool)
        rests[10:12, 10:12] = support.NOTHING
        rests[10:20, 30:40] = support.NOTHING
        rests[5, 50] = support.PAPYRUS
        rests[20:30, 45:60] = support.PAPYRUS
        twice[2:7, 20:27] = True
        twice[25, 5:20], twice[27, 5:20] = True, True
        rests[27, 5:20] = support.NOTHING
        kind = cut.kinds(rests, twice)
        self.assertTrue((kind[10:12, 10:12] == cut.GAP).all())
        self.assertTrue((kind[11:19, 31:39] == 0).all())
        self.assertEqual(kind[5, 50], support.PAPYRUS)
        self.assertTrue((kind[22:, 47:] == 0).all())
        self.assertTrue((kind[3:6, 21:26] == 0).all())
        self.assertTrue((kind[25, 5:20] == cut.GAP).all())
        self.assertTrue((kind[27, 5:20] == 0).all())

    def test_barred(self):
        """What is barred is neither kept nor filled."""
        rests = np.full((9, 9), support.LINE, np.uint8)
        rests[2, 2] = support.NOTHING
        barred = np.zeros(rests.shape, bool)
        self.assertEqual(cut.kinds(rests, barred, barred)[2, 2], cut.GAP)
        barred[2, 2] = barred[6, 6] = True
        kind = cut.kinds(rests, np.zeros(rests.shape, bool), barred)
        self.assertEqual(np.argwhere(kind == 0).tolist(), [[2, 2], [6, 6]])

    def test_specks(self):
        """A small piece goes, a large one stays."""
        kind = np.zeros((80, 200), np.uint8)
        kind[:, :150], kind[5:15, 180:190] = 3, 3
        left = cut.without_specks(kind, cut.areas(grid(80, 200, 64.0), 2.4))
        self.assertTrue((left[:, :150] == 3).all())
        self.assertFalse(left[:, 150:].any())

    def test_distorted(self):
        """No cell stays that is drawn out or squeezed to more than three times or less than a
        third, not even slantwise, and a tear costs no more than a column. Milder cells stay."""
        kind = np.full((20, 40), 3, np.uint8)
        for way, much, gone in ((0, 2.5, 0), (0, 3.5, 1), (0, 0.4, 0), (0, 0.3, 1), (1, 3.5, 1)):
            points = grid(20, 40)
            points[:, 20:, way] += 32 * (much - 1) if way == 0 else 32 * much
            left = cut.without_distorted(kind, points, 32.0)
            self.assertFalse((cut.distorted(points, 32.0) & cut.cells(left > 0)).any())
            self.assertEqual((left == 0).any(0).sum(), gone, (way, much))
        points = grid(20, 40)
        points[..., 0] += 0.98 * (points[..., 2] - 32)  # rows slide: cells lean by 44 degrees
        self.assertTrue((cut.without_distorted(kind, points, 32.0) == 3).all())
        points[..., 0] += 2 * (points[..., 2] - 32)
        self.assertFalse(cut.cells(cut.without_distorted(kind, points, 32.0) > 0).any())

    def test_area(self):
        """A square centimeter is one."""
        points = grid(11, 21, 416.6666666)
        self.assertAlmostEqual(cut.areas(points, 2.4).sum() / 100, 2.0, places=5)


class Support(unittest.TestCase):
    """What a point rests on where it lies in the end."""

    def test_line_of_its_number(self):
        """Only a line with the number of the point counts, and only within four voxels."""
        points = np.array([[0.0, 0], [0, 20], [0, 40]])
        line = np.array([[0, 3.9], [0, 21], [4.1, 40]])
        found = support.on_a_line(points, np.full(3, 7.4), line, np.array([7.6, 8.4, 7.4]))
        self.assertEqual(found.tolist(), [True, False, False])


class Smooth(unittest.TestCase):
    """The last smoothing."""

    def setUp(self):
        """A leaning sheet of even rows, once clean and once rough by half a voxel across it."""
        row, column = np.mgrid[:30, :60].astype(float)
        self.clean = np.stack([50 + column * 7.4, 100 + column * 3 + row, row * 8], -1)
        across = np.array([-3, 7.4, 0]) / np.hypot(7.4, 3)
        error = np.random.default_rng(1).normal(0, 0.5, row.shape)
        self.rough, self.across = self.clean + error[..., None] * across, across

    def off(self, points):
        """How far points lie from the clean sheet, across it in their slice."""
        return ((points - self.clean) * self.across).sum(-1)

    def test_rough_sheet(self):
        """The roughness goes down, and every point stays in its slice and in its place."""
        found = smooth.smoothed(self.rough, np.ones(self.rough.shape[:2], bool))
        self.assertLess(self.off(found).std(), 0.5 * self.off(self.rough).std())
        np.testing.assert_array_equal(found[..., 2], self.clean[..., 2])
        along = np.array([7.4, 3, 0]) / np.hypot(7.4, 3)
        self.assertLess(np.abs(((found - self.clean) * along).sum(-1)).max(), 0.4)

    def test_hole(self):
        """Nothing reaches over a hole one point wide, and what is cut away does not move."""
        kept = np.ones(self.clean.shape[:2], bool)
        kept[:, 30] = False
        there = self.clean.copy()
        there[:, 31:] += 9 * self.across
        there[:, 30] += 50 * self.across
        np.testing.assert_allclose(smooth.smoothed(there, kept), there, atol=1e-9)


class Touching(unittest.TestCase):
    """The test for crossings."""

    def test_planes(self):
        """Two planes through each other cross in one line of cells, side by side nowhere."""
        one, two = grid(4, 30), grid(4, 30)
        two[..., 1] = 40
        gap = np.full((4, 2, 3), np.nan)
        self.assertEqual(len(touching.crossings(np.concatenate([one, gap, two], 1))), 0)
        two[..., 1] = (two[..., 0] - 15.5 * 32) / 2  # passes the first plane between two columns
        found = touching.crossings(np.concatenate([one, gap, two], 1))
        self.assertEqual(np.unique(found[:, 0]).tolist(), [0, 1, 2])
        self.assertEqual(np.unique(found[:, 1:]).tolist(), [15, 32 + 15])
        self.assertTrue((found[:, 1] != found[:, 2]).all())

    def test_every_pair(self):
        """In a wild sheet it finds what a test of every pair of cells finds."""
        points = grid(2, 60)
        steps = np.random.default_rng(4).normal(0, 25, (2, 60, 2))
        points[..., :2] = np.cumsum(steps, axis=1)
        corners = np.moveaxis(np.stack([points[:, :-1, :2], points[:, 1:, :2]], 2), 1, 0)
        one, two = np.triu_indices(len(corners), 2)
        hit = touching.cross(corners[one], corners[two])
        self.assertGreater(hit.sum(), 20)
        found = touching.crossings(points)[:, 1:]
        found = {tuple(sorted(pair)) for pair in found.tolist() if np.ptp(pair) > 1}
        self.assertEqual(found, set(zip(one[hit].tolist(), two[hit].tolist())))

    def test_slice_by_slice(self):
        """Two triangles meet if they do in one of many slices between the rows, and seldom else."""
        one, two = np.random.default_rng(5).normal(0, 1, (2, 3000, 2, 2, 2))
        for ends in (one, two):  # half of them have their tip in the first row, half in the second
            ends[::2, 0, 1], ends[1::2, 1, 1] = ends[::2, 0, 0], ends[1::2, 1, 0]
        two = two[np.random.default_rng(6).permutation(len(two))]
        part = np.linspace(0, 1, 401)[:, None, None, None]
        (a, b), (c, d) = (
            np.moveaxis(ends[:, 0] * (1 - part) + ends[:, 1] * part, 2, 0) for ends in (one, two)
        )

        def side(p, q, r):
            """On which side of the line from p to q the point r lies."""
            return np.sign(((q - p) * touching.across(r - p)).sum(-1))

        seen = (side(a, b, c) != side(a, b, d)) & (side(c, d, a) != side(c, d, b))
        found = touching.meet(one, two)
        self.assertTrue(found[seen.any(0)].all())
        self.assertLess(np.mean(found & ~seen.any(0)), 0.01)

    def test_hard_cases(self):
        """What a test of one diagonal, of cells without a common corner or of the space between
        rows only would miss."""
        same_plane = np.full((2, 5, 3), np.nan)
        same_plane[:, [0, 1, 3, 4], 0] = [[0, 1, 2, 3], [2, 3, 0, 1]]
        same_plane[:, [0, 1, 3, 4], 1:] = [[[0, 1]], [[0, 2]]]
        at_a_row = np.full((3, 5, 3), np.nan)
        at_a_row[0, :2], at_a_row[1, :2] = [[-1, 0, 1], [1, 0, 1]], [[-1, 0, 2], [1, 0, 2]]
        at_a_row[1, 3:], at_a_row[2, 3:] = [[0, -1, 2], [0, 1, 2]], [[0, -1, 3], [0, 1, 3]]
        side_by_side = np.array(
            [[[-2, 0, 1], [0, 0, 1], [-2, 0.5, 1]], [[-1, 0, 2], [0, 1, 2], [0, -1, 2]]]
        )
        other_diagonal = np.full((2, 5, 3), np.nan)
        other_diagonal[:, [0, 1, 3, 4], 0] = [0, 32, 8, 24]
        other_diagonal[:, [0, 1, 3, 4], 1] = [[0, 0, 2, 2], [0, 32, 26, 26]]
        other_diagonal[:, [0, 1, 3, 4], 2] = [[32], [64]]
        for points in (same_plane, at_a_row, side_by_side, other_diagonal):
            for way in (1, -1):
                self.assertGreater(len(touching.crossings(points[:, ::way])), 0)

    def test_grazing(self):
        """Two sheets that pass a thousandth of a voxel through each other, far from the corner of
        the scan: single precision does not see it."""
        ends = [[13174668, 14945943], [13223257, 14988430]], [[13205342, 14972764], [13162855, 15021353]]
        points = np.full((3, 5, 3), np.nan, np.float32)
        points[:, [0, 1, 3, 4], :2] = np.concatenate(ends) / 2048
        points[..., 2] = 32 * np.arange(3)[:, None] + 1.5
        self.assertEqual(touching.crossings(points).tolist(), [[0, 0, 3], [1, 0, 3]])

    def test_round_a_corner(self):
        """A sheet that turns sharply from one cell to the next does not cross itself. One that
        turns to one side in one row and to the other in the next folds back in between."""
        for way, folds in ((1, []), (-1, [[0, 2, 3], [1, 2, 3]])):
            points = grid(3, 8)
            turned, far = np.radians([120, way * 120, 120])[:, None], 32 * np.arange(1, 5)
            points[:, 4:, 0] = 96 + far * np.cos(turned)
            points[:, 4:, 1] = far * np.sin(turned)
            found = touching.crossings(points)
            self.assertEqual(found[found[:, 2] - found[:, 1] == 1].tolist(), folds)
            self.assertEqual(len(found) > 0, len(folds) > 0)


class Flat(unittest.TestCase):
    """Columns that follow the sheet."""

    def test_slanted_columns(self):
        """On a cylinder whose columns lean, and slide by ten steps at once where the center line
        steps aside, the new ones run straight down at equal steps."""
        radius, step = 2000.0, 32.0
        row, column = np.mgrid[:40, :300]
        lean = (column * step + 15.0 * row + 320.0 * (row > 20)) / radius
        height = row * step
        points = np.stack([radius * np.cos(lean), radius * np.sin(lean), height + 1], -1)
        kind = np.full(row.shape, 3, np.uint8)
        place = flat.coordinate(points, kind, step)
        wanted = lean * radius
        np.testing.assert_allclose(place - place.mean(), wanted - wanted.mean(), atol=1)

    def test_regridded(self):
        """The new points lie on the old curve. A fold and what lies beyond the ends are flagged,
        and so are both sides of an old place that is, also if no new point lies beside it."""
        along = np.linspace(0, 1, 101)
        radius = np.tile(100 + 10 * along, (4, 1))
        place = np.tile(np.arange(101) * 20.0, (4, 1))
        place[1] += 500
        place[2, 50:55] = place[2, 50] - np.arange(5) * 10  # it goes back here
        place[3, 40:42] = 784, 790  # so that three old places lie between two new ones
        bad, twice = np.zeros((2, 4, 101), bool)
        bad[3, 40], twice[0, 10] = True, True
        found = flat.regridded(place, along, radius, 32.0, [bad, twice])
        first, new_along, new_radius, (new_bad, new_twice) = found
        self.assertEqual(first, 0)
        np.testing.assert_allclose(new_radius, 100 + 10 * new_along)
        self.assertEqual(np.flatnonzero(new_bad[0]).tolist(), list(range(63, 79)))
        self.assertTrue(new_bad[1, :15].all())
        self.assertFalse(new_bad[1, 16:75].any())
        self.assertTrue(new_bad[2, 25:40].any())
        self.assertEqual(np.flatnonzero(new_bad[3, :60]).tolist(), [25])
        self.assertEqual(np.flatnonzero(new_twice[0]).tolist(), [6, 7])


class Files(unittest.TestCase):
    """What is written."""

    def test_round_trip(self):
        """A surface comes back as it was, in single precision, with holes, though its files are
        compressed. A row in slice 0 is no hole."""
        points, kind = grid(9, 12) - [0, 0, 32], np.full((9, 12), 3, np.uint8)
        kind[3:5, 4:7] = 0
        along = np.tile(np.linspace(1, 2, 12), (9, 1))
        with tempfile.TemporaryDirectory() as name:
            folder = pathlib.Path(name) / "turn_01"
            about = tifxyz.write(folder, points, along, kind, 32.0, 2.4, {"turn": 1})
            again, same = tifxyz.read(folder)
            for file in folder.glob("*.tif"):
                with tifxyz.Image.open(file) as image:
                    self.assertEqual(image.info["compression"], "tiff_adobe_deflate")
        np.testing.assert_array_equal(same, kind)
        np.testing.assert_array_equal(again[kind > 0], points[kind > 0])
        self.assertTrue(np.isnan(again[kind == 0]).all())
        self.assertEqual(about["scale"], [1 / 32, 1 / 32])
        self.assertEqual(about["turn"], 1)

    def test_level_0(self):
        """The middle of a voxel of level 2 is that of the 4 x 4 x 4 voxels it is the mean of."""
        np.testing.assert_allclose(
            tifxyz.in_level_0(np.array([10.0, 20, 30]), 2), [121.5, 81.5, 41.5]
        )
        np.testing.assert_allclose(
            tifxyz.in_level(np.array([121.5, 81.5, 41.5]), 2), [10.0, 20, 30]
        )

    def test_turn_left_out(self):
        """The turns keep their count if one between them is lost, or all but a scrap of it."""
        points = grid(60, 121, 64.0)
        along = np.tile(np.linspace(4, 7, 121), (60, 1))
        nothing = np.zeros(along.shape, bool)
        kind = np.full(along.shape, 3, np.uint8)
        kind[:, 42:79] = 0
        seams, numbers = np.arange(0, 121, 40), np.array([5, 6, 7])
        sheet = surfaces.Grid(points, along, nothing, nothing, seams, numbers, kind)
        given = types.SimpleNamespace(level=3, um=2.4, sense="ACW")
        with tempfile.TemporaryDirectory() as name:
            left = surfaces.without_scraps(sheet, given.um)
            found = surfaces.write(pathlib.Path(name), left, given)
            again = surfaces.read(pathlib.Path(name), given.sense)
        self.assertEqual([(one["turn"], one["number"]) for one in found], [(1, 5), (3, 7)])
        self.assertEqual(cut.cells(np.isfinite(again[..., 0])).sum(), 2 * 59 * 40)


class Rays(unittest.TestCase):
    """The first shape."""

    def test_ray_without_lines(self):
        """Where no line crosses a ray at some height, the shape next to it goes on."""
        ray = np.arange(5 * start.RAYS).reshape(5, start.RAYS, 1)
        whole = np.tile(40 + 15.0 * ray / start.RAYS, (1, 1, 40))
        turns = whole.copy()
        turns[:, 100:200, 10:30] = np.nan
        np.testing.assert_allclose(start.filled(turns), whole, atol=1.2)

    def test_turn_without_lines(self):
        """A turn that no line crosses anywhere lies halfway between its neighbors, and what lies
        beyond the last one keeps the usual distance."""
        turns = np.full((4, start.RAYS, 10), np.nan)
        turns[0, 100:500], turns[2, 100:500] = 100, 132
        found = start.filled(turns)
        for turn, far in enumerate((100, 116, 132, 148)):
            np.testing.assert_allclose(found[turn, 200:400], far, atol=0.5)


def inside(box, along, height):
    """Whether places of a sheet lie in a part of it: from place to place, from slice to slice."""
    low, high, bottom, top = box
    return (along > low) & (along < high) & (height >= bottom) & (height < top)


class MadeUp:
    """A scroll of six turns around a center line that bends, in voxels of level 0. The command is
    given a center line that can step sideways, though the scroll does not."""

    low, high, size = 16, 144, 380
    ends = 0.1, 5.8  # places along the sheet at which it begins and ends
    hole = 3.30, 3.55, 48, 112  # without any papyrus
    wrong = 4.60, 4.75, 40, 104  # lines have the number of the next turn

    def __init__(self, sense, step):
        """sense: ACW or CW; step: voxels by which the given center line steps aside between slices
        80 and 88."""
        self.sense, self.way, self.step = sense, {"ACW": 1, "CW": -1}[sense], step

    def radius(self, along, height):
        """Distance of the sheet from the center line. It has a dent that wanders with height."""
        dent = np.exp(-((((along % 1) - 0.3 - height / 1500) / 0.05) ** 2))
        return 72 + 16 * along + 9 * dent

    def center(self, height):
        """The center line of the scroll, y and x."""
        return 185 + 0.06 * height, 195 - 0.04 * height

    def given(self, height):
        """The center line that the command is given, y and x."""
        y, x = self.center(height)
        return y + self.step * np.clip((height - 80) / 8, 0, 1), x

    def shifted(self, points):
        """By how many turns more a point z, y, x counts around the given center line."""
        height, *flat = points.T
        around = [
            self.way * np.arctan2(flat[0] - y, flat[1] - x) / (2 * np.pi)
            for y, x in (self.center(height), self.given(height))
        ]
        return (around[0] - around[1] + 0.5) % 1 - 0.5

    def points(self, along, height):
        """Points z, y, x of the sheet in one slice."""
        far, (y, x) = self.radius(along, height), self.center(height)
        around = 2 * np.pi * along
        flat = y - self.way * far * np.sin(around), x + far * np.cos(around)
        return np.stack([np.full_like(along, height), *flat], -1)

    def write(self, folder):
        """Writes the prediction, the center line and the numbers as turn_numbers.py would."""
        fine = np.linspace(*self.ends, 40_000)
        marked = np.zeros((self.high + 16, self.size, self.size), np.uint8)
        for height in range(len(marked)):
            at = self.points(fine[~inside(self.hole, fine, height)], float(height))
            for beside in np.ndindex(3, 3):
                y, x = np.round(at[:, 1:] + 0.7 * (np.array(beside) - 1)).astype(int).T
                marked[height, y, x] = 255
        store(folder / "sheet.zarr", 0, marked, 64)
        line = [(float(z), *map(float, self.given(z))) for z in (0, 80, 88, 200)]
        points = [dict(zip("zyx", point)) for point in line]
        (folder / "center.json").write_text(json.dumps({"control_points": points}))
        self.write_numbers(folder / "numbers", *self.lines(fine), folder / "center.json")

    def lines(self, fine):
        """(where every line ends, the points of all lines, their places along the sheet)"""
        trace, along, ends = [], [], [0]
        for height in range(self.low + 4, self.high, 8):
            hole = inside(self.hole, fine, height)
            for piece in np.split(fine, np.flatnonzero(np.diff(hole)) + 1)[::2]:
                at = np.round(self.points(piece, float(height))).astype(int)
                new = np.r_[True, (np.diff(at, axis=0) != 0).any(1)]
                trace.append(at[new])
                along.append(piece[new])
                ends.append(ends[-1] + new.sum())
        return np.array(ends), np.concatenate(trace), np.concatenate(along)

    def write_numbers(self, folder, ends, trace, along, center):
        """Writes the lines and the numbers of their nodes, some of them wrong."""
        walked = np.zeros(len(trace), bool)
        (folder / "cubes").mkdir(parents=True)
        file = folder / f"cubes/lines_{self.low}_{self.high}.npz"
        np.savez(file, ends=ends, points=trace, walked=walked)
        nodes = sheets.nodes(ends, trace, walked)
        _, first = np.unique(nodes.node, return_index=True)
        at = first + np.array(
            [
                np.flatnonzero((trace[k : k + sheets.APART * 2] == point).all(1))[0]
                for k, point in zip(first, nodes.points)
            ]
        )
        counted = along[at] + self.shifted(nodes.points)
        angle = lines.spiral_of(center, self.sense, 0).angle(nodes.points)
        number = np.round(counted + angle).astype(int)
        number[inside(self.wrong, along[at], nodes.points[:, 0])] += 1
        nothing = np.zeros(len(at), int)
        file = folder / "numbers.npz"
        np.savez(file, points=nodes.points, number=number, piece=nothing, disagreeing=nothing)


class Creased(MadeUp):
    """Thin turns, nothing missing and no wrong number, with a crease in the middle of the height
    that is almost as deep as the turns are apart."""

    hole = wrong = 0, 0, 0, 0
    apart, crease = 9, 84

    def radius(self, along, height):
        """Distance of the sheet from the center line."""
        deep = np.clip((8 - np.abs(height - self.crease)) / 6, 0, 1)
        return 80 + self.apart * along - (self.apart - 1) * deep


class Scroll(unittest.TestCase):
    """The whole command on a small scroll whose sheet is known."""

    def made(self, scroll, folder):
        """Writes the scroll, runs the command and reads its files: (points, kinds, winding) of
        every turn."""
        scroll.write(folder)
        command = [sys.executable, "-B", HERE / "surfaces.py", folder / "numbers"]
        command += [folder / "sheet.zarr", "--center", folder / "center.json", "--level", 0]
        command += ["--z", scroll.low, scroll.high, "--sense", scroll.sense, "--um", 40.0]
        command += ["--workers", 2, "--out", folder / "out"]
        ran = subprocess.run(list(map(str, command)), capture_output=True, text=True)
        self.assertEqual(ran.returncode, 0, ran.stderr)
        told = json.loads((folder / "out/summary.json").read_text())
        self.assertEqual(told["crossings_in_the_files"], 0)
        self.assertEqual(told["turns"], 6)
        turns = []
        for turn in range(1, 7):
            part = folder / f"out/turn_{turn:02d}"
            about = json.loads((part / "meta.json").read_text())
            self.assertEqual((about["turn"], about["number"]), (turn, turn))
            winding = np.asarray(tifxyz.Image.open(part / "winding.tif"), float)
            turns.append((*tifxyz.read(part), winding))
        return turns

    def run_with(self, sense, step=0.0):
        """Makes the scroll, runs the command and checks its files."""
        scroll = MadeUp(sense, step)
        with tempfile.TemporaryDirectory() as name:
            folder = pathlib.Path(name)
            turns = self.made(scroll, folder)
            spiral = lines.spiral_of(folder / "center.json", sense, 0)
            given = lines.read(folder / "numbers", spiral, scroll.low, scroll.high)
            self.check_support(turns, given, lines.frame_of(spiral, scroll.low, scroll.high))
        self.check_layout(turns, scroll)
        self.check_place(turns, scroll)

    def check_layout(self, turns, scroll):
        """Turns share a column, the top of the scroll comes first and columns run inward."""
        for (inner, *_), (outer, *_) in zip(turns, turns[1:]):
            np.testing.assert_array_equal(outer[:, -1], inner[:, 0])
        for points, _, winding in turns:
            height = np.nanmean(points[..., 2], axis=1)
            down = np.diff(height[np.isfinite(height)]) * scroll.way
            self.assertTrue((down > 0).all())
            steps = np.diff(winding, axis=1)
            self.assertTrue((steps[np.isfinite(steps)] < 0).all())

    def check_support(self, turns, given, frame):
        """What is called a line has a point of a line with its number within four voxels, and the
        rows at both ends, which nobody followed, count as filled."""
        for points, kind, winding in turns:
            self.assertFalse((kind[[0, -1]] > cut.GAP).any())
            for row in range(1, len(kind) - 1):
                some = np.flatnonzero(kind[row] == support.LINE)
                height = np.nanmedian(points[row, :, 2])
                line = given.row == np.flatnonzero(frame.slices == height)[0]
                center = frame.center[frame.slices == height]
                at = center + given.radius[line, None] * frame.directions(given.along[line])
                off = np.linalg.norm(points[row, some, None, 1::-1] - at, axis=-1)
                other = np.abs(winding[row, some, None] - given.along[line]) >= 0.5
                off[other | np.isnan(off)] = np.inf
                self.assertLess(off.min(1).max(initial=0), support.NEAR + 0.01)

    def check_place(self, turns, scroll):
        """The files lie on the sheet, have nearly all of it, and leave the hole open."""
        points = np.concatenate([points[kind > 0] for points, kind, _ in turns])[:, ::-1]
        winding = np.concatenate([winding[kind > 0] for _, kind, winding in turns])
        height, y, x = points.T
        center, around = scroll.given(height), 2 * np.pi * winding
        off = (x - center[1]) * np.sin(around) + scroll.way * (y - center[0]) * np.cos(around)
        self.assertLess(np.abs(off).max(), 0.1)  # winding and place belong together
        along = winding - scroll.shifted(points)
        center = scroll.center(height)
        far = np.hypot(y - center[0], x - center[1]) - scroll.radius(along, height)
        self.assertGreater(np.mean(np.abs(far) < 1.5), 0.99)
        self.assertLess(inside(scroll.hole, along, height).sum(), 60)  # its rim; it has 120 places
        places = sum(kind.size for _, kind, _ in turns) * (scroll.ends[1] - scroll.ends[0]) / 6
        self.assertGreater(len(points) / places, 0.92)

    def test_acw(self):
        """The sheet winds counterclockwise outward."""
        self.run_with("ACW")

    def test_cw(self):
        """The sheet winds clockwise outward: the same scroll in a mirror, its top at high z."""
        self.run_with("CW")

    def test_center_line_that_steps(self):
        """The given center line steps sideways. The sheet does not, and none of it is lost."""
        self.run_with("ACW", step=28.0)

    def test_crease(self):
        """The last smoothing does not carry the sheet onto the turn beside it."""
        scroll = Creased("ACW", 0.0)
        with tempfile.TemporaryDirectory() as name:
            turns = self.made(scroll, pathlib.Path(name))
        points = np.concatenate([points[kind > 0] for points, kind, _ in turns])[:, ::-1]
        winding = np.concatenate([winding[kind > 0] for _, kind, winding in turns])
        there = np.abs(points[:, 0] - scroll.crease) < 1
        height, y, x = points[there].T
        center = scroll.center(height)
        far = np.hypot(y - center[0], x - center[1]) - scroll.radius(winding[there], height)
        self.assertGreater(there.sum(), 300)
        self.assertLess(np.mean(np.abs(far) > support.NEAR), 0.03)


if __name__ == "__main__":
    unittest.main()
