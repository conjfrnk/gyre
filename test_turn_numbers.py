"""Tests that need no data of a scroll. Run: python -m unittest -v test_turn_numbers

The last one makes a small scroll of its own, whose turns are known, and runs the whole command."""

import itertools
import json
import pathlib
import subprocess
import sys
import tempfile
import unittest
from types import SimpleNamespace
from unittest import mock

import curves
import grain
import look
import network
import numpy as np
import prices
import sheets
import sure
import turn_numbers
import volumes
from scipy.sparse import csr_matrix

HERE = pathlib.Path(__file__).resolve().parent
PITCH = 16.0  # voxels between the turns of the made-up scrolls
CENTER = 330.0  # their center line, y and x


def store(folder, level, voxels, chunk, filters=None):
    """Writes an array as one level of an uncompressed OME-Zarr."""
    target = folder / str(level)
    target.mkdir(parents=True)
    about = dict(zarr_format=2, shape=voxels.shape, chunks=[chunk] * 3, dtype="|u1", order="C",
                 compressor=None, fill_value=0, filters=filters, dimension_separator="/")
    (target / ".zarray").write_text(json.dumps(about))
    for number in np.ndindex(*(-(-side // chunk) for side in voxels.shape)):
        part = voxels[tuple(slice(k * chunk, (k + 1) * chunk) for k in number)]
        if part.any():
            whole = np.zeros((chunk,) * 3, np.uint8)
            whole[tuple(map(slice, part.shape))] = part
            file = target / "/".join(map(str, number))
            file.parent.mkdir(parents=True, exist_ok=True)
            file.write_bytes(whole.tobytes())


def on_spiral(height, turn, angle):
    """Points of a perfect spiral that winds "ACW"; the number falls by one at angle 0."""
    far = (turn + 1 - angle) * PITCH
    down, right = np.sin(2 * np.pi * angle), np.cos(2 * np.pi * angle)
    return np.column_stack([height, CENTER + far * down, CENTER + far * right])


def flat(folder, center, places, thick, face):
    """Writes the scan of flat sheets side by side, 256 voxels a side, its prediction and a center
    line at center (y, x). Every sheet is thick voxels thick, and its first face voxels are
    predicted."""
    scan = np.full((256,) * 3, 60, np.uint8)
    faces = np.zeros_like(scan)
    for x in places:
        scan[:, 10:246, x : x + thick] = 150
        faces[:, 10:246, x : x + face] = 255
    store(folder / "scan", 0, scan, 128)
    store(folder / "faces", 0, faces, 128)
    line = [dict(zip("zyx", (z, *center))) for z in (0, 300)]
    (folder / "center.json").write_text(json.dumps({"control_points": line}))


def run(folder, *more, program=("turn_numbers.py",)):
    """Runs the command on such a scan. (The finished process, what it wrote to numbers.npz)"""
    words = [*program, folder / "scan", folder / "faces",
             "--center", folder / "center.json", "--z", 0, 256, "--level", 0, "--coarse",
             "--sense", "ACW", "--workers", 4, "--out", folder / "out", *more]
    done = subprocess.run([sys.executable, "-B", *map(str, words)], cwd=HERE,
                          capture_output=True, text=True)
    if not (folder / "out/numbers.npz").exists():
        raise AssertionError(done.stderr)
    with np.load(folder / "out/numbers.npz") as found:
        return done, dict(found)


def straight():
    """The Spiral around a center line that does not bend."""
    return network.Spiral(np.array([[0, CENTER, CENTER], [1000, CENTER, CENTER]]), "ACW")


def cost(value, a, b, asked, price):
    """What numbers cost."""
    return float((np.abs(value[b] - value[a] - asked) * price).sum())


class Volumes(unittest.TestCase):
    """The reader."""

    def volume(self, **metadata):
        """Open a one-voxel array with these changes to its metadata."""
        about = dict(shape=[1] * 3, chunks=[1] * 3, dtype="|u1", **metadata)
        with mock.patch.object(volumes, "read", return_value=json.dumps(about)):
            return volumes.Volume("scan", 0)

    def test_compressor(self):
        """An untrusted name never reaches the codec registry."""
        with mock.patch.object(volumes.numcodecs, "get_codec") as codec:
            with self.assertRaisesRegex(SystemExit, "compressor.*pickle"):
                self.volume(compressor={"id": "pickle"})
            codec.assert_not_called()
            self.volume(compressor={"id": "zlib"})
            codec.assert_called_once_with({"id": "zlib"})

    def test_separator(self):
        """The separator cannot add a folder of its own."""
        with self.assertRaisesRegex(SystemExit, "dimension_separator"):
            self.volume(dimension_separator="/../")

    def test_empty_chunk(self):
        """Only an absent chunk may leave a zero-byte file in the cache."""
        with tempfile.TemporaryDirectory() as name:
            folder = pathlib.Path(name)
            store(folder, 0, np.ones((1, 1, 1), np.uint8), 1)
            chunk, keep = folder / "0/0/0/0", folder / "keep"
            chunk.write_bytes(b"")
            for cache in (None, keep):
                with self.assertRaisesRegex(SystemExit, "zero bytes"):
                    volumes.Volume(folder, 0, cache).block((0, 0, 0))
            self.assertFalse((keep / "0/0/0").exists())
            chunk.unlink()
            self.assertIsNone(volumes.Volume(folder, 0, keep).block((0, 0, 0)))
            self.assertEqual((keep / "0/0/0").read_bytes(), b"")

    def test_query(self):
        """Keep the query in requests for a single file and for a file under a store."""
        with mock.patch.object(volumes, "connection") as connect:
            line = connect.return_value
            line.getresponse.return_value.status = 200
            url = "https://example.invalid/data?versionId=a%2Fb#here"
            volumes.fetch(url)
            line.request.assert_called_with("GET", "/data?versionId=a%2Fb")
            volumes.fetch(volumes.child(url, "0/.zarray"))
            line.request.assert_called_with("GET", "/data/0/.zarray?versionId=a%2Fb")

    def test_box(self):
        """Boxes across blocks and beyond the volume are the voxels of the array, 0 outside."""
        voxels = np.random.default_rng(1).integers(1, 255, (50, 40, 70), np.uint8)
        voxels[:32, :32, :32] = 0  # a block that is not stored
        around = np.pad(voxels, 40)
        with tempfile.TemporaryDirectory() as name:
            store(pathlib.Path(name), 0, voxels, 32)
            volume = volumes.Volume(name, 0)
            for corner in [(0, 0, 0), (-10, 5, 30), (30, 20, 50), (45, -20, 60)]:
                there = tuple(slice(c + 40, c + 40 + 24) for c in corner)
                np.testing.assert_array_equal(volume.box(corner, 24), around[there])


    def test_slices(self):
        """Several slices read in one pass are those of the array."""
        voxels = np.random.default_rng(3).integers(0, 255, (50, 40, 70), np.uint8)
        with tempfile.TemporaryDirectory() as name:
            store(pathlib.Path(name), 0, voxels, 32)
            volume = volumes.Volume(name, 0)
            single, sums = volume.slices([3, 31, 32, 49]), volume.slices([1, 3, 31, 32, 49], 2)
        for z, plane in single.items():
            np.testing.assert_array_equal(plane, voxels[z])
        for z, plane in sums.items():
            np.testing.assert_array_equal(plane, voxels[max(z - 2, 0) : z + 3].sum(0))

    def test_kept(self):
        """What was read once is there without the store, empty blocks too."""
        voxels = np.random.default_rng(4).integers(1, 255, (40, 40, 40), np.uint8)
        voxels[:32, :32, :32] = 0
        with tempfile.TemporaryDirectory() as name:
            folder = pathlib.Path(name)
            store(folder / "far", 0, voxels, 32)
            volume = volumes.Volume(folder / "far", 0, folder / "near")
            first = volume.box((0, 0, 0), 40)
            volume.path = str(folder / "gone")
            np.testing.assert_array_equal(volume.box((0, 0, 0), 40), first)
            np.testing.assert_array_equal(first, voxels)

    def test_broken_block_not_kept(self):
        """Half a block stops the program, and does not stay behind for the next run."""
        voxels = np.full((32, 32, 32), 7, np.uint8)
        with tempfile.TemporaryDirectory() as name:
            folder = pathlib.Path(name)
            store(folder / "far", 0, voxels, 32)
            block = folder / "far/0/0/0/0"
            sound = block.read_bytes()
            block.write_bytes(sound[:1000])
            volume = volumes.Volume(folder / "far", 0, folder / "near")
            with self.assertRaises(ValueError):
                volume.box((0, 0, 0), 32)
            block.write_bytes(sound)
            np.testing.assert_array_equal(volume.box((0, 0, 0), 32), voxels)

    def test_window(self):
        """Blocks outside the window count as empty and are not even asked for."""
        voxels = np.random.default_rng(5).integers(1, 255, (32, 96, 96), np.uint8)
        with tempfile.TemporaryDirectory() as name:
            folder = pathlib.Path(name)
            store(folder, 0, voxels, 32)
            volume = volumes.Volume(folder, 0, window=(32, 64, 0, 64))
            with mock.patch.object(volumes, "read", wraps=volumes.read) as read:
                found = volume.slices([7])[7]
            self.assertEqual(read.call_count, 2)
        expected = np.zeros((96, 96), np.uint8)
        expected[32:64, :64] = voxels[7, 32:64, :64]
        np.testing.assert_array_equal(found, expected)

    def test_refused(self):
        """Voxels that would be read wrongly are refused: filters, and pairs of different shape."""
        voxels = np.ones((40, 40, 40), np.uint8)
        with tempfile.TemporaryDirectory() as name:
            store(pathlib.Path(name), 0, voxels, 32, [{"id": "delta", "dtype": "|u1"}])
            store(pathlib.Path(name), 1, voxels, 32)
            store(pathlib.Path(name), 2, voxels[:32], 32)
            with self.assertRaises(SystemExit):
                volumes.Volume(name, 0)
            with self.assertRaises(SystemExit):
                volumes.check_pair(volumes.Volume(name, 1), volumes.Volume(name, 2))


class Cubes(unittest.TestCase):
    """Where the cubes lie."""

    def test_no_holes(self):
        """The cubes of both levels cover a slab that is full of papyrus, whatever its height."""
        for slices in (256, 415, 576):
            faces = np.ones((slices, 600, 700), np.uint8)
            with tempfile.TemporaryDirectory() as name:
                store(pathlib.Path(name), 0, faces, 128)
                surface = volumes.Volume(name, 0)
                for corners, finer in ((turn_numbers.coarse_corners, 1),
                                       (turn_numbers.fine_corners, turn_numbers.FINER)):
                    side = 256 // finer
                    covered = np.zeros(faces.shape, bool)
                    for corner in corners(surface, 0, slices):
                        low = np.array(corner) // finer
                        covered[tuple(slice(k, k + side) for k in low)] = True
                    self.assertTrue(covered.all())


class Solver(unittest.TestCase):
    """network.py and prices.py."""

    def test_best_of_all(self):
        """exact() finds the best of all answers on networks of five nodes."""
        chance = np.random.default_rng(64)
        pairs = np.array(list(itertools.combinations(range(5), 2)))
        answers = np.array(list(itertools.product([0], *[range(-8, 9)] * 4)))
        for _ in range(50):
            a, b = pairs[chance.random(len(pairs)) < 0.8].T
            asked = chance.integers(-2, 3, len(a))
            price = np.round(chance.uniform(0.3, 1, len(a)), 3)
            best = (np.abs(answers[:, b] - answers[:, a] - asked) * price).sum(1).min()
            found, _ = network.exact(np.zeros(5, int), a, b, asked, price)
            self.assertAlmostEqual(cost(found, a, b, asked, price), best, places=6)

    def test_leaps(self):
        """After leaps() no set of nodes gets better by one of its sizes, and exact() still finds
        the best of all answers."""
        chance = np.random.default_rng(65)
        pairs = np.array(list(itertools.combinations(range(5), 2)))
        sets = np.array(list(itertools.product([0, 1], repeat=5)))
        answers = np.array(list(itertools.product([0], *[range(-8, 9)] * 4)))
        for _ in range(50):
            a, b = pairs[chance.random(len(pairs)) < 0.8].T
            asked, price = chance.integers(-2, 3, len(a)), chance.integers(1, 9, len(a))
            begin = chance.integers(-20, 21, 5)
            for size in (8, 4, 2):
                found = network.leaps(begin, a, b, asked, price, sizes=(size,), worth=0)
                moved = found - size * sets
                each = (np.abs(moved[:, b] - moved[:, a] - asked) * price).sum(1)
                self.assertGreaterEqual(each.min(), cost(found, a, b, asked, price))
            best = (np.abs(answers[:, b] - answers[:, a] - asked) * price).sum(1).min()
            begin = network.leaps(begin, a, b, asked, price)
            found, _ = network.exact(begin, a, b, asked, price)
            self.assertAlmostEqual(cost(found, a, b, asked, price), best)

    def test_groups(self):
        """What moving a group costs is the same in the small network as in the whole one."""
        chance = np.random.default_rng(68)
        pairs = np.array(list(itertools.combinations(range(9), 2)))
        for _ in range(50):
            a, b = pairs[chance.random(len(pairs)) < 0.4].T
            asked, price = chance.integers(-2, 3, len(a)), chance.integers(1, 9, len(a))
            parts = a, b, asked, price.astype(float)
            value = chance.integers(-3, 4, 9)
            group = network.gathered(value, *parts)
            small = network.grouped(value, *parts, group)
            inside = group[a] == group[b]
            fixed = cost(value, *(part[inside] for part in parts))
            move = chance.integers(-5, 6, group.max() + 1)
            self.assertAlmostEqual(cost(move, *small) + fixed, cost(value + move[group], *parts))

    def test_improved(self):
        """improved() never makes numbers worse, and exact() finds the same best price after it."""
        chance = np.random.default_rng(69)
        for _ in range(20):
            true = chance.integers(0, 30, 400)
            a, b = chance.integers(0, 400, (2, 1600))
            a, b = a[a != b], b[a != b]
            wrong = (chance.random(len(a)) < 0.15) * chance.integers(-3, 4, len(a))
            asked = true[b] - true[a] + wrong
            parts = a, b, asked, chance.integers(1, 5, len(a)).astype(float)
            begin = true + chance.integers(-2, 3, 400) * (chance.random(400) < 0.3)
            better = network.improved(begin, *parts)
            self.assertLessEqual(cost(better, *parts), cost(begin, *parts))
            best = [cost(network.exact(value, *parts)[0], *parts) for value in (begin, better)]
            self.assertAlmostEqual(*best)

    def price_steps(self, fewer, more, pairs, together):
        """The links of steps with these odds, priced. pairs: steps that repeat each other."""
        count, none = len(fewer), np.empty((2, 0), int)
        seen = prices.Seen(np.ones(count, bool), np.zeros(count, bool), fewer[:, None],
                           more[:, None], (pairs, none), np.empty((0, 1)), np.empty(0))
        learned = prices.Prices(np.ones(1), np.ones(1), np.array([together, 0]), np.zeros(1),
                                np.zeros(4))
        nodes = np.zeros(2 * count)
        ends = np.arange(2 * count).reshape(2, count).T
        links = network.Network(np.zeros((2 * count, 3)), nodes, nodes, nodes, nodes, ends,
                                np.ones(count), np.full(count, network.STEP), np.ones(count))
        return prices.priced(links, np.ones(count, int), seen, learned)

    def test_price_of_steps(self):
        """A step costs what the odds say, and ever more the further it is from one turn."""
        chance, none = np.random.default_rng(64), np.empty((2, 0), int)
        for _ in range(200):
            fewer, more = chance.uniform(-1, 5, 2)
            parts = self.price_steps(np.array([fewer]), np.array([more]), none, 0)
            each = np.array([cost(np.array([0, turns]), *parts) for turns in range(4)])
            if fewer + more >= 0:
                expected = [fewer, 0, more, more + max(fewer, more)]
                np.testing.assert_allclose(each - each[1], expected, atol=1e-9)
            self.assertTrue((np.diff(each, 2) >= -1e-9).all())

    def test_repeated_steps(self):
        """Three rays that see the same step, with half of their mistakes in common, have one and
        a half votes, not three."""
        pairs = np.array([[0, 1, 0], [1, 2, 2]])
        parts = self.price_steps(np.full(3, 2.0), np.full(3, 2.0), pairs, 0.5)
        no_turn, one_turn = np.zeros(6, int), np.array([0, 0, 0, 1, 1, 1])
        self.assertAlmostEqual(cost(no_turn, *parts) - cost(one_turn, *parts), 2.0 * 1.5)

    def test_prices_too_high(self):
        """Prices that SciPy's cuts would silently cut short are refused."""
        a, b, asked = np.zeros(2, int), np.ones(2, int), np.array([0, 1])
        with self.assertRaises(OverflowError):
            network.exact(np.zeros(2, int), a, b, asked, np.full(2, 1.2e6))

    def test_price_of_a_difference(self):
        """between() is what the best numbers cost more in which a difference is one turn off."""
        chance = np.random.default_rng(66)
        pairs = np.array(list(itertools.combinations(range(4), 2)))
        answers = np.array(list(itertools.product([0], *[range(-9, 10)] * 3)))
        for _ in range(40):
            a, b = pairs[chance.integers(0, len(pairs), 8)].T
            parts = a, b, chance.integers(-1, 2, 8), chance.integers(1, 6, 8).astype(float)
            number, flow = network.exact(np.zeros(4, int), *parts)
            left = sure.room(4, number, parts, flow)
            prices_ = (np.abs(answers[:, b] - answers[:, a] - parts[2]) * parts[3]).sum(1)
            found = sure.blocks(left, range(1, 12))
            for i, j in pairs:
                off = answers[:, j] - answers[:, i] - (number[j] - number[i])
                more = [prices_[off == turn].min() - prices_.min() for turn in (1, -1)]
                np.testing.assert_allclose(sure.between(left, i, j), more)
                for level, block in found.items():
                    self.assertEqual(block[i] == block[j], min(more) >= level)

    def test_blocks(self):
        """Two points are in one block exactly when every cut between them is wide enough."""
        chance = np.random.default_rng(873)
        for _ in range(60):
            size = chance.integers(2, 10)
            free = chance.integers(0, 12, (size, size)) * (chance.random((size, size)) < 0.25)
            np.fill_diagonal(free, 0)
            sides = (np.arange(2**size)[:, None] >> np.arange(size)) & 1
            width = (sides @ free * (1 - sides)).sum(1)
            least = np.full((size, size), 10**6)
            for side, wide in zip(sides, width):
                apart = side[:, None] != side
                least[apart] = np.minimum(least[apart], wide)
            levels = np.arange(1, 14)
            found = sure.blocks(csr_matrix(free), levels / network.FRACTION)
            for level in levels:
                block = found[level / network.FRACTION]
                np.testing.assert_array_equal(block[:, None] == block, least >= level)

    def test_senses(self):
        """In scrolls of both senses, a step outward across the cut at angle 0 is one turn."""
        for sense, sign in (("ACW", -1), ("CW", 1)):
            angle = np.array([-0.01, 0.01, 1.01])  # along a spiral that runs outward
            far = PITCH * (5 + angle)
            down = CENTER + far * np.sin(2 * np.pi * angle) * sign
            right = CENTER + far * np.cos(2 * np.pi * angle)
            points = np.column_stack([np.full(3, 30.0), down, right])
            ends, none = np.array([[0, 1], [1, 2]]), None
            links = network.Network(points, none, none, none, none, ends, np.array([0.0, 1.0]),
                                    none, none)
            spiral = straight()._replace(sense=sense)
            np.testing.assert_array_equal(network.wanted(links, spiral), [1, 1])

    def test_broken_offsets(self):
        """Tracks need complete records and ordered offsets covering exactly their points."""
        with tempfile.TemporaryDirectory() as name:
            folder = pathlib.Path(name)
            offsets = folder / "offsets.i64"
            (folder / "coordinates.i32").write_bytes(bytes(48))
            for ends in ([], [1, 4], [0, 6, 3, 4], [0, 5], [0, -1, 4]):
                np.array(ends, "<i8").tofile(offsets)
                with self.assertRaisesRegex(SystemExit, "offsets"):
                    network.tracks(folder)
            offsets.write_bytes(np.array([0, 4], "<i8").tobytes() + b"x")
            with self.assertRaisesRegex(SystemExit, "offsets"):
                network.tracks(folder)

    @mock.patch("os.cpu_count", return_value=None)
    def test_unknown_cpu_count(self, count):
        """All four tree queries still work without a CPU count."""
        points = np.array([[4, 0, 0], [4, 0, 1], [4, 0, 2]])
        zeros = np.zeros(3, int)
        links = network.Network(points, zeros, zeros, np.arange(3), zeros,
                                np.array([[0, 1], [1, 2]]), np.ones(2),
                                np.full(2, network.STEP), np.ones(2))
        self.assertTrue(prices.look(links).step.all())
        self.assertEqual(network.near_tracks(points, points)[0][0, 0], 0)
        trace = np.vstack([points, points + [8, 0, 0]])
        lines = sheets.nodes(np.array([0, 3, 6]), trace, np.zeros(6, bool))
        self.assertEqual(len(lines.ends), 2)
        self.assertEqual(len(sheets.on_lines(points, lines)[0]), 3)

    def test_track(self):
        """A track that runs once and a half around counts the turns between its ends."""
        way = np.linspace(0.6, 2.1, 400)
        trace = on_spiral(np.full(400, 100.0), 10 - np.floor(way), way % 1)
        with tempfile.TemporaryDirectory() as name:
            folder = pathlib.Path(name)
            np.array([0, 400], "<i8").tofile(folder / "offsets.i64")
            np.round(trace).astype("<i4").tofile(folder / "coordinates.i32")
            tracks = network.tracks(folder)
            links = network.along(trace[[0, -1]], straight(), *tracks)
            nowhere = network.along(trace[[0, -1]] + 5000, straight(), *tracks)
        self.assertEqual((len(links), len(nowhere)), (1, 0))
        angle = straight().angle(trace[[0, -1]])
        self.assertEqual(links[0, 2] - np.round(angle[0] - angle[1]), -2)


class Sheets(unittest.TestCase):
    """curves.py, grain.py and sheets.py."""

    def test_edge_junction(self):
        """Three arms survive a cut one pixel from the edge."""
        mask = np.zeros((256, 256), bool)
        mask[254, 32:224] = True
        mask[100:255, 128] = True
        for plane in (mask, mask.T, mask[::-1], mask.T[:, ::-1]):
            self.assertEqual(len(curves.lines(plane)), 3)

    def test_edge_paint(self):
        """Painting a line cannot reach the opposite edge."""
        for row, opposite in ((1, -1), (254, 0)):
            line = np.column_stack([np.full(40, row), np.arange(40)])
            owner, spot = grain.painted([line], (256, 256))
            self.assertFalse(owner[opposite].any() or owner[:, -1].any())
            self.assertFalse(spot[opposite].any())
            self.assertEqual(owner[row, 10], 1)

    def test_no_lines(self):
        """With no retained lines the network of cubes stands alone."""
        lines = sheets.nodes(np.array([0]), np.empty((0, 3), np.int32), np.zeros(0, bool))
        cubes = SimpleNamespace(points=np.ones((3, 3)))
        self.assertEqual(lines.ends.shape, (0, 2))
        self.assertIs(sheets.added(cubes, lines), cubes)

    def test_curves(self):
        """Two bands around a sharp fold give two whole lines; where they touch, both are cut."""
        y, x = np.mgrid[:200, :300]
        depth = y - 40 - np.abs(x - 150)  # the way below a roof with its ridge at x = 150
        bands = ((depth >= 0) & (depth < 6)) | ((depth >= 30) & (depth < 36))
        found = curves.lines(bands & (y < 180))
        self.assertEqual(len(found), 2)
        for line in found:
            self.assertGreater(np.ptp(line[:, 1]), 200)
            self.assertEqual(len(np.unique(np.round(line[:, 0] - np.abs(line[:, 1] - 150), -1))), 1)
        touching = bands & (y < 180) | (np.abs(x - 90) < 2) & (depth >= 0) & (depth < 36)
        self.assertGreater(len(curves.lines(touching)), 3)

    def test_bridge(self):
        """Lines that break off are joined along the layers of the scan, each with its own."""
        x = np.arange(300)
        plane = np.cos(2 * np.pi * (np.arange(200)[:, None] - x / 5) / 14)  # slanted layers
        lines = [np.column_stack([y + x[some] // 5, x[some]])[::2]
                 for y in (42, 70, 98) for some in (slice(10, 120), slice(160, 290))]
        joined = grain.bridges(plane.astype(np.float32), lines)
        both = {frozenset((one, other[:2])) for one, other in joined.items()}
        expected = {frozenset(((k, 1), (k + 1, 0))) for k in (0, 2, 4)}
        self.assertEqual(both, expected)
        found = grain.chains(lines, joined, 2)
        self.assertEqual(len(found), 3)
        for places, walked in found:
            self.assertTrue((np.abs(np.diff(places, axis=0)) <= 3).all())
            self.assertAlmostEqual(walked.sum(), 20, delta=3)

    def test_ring(self):
        """A chain that closes on itself is opened once and loses no line."""
        lines = [np.column_stack([np.full(20, k), np.arange(20)]) for k in range(3)]
        path = np.zeros((4, 2))
        joined = {}
        for k in range(3):
            joined[k, 1], joined[(k + 1) % 3, 0] = ((k + 1) % 3, 0, path), (k, 1, path)
        found = grain.chains(lines, joined, 2)
        self.assertEqual([len(places) for places, _ in found], [64])

    def test_nodes_on_lines(self):
        """Every line gets nodes; they are linked along it, over a bridge and to the next slice,
        and a node of a cube to the line that it lies on."""
        right = np.arange(0, 400, 2)
        trace = np.concatenate([np.column_stack([np.full(200, z), np.full(200, 50), right])
                                for z in (4, 12)])
        walked = np.zeros(400, bool)
        walked[95:105] = True
        lines = sheets.nodes(np.array([0, 200, 400]), trace, walked)
        links = {(*sorted(pair), kind) for pair, kind in zip(lines.ends.tolist(), lines.kind)}
        self.assertEqual(len(lines.points), 9)  # two and two around the bridge, then five
        self.assertEqual({pair[:2] for pair in links if pair[2] == network.BRIDGE}, {(1, 2)})
        self.assertEqual(sum(kind == network.LINE for *_, kind in links), 6)
        for a, b, kind in links:
            if kind == network.SLICE:
                self.assertLessEqual(np.abs(lines.points[a, 2] - lines.points[b, 2]), 96)
        self.assertTrue((np.abs(lines.across @ [0, 1, 0]) == 1).all())
        asked = np.array([[5.0, 51.0, 100.0], [11.0, 49.0, 100.0], [5.0, 60.0, 100.0]])
        own, node = sheets.on_lines(asked, lines)
        self.assertEqual(own.tolist(), [0, 1])
        self.assertEqual(lines.points[node, 0].tolist(), [4, 12])

    def test_slices_far_apart(self):
        """Nothing is tied across slices without a line, and no cube to a line far above it."""
        right = np.arange(0, 400, 2)
        trace = np.concatenate([np.column_stack([np.full(200, z), np.full(200, 50), right])
                                for z in (4, 244)])
        lines = sheets.nodes(np.array([0, 200, 400]), trace, np.zeros(400, bool))
        self.assertNotIn(network.SLICE, lines.kind)
        own, _ = sheets.on_lines(np.array([[5.0, 50.0, 100.0], [100.0, 50.0, 100.0]]), lines)
        self.assertEqual(own.tolist(), [0])

    def test_spread(self):
        """Numbers go on along a chain, pieces without a known one get their own, and the heavier
        vote wins."""
        asked = np.random.default_rng(5).integers(-1, 2, 49)
        a, b = np.r_[np.arange(49), 50], np.r_[np.arange(1, 50), 51]
        known = np.arange(52) == 0
        value = sheets.spread(np.zeros(52, int), known, a, b, np.r_[asked, 2], np.ones(50))
        np.testing.assert_array_equal(value[:50], np.r_[0, np.cumsum(asked)])
        self.assertEqual(value[51] - value[50], 2)
        links = np.array([0, 1]), np.array([2, 2]), np.array([1, 1]), np.array([1.0, 2.0])
        value = sheets.spread(np.array([0, 5, 0]), np.array([True, True, False]), *links)
        self.assertEqual(value.tolist(), [0, 5, 6])


    def test_error_of_a_worker(self):
        """A slice with a prediction but no scan ends the run and says which one it was."""
        planes = {z: np.zeros((64, 64), np.uint8) for z in range(4, 64, 8)}
        sheet = {z: plane.copy() for z, plane in planes.items()}
        sheet[20][30, 4:60] = 1
        scan = SimpleNamespace(slices=lambda heights, around: planes)
        surface = SimpleNamespace(chunks=(64,) * 3, slices=lambda heights: sheet)
        with self.assertRaisesRegex(RuntimeError, "empty at slice 20"):
            curves.follow(scan, surface, 0, 64, 2)


class Strings(unittest.TestCase):
    """What the spiral fit reads."""

    def made(self, sense, part=(0, 1)):
        """The strings of a perfect spiral that winds so, and its center line. part: the angles
        that have points, from and to, in turns. It may run past 1."""
        chance = np.random.default_rng(1)
        angle, turn = chance.uniform(*part, 6000) % 1, chance.integers(1, 15, 6000)
        points = on_spiral(chance.uniform(0, 500, 6000), turn, angle)
        spiral = straight()
        if sense == "CW":
            points[:, 1] = 2 * CENTER - points[:, 1]  # seen in a mirror
            spiral = spiral._replace(sense=sense)
        np.testing.assert_allclose(spiral.angle(points), angle)
        return turn_numbers.windings(points, turn, np.ones(6000, bool), spiral), spiral

    def check(self, strings, spiral):
        """Along every string the distance from the center, less the angle walked, grows by one
        pitch for each turn that it counts. The fitter walks the shorter way from point to point.
        Returns the sectors that each string around visits, and the number of the others."""
        visited, others = [], 0
        for string in strings["collections"].values():
            rows = string["points"].values()
            points = np.array([row["p"][::-1] for row in rows])
            self.assertEqual(len(np.unique(points, axis=0)), len(points))
            angle = spiral.angle(points)
            far = np.hypot(*(points[:, 1:] - CENTER).T) / PITCH
            rest = far + np.unwrap(angle, period=1) - [row["wind_a"] for row in rows]
            np.testing.assert_allclose(rest, rest[0], atol=1e-6)
            if string["name"].startswith(turn_numbers.AROUND):
                visited.append(set((angle * 48).astype(int)))
            else:
                others += 1
        return visited, others

    def test_turns_on_a_spiral(self):
        """All strings are right, also across angle 0 and for both ways to wind."""
        for sense in ("ACW", "CW"):
            visited, others = self.check(*self.made(sense))
            self.assertGreater(others, 10)
            self.assertEqual([len(some) for some in visited], [48] * others)

    def test_center_near_an_edge(self):
        """Where a wide sector has no papyrus, no string around jumps over it."""
        for part, sectors in (((0, 0.25), 12), ((0.8, 1.2), 20), ((0.3, 0.9), 30)):
            for sense in ("ACW", "CW"):
                visited, others = self.check(*self.made(sense, part))
                self.assertEqual(len(visited), others)
                self.assertGreaterEqual(min(map(len, visited)), sectors - 1)

    def test_no_order_around(self):
        """One sector alone, or two that face each other, cannot be put in an order. A part
        without good points gives no string at all."""
        number, good = np.arange(40), np.ones(40, bool)
        for sector in (np.zeros(40, int), np.arange(40) % 2 * 24):
            self.assertEqual(turn_numbers.around(number, good, sector, 5), [])
        points = np.zeros((40, 3))
        self.assertEqual(turn_numbers.outward(points, number, ~good, np.zeros(40, int)), [])


class Command(unittest.TestCase):
    """The whole program."""

    def test_extended_center(self):
        """Both ends must fit, including the last slice but excluding the one beyond it."""
        given = SimpleNamespace(center="line", level=0, center_level=0, z=(0, 256))
        for first, last in ((0, 10), (245, 255)):
            line = np.array([[first, 50, 100], [last, 50, 110]])
            with mock.patch.object(volumes, "center_line", return_value=line):
                with self.assertRaisesRegex(SystemExit, "leaves"):
                    turn_numbers.center(given, (256,) * 3)
        line = np.array([[1, 50, 1], [10, 50, 10]])
        with (mock.patch.object(volumes, "center_line", return_value=line),
              mock.patch("builtins.print") as say):
            np.testing.assert_array_equal(turn_numbers.center(given, (256,) * 3), line)
            self.assertIn("Warning", say.call_args.args[0])

    def test_level_scales(self):
        """A discrepancy on even one axis warns but leaves both levels in use."""
        given = SimpleNamespace(scan="a", surface="b", level=1, surface_level=1, keep=False,
                                coarse=False, z=(0, 256))
        coarse = SimpleNamespace(path="a/1", shape=(256,) * 3, grid=([], [2] * 3, []))
        fine = SimpleNamespace(path="a/0", shape=(512,) * 3, grid=([], [1, 1, 1.01], []))
        for width, warning in ((1.01, False), (1.1, True)):
            fine.grid[1][-1] = width
            with mock.patch.object(volumes, "Volume", side_effect=[coarse, coarse, fine, fine]):
                with mock.patch("builtins.print") as say:
                    self.assertEqual(len(turn_numbers.inputs(given)), 2)
                    self.assertEqual(say.called, warning)

    def test_other_level_of_the_prediction(self):
        """The prediction may count its levels otherwise. Then its scales are not compared."""
        given = SimpleNamespace(scan="a", surface="b", level=2, surface_level=1, keep=False,
                                coarse=False, z=(0, 256))
        opened = []

        def volume(path, level, *_):
            """Voxels that are 4, 2 or 1 of the finest wide, by the count of each store."""
            opened.append((path, level))
            side = 256 if (path, level) in (("a", 2), ("b", 1)) else 512
            return SimpleNamespace(path=f"{path}/{level}", shape=(side,) * 3,
                                   grid=([], [2**level] * 3, []))

        with (mock.patch.object(volumes, "Volume", side_effect=volume),
              mock.patch("builtins.print") as say):
            turn_numbers.inputs(given)
        self.assertEqual(opened, [("a", 2), ("b", 1), ("a", 1), ("b", 0)])
        self.assertFalse(say.called)

    def test_worker_exit(self):
        """The pool can send a missing level back to the parent as an ordinary error."""
        with mock.patch.object(turn_numbers, "opened", side_effect=SystemExit("missing level")):
            with self.assertRaisesRegex(RuntimeError, "missing level"):
                turn_numbers.solve(((), (), (0, 0, 0), None))

    def test_levels_kept_apart(self):
        """Leaving out the fine level never forgets it or prevents adding it later."""
        coarse = SimpleNamespace(path="a/1", about={}, grid=None)
        fine = SimpleNamespace(path="a/0", about={}, grid=None)
        pairs = [(1, 1, coarse, coarse), (0, 2, fine, fine)]
        with tempfile.TemporaryDirectory() as name:
            folder = pathlib.Path(name)
            for levels in (pairs[:1], pairs, pairs[:1]):
                turn_numbers.keep_apart(folder, levels)
            fine.about["chunks"] = [8] * 3
            with self.assertRaisesRegex(SystemExit, "another scan"):
                turn_numbers.keep_apart(folder, pairs)
            turn_numbers.keep_apart(folder, pairs[:1])

    def test_same_folder_typed_otherwise(self):
        """One folder is one scan, however its path is typed."""
        with tempfile.TemporaryDirectory() as name:
            folder = pathlib.Path(name)
            for path in ("a/1", "./a/1", str(pathlib.Path("a/1").absolute())):
                scan = SimpleNamespace(path=path, about={}, grid=None)
                turn_numbers.keep_apart(folder, [(1, 1, scan, scan)])
            scan = SimpleNamespace(path="b/1", about={}, grid=None)
            with self.assertRaisesRegex(SystemExit, "another scan"):
                turn_numbers.keep_apart(folder, [(1, 1, scan, scan)])

    def test_near_center(self):
        """The window holds the whole path of the center and ends where the blocks of both end."""
        pair = [SimpleNamespace(chunks=np.array([size] * 3)) for size in (64, 128)]
        line = np.array([[0, 500, 100], [256, 700, 100]])
        given = SimpleNamespace(within=150, z=(0, 257), level=2, surface_level=2, scan="a",
                                surface="b", keep=False)
        window = turn_numbers.near_center(given, line, pair)
        self.assertEqual(window, (256, 896, 0, 256))
        fine = turn_numbers.sources(given, 1, window)
        self.assertEqual(fine[0], ("a", 1, None, (512, 1792, 0, 512)))
        given.within = None
        self.assertIsNone(turn_numbers.near_center(given, line, pair))

    def test_parts_kept_apart(self):
        """Cubes of a part and of the whole never share a folder, nor do those of an older version
        that knew no parts."""
        scan = SimpleNamespace(path="a/1", about={}, grid=None)
        pairs, part = [(1, 1, scan, scan)], (0, 128, 0, 128)
        with tempfile.TemporaryDirectory() as name:
            folder = pathlib.Path(name)
            turn_numbers.keep_apart(folder, pairs)
            older = json.loads((folder / "inputs.json").read_text())
            del older["within"]
            (folder / "inputs.json").write_text(json.dumps(older))
            with self.assertRaisesRegex(SystemExit, "another"):
                turn_numbers.keep_apart(folder, pairs, part)
            turn_numbers.keep_apart(folder, pairs)
            turn_numbers.keep_apart(folder / "part", pairs, part)
            turn_numbers.keep_apart(folder / "part", pairs, part)
            with self.assertRaisesRegex(SystemExit, "another"):
                turn_numbers.keep_apart(folder / "part", pairs)

    def test_incomplete_copy(self):
        """A local scan without a block that the cubes need is pointed out before the long work."""
        voxels = np.ones((32, 32, 96), np.uint8)
        with tempfile.TemporaryDirectory() as name:
            store(pathlib.Path(name), 0, voxels, 32)
            scan = volumes.Volume(name, 0)
            with mock.patch.object(turn_numbers.cubes, "SIZE", 32):
                self.assertIsNone(turn_numbers.incomplete(scan, [(0, 0, 0), (0, 0, 64)]))
                (pathlib.Path(name) / "0/0/0/2").unlink()
                self.assertIn("1 of 2", turn_numbers.incomplete(scan, [(0, 0, 0), (0, 0, 64)]))

    def test_temporary_names(self):
        """Two writers can finish in either order without sharing a temporary file."""
        with tempfile.TemporaryDirectory() as name:
            file = pathlib.Path(name) / "out"
            with turn_numbers.whole(file) as first:
                first.write(b"first")
                with mock.patch("threading.get_ident", return_value=-1):
                    with turn_numbers.whole(file) as second:
                        second.write(b"second")
                self.assertEqual(file.read_bytes(), b"second")
            self.assertEqual(file.read_bytes(), b"first")

    def test_stale_outputs(self):
        """A stop at the first cube leaves neither result from the previous slab."""
        with tempfile.TemporaryDirectory() as name:
            folder = pathlib.Path(name)
            files = [folder / leaf for leaf in ("numbers.npz", "relative_windings.json")]
            for file in files:
                file.touch()
            given = SimpleNamespace(out=folder, z=(0, 256), sense="ACW", within=None)
            scan = SimpleNamespace(path="a", about={}, grid=None, shape=(256,) * 3)
            with (mock.patch.object(turn_numbers, "arguments", return_value=given),
                  mock.patch.object(turn_numbers, "inputs", return_value=[(0, 1, scan, scan)]),
                  mock.patch.object(turn_numbers, "center", return_value=straight().line),
                  mock.patch.object(turn_numbers, "coarse_corners", side_effect=SystemExit)):
                with self.assertRaises(SystemExit):
                    turn_numbers.main()
            self.assertFalse(any(file.exists() for file in files))

    def test_too_few_layers(self):
        """Without a string there is nothing for the fit. The command says so and ends with an
        error, but only when the numbers are complete, with the marks firm unless --no-firm."""
        with tempfile.TemporaryDirectory() as name:
            folder = pathlib.Path(name)
            flat(folder, center=(80, 85), places=(115, 131, 147), thick=8, face=3)
            runs = [run(folder), run(folder, "--no-firm")]
            self.assertFalse((folder / "out/relative_windings.json").exists())
        for done, _ in runs:
            self.assertEqual(done.returncode, 1, done.stderr)
            self.assertIn("Too few layers hang together", done.stderr)
        full, short = (found for _, found in runs)
        self.assertEqual(full.keys() - short.keys(), {"firm"})
        self.assertEqual(full["firm"].shape, full["number"].shape)
        for key, value in short.items():
            np.testing.assert_array_equal(full[key], value)

    def test_stop_at_the_marks(self):
        """The marks firm can take hours. When they begin, all the rest is written, so a stop then
        loses only them."""
        stop = """import sure, turn_numbers
def room(*_): raise SystemExit("stopped at the marks")
sure.room = room
turn_numbers.main()"""
        with tempfile.TemporaryDirectory() as name:
            folder = pathlib.Path(name)
            flat(folder, center=(120, 5), places=range(160, 221, 10), thick=4, face=1)
            strings = folder / "out/relative_windings.json"
            stopped, before = run(folder, program=("-c", stop))
            written = strings.read_bytes()
            done, full = run(folder)
            self.assertEqual(strings.read_bytes(), written)
        self.assertIn("stopped at the marks", stopped.stderr)
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertEqual(full.keys() - before.keys(), {"firm"})
        for key, value in before.items():
            np.testing.assert_array_equal(full[key], value)

    def test_made_up_scroll(self):
        """Nearly all points of a small scroll with noise get their true number, up to a shift."""
        side = 660
        y, x = np.mgrid[:side, :side] - CENTER
        far, angle = np.hypot(y, x) / PITCH, np.arctan2(y, x) / (2 * np.pi) % 1
        depth = ((far + angle) % 1) * PITCH  # voxels behind the written side of a turn
        inside = (far > 3) & (far < 20)
        chance = np.random.default_rng(2)
        scan = np.where(inside & (depth < 8), 150, 60) + chance.normal(0, 12, (256, side, side))
        faces = np.broadcast_to(inside & (depth < 3), scan.shape)
        with tempfile.TemporaryDirectory() as name:
            folder = pathlib.Path(name)
            store(folder / "scan", 0, scan.clip(1, 255).astype(np.uint8), 128)
            store(folder / "faces", 0, faces.astype(np.uint8) * 255, 128)
            points = [{"z": z, "y": CENTER, "x": CENTER} for z in (0, 300)]
            (folder / "center.json").write_text(json.dumps({"control_points": points}))
            command = [sys.executable, "-B", str(HERE / "turn_numbers.py"), str(folder / "scan"),
                       str(folder / "faces"), "--center", str(folder / "center.json"), "--z", "0",
                       "256", "--level", "0", "--coarse", "--sense", "ACW", "--workers", "4",
                       "--keep", "--out", str(folder / "out")]
            subprocess.run([*command, "--no-firm"], check=True)
            with np.load(folder / "out/numbers.npz") as found:
                before = dict(found)
            self.assertNotIn("firm", before)
            subprocess.run(command, check=True)
            with np.load(folder / "out/numbers.npz") as found:
                points, number, piece = found["points"], found["number"], found["piece"]
                self.assertEqual(found["firm"].max(), max(sure.LEVELS))
                for key, value in before.items():  # the marks change nothing else
                    np.testing.assert_array_equal(found[key], value)
            strings = json.loads((folder / "out/relative_windings.json").read_text())
            self.check_picture(folder)
            store(folder / "other", 0, scan.clip(1, 255).astype(np.uint8), 128)
            command[3] = str(folder / "other")
            again = subprocess.run(command, capture_output=True, text=True)
        self.assertIn("another scan", again.stderr)  # its cubes are not taken for the new scan's
        spiral = straight()
        away = np.hypot(points[:, 1] - CENTER, points[:, 2] - CENTER) / PITCH
        true = np.round(away + spiral.angle(points) - 1)
        shift = number - true
        most = [np.unique(shift[piece == k], return_counts=True)[1].max() for k in np.unique(piece)]
        right = sum(most) / len(shift)
        self.assertGreater(len(points), 200)
        self.assertGreater(right, 0.95)
        self.assertGreater(len(strings["collections"]), 10)
        numbers = dict(zip(map(tuple, points[:, ::-1].tolist()), number))
        self.check_strings(strings, numbers, spiral)

    def check_picture(self, folder):
        """In the picture a sheet has one color at one place, and the next turn has the next."""
        last = next((folder / "out/cubes").glob("lines_*.npz"))
        with np.load(last) as lines:  # another run in this folder, which began elsewhere
            other = {key: lines[key] + (key == "points") for key in lines.files}
        np.savez(last.with_name("lines_0_200.npz"), **other)
        height, places, number = look.numbered(folder / "out", 100)
        self.assertLessEqual(abs(height - 100), curves.EVERY)
        points = np.column_stack([np.full(len(places), height), places])
        away = np.hypot(*(places - CENTER).T) / PITCH
        shift = number - np.round(away + straight().angle(points) - 1)
        self.assertGreater((shift == np.median(shift)).mean(), 0.95)
        subprocess.run([sys.executable, "-B", str(HERE / "look.py"), str(folder / "out"),
                        str(folder / "scan"), "--z", "100", "--level", "0", "--out",
                        str(folder / "look.png")], check=True)
        self.assertGreater((folder / "look.png").stat().st_size, 10_000)

    def check_strings(self, strings, number, spiral):
        """The strings hold the points as x, y, z and the differences of their numbers. A string
        around gives one turn back exactly where it crosses angle 0, and there are some."""
        crossed = 0
        for string in strings["collections"].values():
            self.assertFalse(string["metadata"]["winding_is_absolute"])
            places = [tuple(row["p"]) for row in string["points"].values()]
            shifts = [number[p] - row["wind_a"] for p, row in zip(places, string["points"].values())]
            angle = spiral.angle(np.array(places)[:, ::-1])
            around = string["name"].startswith(turn_numbers.AROUND)
            back = np.diff(angle) < 0 if around else np.zeros(len(angle) - 1, bool)
            np.testing.assert_array_equal(-np.diff(shifts), back)
            crossed += back.sum()
        self.assertGreater(crossed, 10)


if __name__ == "__main__":
    unittest.main()
