"""Finds the turn of the scroll that every piece of papyrus belongs to, without a person.

usage: python turn_numbers.py SCAN SURFACE --center umbilicus.json --z FROM TO --sense ACW
                              --out FOLDER

SCAN is an 8-bit OME-Zarr and SURFACE the prediction of a surface model on the same voxels: local
folders or public HTTPS addresses. The numbers cover the slices FROM to TO of one level (--level,
2 unless given), whose voxels should be about 9 um wide. If SURFACE holds these voxels as another
level, say which with --surface-level. The program counts layers in cubes of that level and, where
the sheets are pressed together, of the level twice as fine (leave out with --coarse).

FOLDER gets
  relative_windings.json  strings of points across the turns, an input that fit_spiral.py reads
  numbers.npz             every point (z, y, x in voxels of the level) with its number, its piece
                          of the network (only numbers of one piece compare), the share of its
                          links that disagree with it and what it would cost at least, up to 12, to
                          change its number against the largest firm block (sure.py). This last
                          one, firm, comes at the very end and can take hours; everything else is
                          written before it, and --no-firm leaves it out
  cubes/                  the solved cubes; a run that was stopped goes on from them, but only
                          with the same scan and prediction
  blocks/                 with --keep, the blocks of --level that were read. Cubes overlap, so
                          without it a block is fetched up to ten times"""

import argparse
import contextlib
import functools
import itertools
import json
import multiprocessing
import os
import pathlib
import sys
import threading
import time
from concurrent.futures import ProcessPoolExecutor

for setting in ("OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS", "VECLIB_MAXIMUM_THREADS"):
    os.environ[setting] = "1"  # before NumPy starts; other numbers round differently
os.environ["OMP_NUM_THREADS"] = "2"

import cubes  # noqa: E402
import curves  # noqa: E402
import network  # noqa: E402
import numpy as np  # noqa: E402
import prices  # noqa: E402
import sheets  # noqa: E402
import sure  # noqa: E402
import volumes  # noqa: E402

APART = 192  # voxels between coarse cubes side by side
STOREY = 160  # voxels between their heights
FULL = 0.02  # share of a cube's middle slice that the prediction must fill, else it is left out
FINER = 2  # voxels of the fine cubes in one of the level
CUBES_PER_PROCESS = 24  # then a new one starts, so that no memory is held for hours
AROUND = "turn numbers around"  # how the names of the strings around the scroll begin
SECTORS, STOREYS, LONGEST = 48, 6, 64  # strings: parts of a turn, parts of the height, points
BROKEN = 0.34  # a node with more than this share of its links broken is left out of the strings
CUBES = 2  # goes up when cubes.py or map3d.py find something else in the same cube


# ---------------------------------------------------------------- the cubes


def starts(first, last, step, shift=0):
    """Where cubes start along an axis: every step, moved by shift, and at both ends."""
    return sorted({first, last, *range(first + shift, last, step)})


def coarse_corners(surface, low, high):
    """Lowest corners of the coarse cubes. They overlap by a quarter, and every other height is
    moved, so that no gap between cubes is a place where a count can slip unseen."""
    size, found = cubes.SIZE, []
    storeys = starts(low, high - size, STOREY)
    planes = surface.slices([z + size // 2 for z in storeys])
    for storey, z in enumerate(storeys):
        move = APART * (storey % 3) // 3
        plane = planes[z + size // 2] > 0
        for y in starts(0, plane.shape[0] - size, APART, move):
            for x in starts(0, plane.shape[1] - size, APART, move):
                if plane[y : y + size, x : x + size].mean() > FULL:
                    found.append((z, y, x))
    return found


def fine_corners(surface, low, high):
    """Lowest corners of the fine cubes, in voxels of the finer level. They lie side by side, and
    every other height is moved by half a cube. surface is still the coarser level."""
    size, reach, found = cubes.SIZE, cubes.SIZE // FINER, []
    storeys = starts(low * FINER, high * FINER - size, size)
    planes = surface.slices([z // FINER + reach // 2 for z in storeys])
    for storey, z in enumerate(storeys):
        move = size // 2 * (storey % 2)
        plane = planes[z // FINER + reach // 2] > 0
        for y in starts(0, plane.shape[0] * FINER - size, size, move):
            for x in starts(0, plane.shape[1] * FINER - size, size, move):
                part = plane[y // FINER : y // FINER + reach, x // FINER : x // FINER + reach]
                if part.mean() > FULL:
                    found.append((z, y, x))
    return found


@functools.cache
def opened(path, level, keep, window):
    """A Volume that a process opens once and then keeps, with its connections."""
    return volumes.Volume(path, level, keep, window)


@contextlib.contextmanager
def whole(file):
    """A file to write to that gets its name only when it is complete."""
    half = file.with_name(f"{file.name}.{os.getpid()}-{threading.get_ident()}.half")
    with half.open("wb") as out:
        yield out
    half.replace(file)


def solve(job):
    """Reads and solves one cube, and keeps its Stack."""
    scan, surface, corner, file = job
    try:
        faces = (opened(*surface).box(corner, cubes.SIZE) > 0).astype(np.uint8) * 255
        stack = cubes.fit(opened(*scan).box(corner, cubes.SIZE), faces, corner)
        with whole(file) as half:
            np.savez_compressed(half, **vars(stack))
    except SystemExit as error:
        raise RuntimeError(str(error)) from error  # the pool only returns ordinary exceptions


def solved(scan, surface, corners, folder, workers):
    """The files of all these cubes, solved now where they are not there yet. scan, surface: what
    opened() takes."""
    folder.mkdir(parents=True, exist_ok=True)
    files = {corner: folder / f"{'_'.join(map(str, corner))}.npz" for corner in corners}
    jobs = [(scan, surface, c, file) for c, file in files.items() if not file.exists()]
    done = len(files) - len(jobs)
    print(f"{len(jobs)} cubes of level {scan[1]} to solve, {done} done", flush=True)
    start, count = time.time(), 0
    for some in itertools.batched(jobs, workers * CUBES_PER_PROCESS):
        # unlike a Pool, this says so and stops if a process dies, as for want of memory
        with ProcessPoolExecutor(workers, multiprocessing.get_context("spawn")) as pool:
            for _ in pool.map(solve, some):
                count += 1
                if count % 50 == 0 or count == len(jobs):
                    print(f"  {count} after {time.time() - start:.0f} s", flush=True)
    return sorted(files.values())


def followed(scan, surface, low, high, folder, workers):
    """What curves.follow() gives, kept like the cubes."""
    file = folder / f"lines_{low}_{high}.npz"
    if not file.exists():
        ends, points, walked = curves.follow(scan, surface, low, high, workers)
        with whole(file) as half:
            np.savez_compressed(half, ends=ends, points=points, walked=walked)
    with np.load(file) as lines:
        print(f"{len(lines['ends']) - 1} lines of the prediction followed", flush=True)
        return lines["ends"], lines["points"], lines["walked"]


# ---------------------------------------------------------------- what is written


def disagreeing(found, off):
    """Share of the links at every node that its number breaks."""
    ends, count = found.ends.ravel(), len(found.points)
    broken = np.bincount(ends, np.repeat(np.abs(off) > 0.5, 2), count)
    return broken / np.maximum(np.bincount(ends, minlength=count), 1)


def outward(points, number, good, sector):
    """Strings from the center outward: the good nodes of a narrow sector and a sixth of the
    height, dealt out at random, each string in the order of its numbers. [(nodes, turns)]"""
    if not np.any(good):
        return []
    low, high = points[:, 0].min(), points[:, 0].max()
    storey = ((points[:, 0] - low) / (high - low + 1) * STOREYS).astype(int)
    cell = sector * STOREYS + storey
    chance, found = np.random.default_rng(66), []
    for one in np.unique(cell[good]):
        nodes = chance.permutation(np.flatnonzero(good & (cell == one)))
        for string in np.array_split(nodes, -(-len(nodes) // LONGEST)):
            if len(np.unique(number[string])) >= cubes.SHORTEST:
                string = string[np.argsort(number[string], kind="stable")]
                found.append((string, number[string] - number[string[0]]))
    return found


def around(number, good, sector, count):
    """Strings that visit each occupied sector once, picking one good node at random heights
    and distances. They tell the fit how the sectors belong together: with strings outward alone
    it can move a quarter of the scroll by a turn and keep every one of them right. Where a string
    crosses angle 0, the number of one and the same sheet falls by one, which is given back here.
    """
    chance, drawn = np.random.default_rng(66), []
    filled = np.unique(sector[good])
    # The fitter takes the shorter arc between consecutive points. Never walk across
    # a gap that might reach half a turn. Two opposite bins have no safe order.
    gaps = (np.roll(filled, -1) - filled) % SECTORS
    wide = np.flatnonzero(2 * gaps >= SECTORS)
    if len(filled) < 2 or len(wide) > 1:
        return []
    for one in filled:
        nodes = np.flatnonzero(good & (sector == one))
        drawn.append(chance.choice(nodes, count, replace=len(nodes) < count))
    found = []
    for nodes in np.array(drawn).T:
        start = (wide[0] + 1) % len(filled) if len(wide) else chance.integers(len(filled))
        past = np.arange(len(filled)) >= len(filled) - start
        nodes = np.roll(nodes, -start)
        turns = number[nodes] + past
        found.append((nodes, turns - turns.min()))
    return found


def windings(points, number, good, spiral):
    """The good nodes as strings for the spiral fit, in the format of its relative windings: some
    outward, and as many around the scroll when the sectors permit."""
    sector = np.minimum((spiral.angle(points) * SECTORS).astype(int), SECTORS - 1)
    strings = outward(points, number, good, sector)
    names = [f"turn numbers {k + 1}" for k in range(len(strings))]
    if strings:
        rings = around(number, good, sector, len(strings))
        strings += rings
        names += [f"{AROUND} {k + 1}" for k in range(len(rings))]
    found = {}
    for key, (name, (nodes, turns)) in enumerate(zip(names, strings), start=1):
        rows = {}
        for k, (node, turn) in enumerate(zip(nodes, turns)):
            place = points[node, ::-1].tolist()
            rows[str(1000 * key + k)] = {"p": place, "wind_a": float(turn), "creation_time": 0}
        found[str(key)] = {
            "name": name,
            "metadata": {"winding_is_absolute": False},
            "color": [0.0, 0.0, 0.0],
            "points": rows,
        }
    return {"vc_pointcollections_json_version": "1", "collections": found}


# ---------------------------------------------------------------- the command


def arguments():
    """The command line."""
    layout = argparse.RawDescriptionHelpFormatter
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=layout)
    parser.add_argument("scan")
    parser.add_argument("surface")
    parser.add_argument("--center", required=True, help="umbilicus JSON, in voxels of level 0")
    parser.add_argument("--center-level", type=int, default=0, help="if it is in another level's")
    parser.add_argument("--z", nargs=2, type=int, required=True, metavar=("FROM", "TO"))
    parser.add_argument("--level", type=int, default=2, help="where voxels are about 9 um wide")
    parser.add_argument("--surface-level", type=int,
                        help="the level of SURFACE with the same voxels, if its number is another")
    parser.add_argument("--sense", choices=("ACW", "CW"), required=True,
                        help="spiral_outward_sense of the spiral fit: ACW if z runs from top to "
                             "bottom in a right-handed scan, else CW")
    parser.add_argument("--tracks", type=pathlib.Path, help=".vctracks folder of the spiral fit")
    parser.add_argument("--coarse", action="store_true", help="leave out the finer level")
    parser.add_argument("--within", type=int, metavar="VOXELS",
                        help="only so far from the center line, up to the next whole blocks")
    parser.add_argument("--keep", action="store_true", help="keep the blocks that were read")
    parser.add_argument("--no-firm", action="store_true",
                        help="end when the numbers are written, without the marks firm")
    parser.add_argument("--workers", type=int, default=max(1, (os.cpu_count() or 2) - 2))
    parser.add_argument("--out", type=pathlib.Path, required=True)
    given = parser.parse_args()
    if given.surface_level is None:
        given.surface_level = given.level
    if given.z[1] - given.z[0] < cubes.SIZE:
        parser.error(f"--z must span at least {cubes.SIZE} slices")
    if min(given.level, given.surface_level) < 1 and not given.coarse:
        parser.error("there is no finer level than 0; give --coarse")
    if given.workers < 1:
        parser.error("--workers must be at least 1")
    if given.within is not None and given.within < cubes.SIZE // 2:
        parser.error(f"--within must be at least {cubes.SIZE // 2}")
    return given


def sources(given, level, window=None):
    """What opened() takes for the scan and for the prediction. Only blocks of --level are worth
    keeping: the finer cubes lie side by side. window: what near_center() gives."""
    keep = given.out / "blocks" if given.keep and level == given.level else None
    apart = given.surface_level - given.level
    paths = {"scan": (given.scan, level), "surface": (given.surface, level + apart)}
    if window:
        window = tuple(side * 2 ** (given.level - level) for side in window)
    return [(*which, keep and keep / name, window) for name, which in paths.items()]


def inputs(given):
    """[(level, voxels of it in one of --level, scan, prediction)], checked before the long work."""
    pairs = []
    for level, finer in ((given.level, 1), (given.level - 1, FINER))[: 1 if given.coarse else 2]:
        scan, surface = (volumes.Volume(*where) for where in sources(given, level))
        volumes.check_pair(scan, surface, given.level == given.surface_level)
        pairs.append((level, finer, scan, surface))
    shape, finest = pairs[0][2].shape, pairs[-1][2].shape
    if min(shape[1:]) < cubes.SIZE:
        raise SystemExit(f"The slices must be at least {cubes.SIZE} voxels wide and high")
    if given.z[0] < 0 or given.z[1] > shape[0]:
        raise SystemExit(f"--z reaches out of the volume, which has {shape[0]} slices")
    if any(abs(fine - finer * coarse) > 1 for fine, coarse in zip(finest, shape)):
        raise SystemExit(f"Level {level} is not twice as fine as {given.level}; give --coarse")
    if len(pairs) == 2:
        for coarse, fine in zip(pairs[0][2:], pairs[1][2:]):
            if not coarse.grid or not fine.grid:
                continue
            if coarse.grid[1] is None or fine.grid[1] is None:
                continue
            actual = np.array(coarse.grid[1])
            expected = FINER * np.array(fine.grid[1])
            within = (0.98 * expected <= actual) & (actual <= 1.02 * expected)
            if not ((expected > 0) & within).all():
                print(f"Warning: voxel sizes at {coarse.path} and {fine.path} are not 2:1 "
                      "within 2%.", flush=True)
                break
    return pairs


def center(given, shape):
    """The center line in voxels of the level. Stops if it cannot belong to this volume."""
    line = volumes.center_line(given.center) / 2.0 ** (given.level - given.center_level)
    if (line[:, 1:] < 0).any() or (line[:, 1:] >= shape[1:]).any():
        raise SystemExit("The center line leaves the volume; is --center-level right?")
    low, high = given.z
    if line[-1, 0] < low or line[0, 0] >= high:
        raise SystemExit("The center line has no point at these slices; is --center-level right?")
    if line[0, 0] > low or line[-1, 0] < high - 1:
        ends = cubes.center_at(line, [low, high - 1])
        if not ((ends >= 0) & (ends < shape[1:])).all():
            raise SystemExit("The extended center line leaves the volume at an end of --z")
        print("Warning: the center line ends within these slices and is drawn on straight.")
    return line


def near_center(given, line, pair):
    """The part of the slices that --within asks for: first and last y, first and last x. It ends
    where blocks of the scan and of the prediction end together."""
    if given.within is None:
        return None
    middle = cubes.center_at(line, np.arange(*given.z))
    side = np.lcm(*(volume.chunks[1:] for volume in pair))
    first = (middle.min(0) - given.within) // side * side
    last = -(-(middle.max(0) + given.within) // side) * side
    return tuple(int(edge) for edge in np.column_stack([np.maximum(first, 0), last]).ravel())


def place(path):
    """The address of a scan, or the whole path of a folder on this computer."""
    return path if "://" in path else os.path.abspath(path)


def keep_apart(folder, pairs, window=None):
    """Stops if the folder holds cubes of another scan, prediction, part or version."""
    file = folder / "inputs.json"
    folder.mkdir(parents=True, exist_ok=True)
    if not file.exists() and any(folder.iterdir()):
        raise SystemExit(f"{folder} holds cubes of an older version; give another --out")
    saved = {"within": None} | json.loads(file.read_text()) if file.exists() else {}
    current = {"cubes": CUBES, "within": window}
    for level, finer, *pair in pairs:
        key = "inputs" if finer == 1 else f"level-{level}"  # keep the old coarse record
        current[key] = [[place(v.path), v.about, v.grid] for v in pair]
        if key in saved:  # an older record may hold the path as it was typed
            saved[key] = [[place(path), *rest] for path, *rest in saved[key]]
    current = json.loads(json.dumps(current))
    if any(key in saved and saved[key] != value for key, value in current.items()):
        raise SystemExit(f"{folder} holds cubes of another scan or prediction; give another --out")
    if current.keys() - saved.keys():
        with whole(file) as half:
            half.write(json.dumps(saved | current).encode())


def incomplete(scan, corners):
    """What to say if a scan on this computer lacks blocks in the middle of cubes to solve, or None.
    A store leaves out empty blocks, so a copy that was cut short looks like a whole one."""
    if "://" in scan.path:
        return None
    needed = np.unique((np.array(corners).reshape(-1, 3) + cubes.SIZE // 2) // scan.chunks, axis=0)
    names = [scan.mark.join(map(str, number)) for number in needed.tolist()]
    gone = [name for name in names if not os.path.exists(volumes.child(scan.path, name))]
    if not gone:
        return None
    return (f"Warning: {scan.path} lacks {len(gone)} of {len(names)} blocks where the prediction "
            f"has sheets, such as {gone[0]}. Is the copy complete?")


def main():
    """Counts, solves and writes."""
    given = arguments()
    pairs = inputs(given)
    _, _, scan, surface = pairs[0]
    spiral = network.Spiral(center(given, scan.shape), given.sense)
    window = near_center(given, spiral.line, (scan, surface))
    if window:
        scan, surface = (volumes.Volume(*where) for where in sources(given, given.level, window))
    keep_apart(given.out / "cubes", pairs, window)
    for name in ("relative_windings.json", "numbers.npz"):
        (given.out / name).unlink(missing_ok=True)

    found = []
    for (level, finer, fitting, _), corners in zip(pairs, (coarse_corners, fine_corners)):
        folder = given.out / f"cubes/level-{level}"
        places = corners(surface, *given.z)
        warning = incomplete(fitting, places)
        if warning:
            print(warning, flush=True)
        files = solved(*sources(given, level, window), places, folder, given.workers)
        found += [network.Cube(file, finer) for file in files]

    traces = [network.tracks(given.tracks)] if given.tracks else []
    lines = followed(scan, surface, *given.z, given.out / "cubes", given.workers)
    links = sheets.added(network.build(found, spiral, traces), sheets.nodes(*lines))
    print(f"{len(links.points)} points, {len(links.ends)} links", flush=True)
    number, off, parts, flow = prices.number(links, spiral)
    piece, doubt = network.pieces(links), disagreeing(links, off)
    main_piece = piece == np.bincount(piece).argmax()
    good = main_piece & (doubt <= BROKEN)
    strings = windings(links.points, number, good, spiral)
    result = {"points": links.points, "number": number, "piece": piece, "disagreeing": doubt}
    with whole(given.out / "numbers.npz") as half:
        np.savez_compressed(half, **result)
    if strings["collections"]:
        with whole(given.out / "relative_windings.json") as half:
            half.write(json.dumps(strings, allow_nan=False).encode())
        turns = np.ptp(number[main_piece]) + 1
        print(f"numbers over {turns} turns; {main_piece.mean():.1%} of the points hang together, "
              f"{good.mean():.1%} are good enough for the {len(strings['collections'])} strings",
              flush=True)
    else:
        print("Too few layers hang together for a string; there is nothing for the fit",
              file=sys.stderr, flush=True)
    if not given.no_firm:
        print("All of it is written. The marks firm come last, in hours at worst; to stop here "
              "loses only them", flush=True)
        left = sure.room(len(number), number, parts, flow)
        firm, _ = sure.firmness(sure.blocks(left), main_piece)
        with whole(given.out / "numbers.npz") as half:
            np.savez_compressed(half, **result, firm=firm)
    if not strings["collections"]:  # only now, so that numbers.npz is complete
        raise SystemExit(1)


if __name__ == "__main__":
    main()
