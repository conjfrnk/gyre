"""From turn numbers to surfaces that VC3D opens: one tifxyz folder for every turn of a scroll.

usage: python surfaces.py NUMBERS PREDICTION --center umbilicus.json --z LOW HIGH --sense ACW
                          --um 2.399 --out FOLDER [--level 2] [--workers 5]

NUMBERS is a folder that turn_numbers.py has written for the slices LOW to HIGH, PREDICTION the one
that it was given. Nothing else is read: no scan, no ink, no surface that anyone has published.

1. The numbered lines say how far from the center line the sheet lies (making/start.py).
2. It is pulled onto the predicted papyrus, with the turns in their order (making/pull.py, order.py).
3. The sheet gets columns that follow it, so that letters keep their shape (making/flat.py), and
   is smoothed lightly (making/smooth.py).
4. For every point it is looked up what it rests on where it lies now. What rests on nothing is cut
   away, and so are tears and places with two numbers (making/support.py, cut.py).
5. All cells that are near enough are tested for a crossing (making/touching.py), and what crosses
   is cut on both sides.
6. FOLDER gets turn_01 (the innermost) and so on, and summary.json. The files are opened again and
   tested once more.

The layout of a grid is that of the team's own export (surface_orientation.py): the outermost point
in column 0, the top of the scroll in row 0. Neighboring turns share a column."""

import argparse
import json
import multiprocessing
import os
import pathlib
import tempfile
import time
from concurrent.futures import ProcessPoolExecutor
from typing import NamedTuple

for _setting in ("OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS", "VECLIB_MAXIMUM_THREADS"):
    os.environ[_setting] = "1"  # before NumPy starts: every block has one process
os.environ["OMP_NUM_THREADS"] = "1"

import numpy as np  # noqa: E402

from making import cut, flat, lines, pull, smooth, start, support, tifxyz, touching  # noqa: E402

BLOCK, STEP = 48, 32  # rows that are pulled together, and rows from one block to the next
GUARD = 1  # places around a crossing that are cut with it
SCRAP_MM2 = 10.0  # a turn of which less is left gets no file


def blocks(rows):
    """[(first row, last row)] of the blocks. The last one ends with the last row."""
    if rows <= BLOCK:
        return [(0, rows)]
    firsts = [*range(0, rows - BLOCK, STEP), rows - BLOCK]
    return [(first, first + BLOCK) for first in firsts]


def blended(parts, spans, rows):
    """(one shape from those of the blocks, rows x places: how far two of them are apart there).
    Towards its end a block counts less and less, except at the ends of the scroll."""
    places = parts[0].shape[1]
    total, weights = np.zeros((rows, places)), np.zeros((rows, 1))
    low, high = np.full((rows, places), np.inf), np.full((rows, places), -np.inf)
    for part, (first, last) in zip(parts, spans):
        place = np.arange(last - first)
        weight = np.full(len(place), BLOCK - STEP, float)
        if first > 0:
            weight = np.minimum(weight, place + 1)
        if last < rows:
            weight = np.minimum(weight, place[::-1] + 1)
        total[first:last] += part * weight[:, None]
        weights[first:last] += weight[:, None]
        np.minimum(low[first:last], part, out=low[first:last])
        np.maximum(high[first:last], part, out=high[first:last])
    return total / weights, high - low


class Sheet:
    """The long sheet while it is made. along: places along it; radius: rows x places; frame: where
    they lie in the scan."""

    def __init__(self, points, frame, folder, prediction, pool):
        self.frame, self.folder, self.prediction, self.pool = frame, folder, prediction, pool
        rows = len(frame.slices)
        turn, crossed, _ = start.crossings(points, rows)
        turns = start.filled(crossed)
        self.along = start.columns(turn, turns)
        self.radius = start.at_columns(turn, turns, self.along)
        known = np.flatnonzero(np.isfinite(points.along))
        known = known[np.argsort(points.row[known], kind="stable")]
        self.keep(
            row=points.row[known].astype(np.int32),
            place=np.interp(points.along[known], self.along, np.arange(len(self.along))),
            distance=points.radius[known],
            begins=np.searchsorted(points.row[known], np.arange(rows + 1)),
            along=self.along,
        )

    def keep(self, **arrays):
        """Writes arrays where all processes find them."""
        for name, values in arrays.items():
            np.save(self.folder / f"{name}.npy", values)

    def of_blocks(self, work, stage, spans):
        """What work(Task) gives for these blocks of rows."""
        self.keep(radius=self.radius)
        tasks = [
            pull.Task(
                stage,
                self.folder,
                first,
                last,
                lines.Frame(
                    self.frame.slices[first:last], self.frame.center[first:last], self.frame.way
                ),
                self.prediction,
            )
            for first, last in spans
        ]
        return list(self.pool.map(work, tasks))

    def pulled(self):
        """Pulls the sheet onto the papyrus and returns where blocks did not agree (voxels along
        the ray)."""
        spans, apart = blocks(len(self.radius)), None
        for stage in pull.STAGES:
            began = time.time()
            parts = self.of_blocks(pull.pulled, stage, spans)
            before, (self.radius, apart) = (
                self.radius,
                blended(parts, spans, len(self.radius)),
            )
            moved = np.percentile(np.abs(self.radius - before), [50, 90, 99]).round(1).tolist()
            print(f"{stage}: moved by {moved} voxels in 50, 90 and 99% of the places", flush=True)
            if (apart > 0).any():
                print(f"  blocks are {np.percentile(apart[apart > 0], 99):.2f} apart at 99%")
            print(f"  {time.time() - began:.0f} s", flush=True)
        return apart

    def looked_up(self, work):
        """What a function of support.py finds for all rows."""
        rows = len(self.radius)
        spans = [(first, min(first + STEP, rows)) for first in range(0, rows, STEP)]
        return tuple(np.concatenate(part) for part in zip(*self.of_blocks(work, "", spans)))

    def rests_on(self):
        """(rows x places: what the pulled sheet rests on; whether a number is there twice)"""
        return self.looked_up(support.rests_on)

    def at_last(self, points, along):
        """(rows x columns: what the points of the finished grid rest on; whether they lie near
        enough to papyrus to fill a hole). points: z, y, x in the rows of the sheet."""
        self.keep(points=points[..., 1:], counted=along)
        return self.looked_up(support.at_last)


class Grid(NamedTuple):
    """The finished sheet. points: rows x columns x 3, as x, y, z in voxels of level 0; along: their
    place along the sheet in turns; torn, twice: whether they lie in a tear, and between places with
    two lines of their number; seams: the columns at which one turn ends and the next one begins;
    numbers: of the turns between; kind: what each point rests on, 0 where it is cut away."""

    points: np.ndarray
    along: np.ndarray
    torn: np.ndarray
    twice: np.ndarray
    seams: np.ndarray
    numbers: np.ndarray
    kind: np.ndarray = None

    def shown(self):
        """The points, NaN where the sheet is cut away."""
        return np.where(self.kind[..., None] > 0, self.points, np.nan)


def to_the_ends(frame, low, high):
    """(the Frame with a row more at both ends, the row that each of its rows is made from). The
    slices that the program follows begin half a step inside, and the sheet goes on straight from
    there. Equal distances keep the turns in order."""
    line = np.column_stack([frame.slices, frame.center])
    first, last = (
        line[one]
        + (line[one] - line[other]) * (height - line[one, 0]) / (line[one] - line[other])[0]
        for height, one, other in ((low, 0, 1), (high, -1, -2))
    )
    line = np.concatenate([[first], line, [last]])
    rows = np.r_[0, np.arange(len(frame.slices)), len(frame.slices) - 1]
    return lines.Frame(line[:, 0], line[:, 1:], frame.way), rows


def unrolled(frame, along, radius, kind, twice, given):
    """The Grid, not cut yet, of a sheet whose columns kept their angle (making/flat.py). A turn
    ends at the column that is nearest to the ray of angle 0 at most heights."""
    step = start.STEP * 2.0**given.level
    points = tifxyz.in_level_0(frame.points(radius, along), given.level)
    torn = cut.torn(points, step) | (radius <= 0)
    place = flat.coordinate(points, np.where(torn, 0, kind), step)
    begins = np.flatnonzero(along == np.round(along))  # every turn has a column there
    numbers = np.round(along[begins[1:]]).astype(int)
    first, along, radius, flags = flat.regridded(place, along, radius, step, [torn, twice])
    points = tifxyz.in_level_0(frame.points(radius, along), given.level)
    seams = np.round((np.median(place[:, begins], axis=0) - first) / step).astype(int)
    seams[[0, -1]] = 0, points.shape[1] - 1
    if (np.diff(seams) <= 0).any():
        raise SystemExit("A turn has no width: does the center line lie inside the innermost one?")
    return Grid(points, along, *flags, seams, numbers)


def supported(grid, sheet, given, before=None):
    """The Grid with the kind of every point where it lies now. The rows at both ends lie half a
    step outside of what the program followed, so they count as filled."""
    inner = slice(1, -1)
    points = tifxyz.in_level(grid.points[inner], given.level)
    rests, beside = sheet.at_last(points, grid.along[inner])
    if before is not None:
        # Smoothing cannot trade a numbered line for unnumbered papyrus.
        lost = (before.kind[inner] == support.LINE) & (rests != support.LINE)
        grid.points[inner][lost] = before.points[inner][lost]
        grid.along[inner][lost] = before.along[inner][lost]
        rests[lost], beside[lost] = support.LINE, True
    kind = cut.kinds(rests, grid.twice[inner], grid.torn[inner] | ~beside)
    ends = np.minimum(kind[[0, -1]], cut.GAP)
    kind = np.where(grid.torn, 0, np.concatenate([ends[:1], kind, ends[1:]])).astype(np.uint8)
    kind = cut.without_distorted(kind, grid.points, start.STEP * 2.0**given.level)
    return grid._replace(kind=cut.without_specks(kind, cut.areas(grid.points, given.um)))


def smoothed(grid, frame, level):
    """The Grid after making/smooth.py, with the places along the sheet of the moved points."""
    points = smooth.smoothed(grid.points, grid.kind > 0)
    return grid._replace(
        points=points, along=frame.along(tifxyz.in_level(points, level), grid.along)
    )


def crossings_of(rows):
    """touching.crossings() for some rows of the points in a file."""
    file, first, last = rows
    found = touching.crossings(np.array(np.load(file, mmap_mode="r")[first : last + 1]))
    return found + [first, 0, 0]


def crossings(points, folder, pool):
    """Rows and columns of all cells that cross another one. The parts that the processes test
    overlap, so that every row but the first and the last lies inside of one."""
    file = folder / "touching.npy"
    np.save(file, points.astype(np.float32))  # as in the files
    last = len(points) - 1
    parts = pool.map(crossings_of, [(file, k, min(k + 4, last)) for k in range(0, last, 3)])
    return np.unique(np.concatenate(list(parts)), axis=0)


def uncrossed(grid, um, folder, pool):
    """(the Grid without crossings and without small pieces, how many crossings were cut)"""
    count, area = 0, cut.areas(grid.points, um)
    while True:
        grid = grid._replace(kind=cut.without_specks(grid.kind, area))
        found = crossings(grid.shown(), folder, pool)
        if not len(found):
            return grid, count
        count += len(found)
        for row, *both in found:
            for column in both:
                rows = slice(max(row - GUARD, 0), row + GUARD + 2)
                grid.kind[rows, max(column - GUARD, 0) : column + GUARD + 2] = 0


def without_scraps(grid, um):
    """The Grid without the turns of which so little is left that a file would show nothing."""
    area = np.where(cut.cells(grid.kind > 0), cut.areas(grid.points, um), 0)
    kind = grid.kind.copy()
    for first, last in zip(grid.seams, grid.seams[1:]):
        if area[:, first:last].sum() < SCRAP_MM2:
            kind[:, first + 1 : last] = 0  # its ends belong to the turns beside it
    return grid._replace(kind=kind)


def write(out, grid, given):
    """Writes every turn that has a cell and returns what their meta.json say."""
    down = slice(None, None, 1 if given.sense == "ACW" else -1)  # z runs up the scroll in the other
    step, found = start.STEP * 2.0**given.level, []
    for number, first, last in zip(grid.numbers, grid.seams, grid.seams[1:]):
        here = down, slice(last, first - 1 if first else None, -1)  # inward
        if not cut.cells(grid.kind[here] > 0).any():
            continue
        turn = int(number - found[0]["number"]) + 1 if found else 1  # a turn left out leaves a gap
        more = {
            "turn": turn,
            "number": int(number),
            "grid_orientation": {"z_direction_is_top_to_bottom": given.sense == "ACW"},
        }
        values = grid.points[here], grid.along[here], grid.kind[here]
        found.append(tifxyz.write(out / f"turn_{turn:02d}", *values, step, given.um, more))
    return found


def read(out, sense):
    """The long sheet (rows x columns x 3) from the files of all turns, NaN where nothing is."""
    down = slice(None, None, 1 if sense == "ACW" else -1)
    folders = sorted(out.glob("turn_*"), key=lambda folder: int(folder.name.split("_")[1]))
    turns = [tifxyz.read(folder)[0][down, ::-1] for folder in folders]
    numbers = [json.loads((folder / "meta.json").read_text())["number"] for folder in folders]
    parts = []
    for turn, number, following in zip(turns, numbers, [*numbers[1:], None]):
        if following == number + 1:  # the last column is the first one of the next turn
            parts.append(turn[:, :-1])
        else:
            parts.append(np.pad(turn, ((0, 0), (0, 2), (0, 0)), constant_values=np.nan))
    return np.concatenate(parts, 1)


def arguments():
    """The command line."""
    layout = argparse.RawDescriptionHelpFormatter
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=layout)
    parser.add_argument("numbers", type=pathlib.Path)
    parser.add_argument("prediction")
    parser.add_argument("--center", required=True, help="umbilicus JSON, in voxels of level 0")
    parser.add_argument("--z", nargs=2, type=int, required=True, metavar=("LOW", "HIGH"))
    parser.add_argument("--sense", choices=("ACW", "CW"), required=True)
    parser.add_argument("--um", type=float, required=True, help="width of a voxel of level 0")
    parser.add_argument("--level", type=int, default=2, help="the level that was numbered")
    parser.add_argument("--workers", type=int, default=5)
    parser.add_argument("--raw", type=pathlib.Path, help="keep the uncut shape in this file (.npz)")
    parser.add_argument("--out", type=pathlib.Path, required=True)
    return parser.parse_args()


def main():
    """See the top."""
    given = arguments()
    if given.out.exists() and any(given.out.iterdir()):
        raise SystemExit(f"{given.out} is not empty")
    given.out.mkdir(parents=True, exist_ok=True)
    began = time.time()
    spiral = lines.spiral_of(given.center, given.sense, given.level)
    frame = lines.frame_of(spiral, *given.z)
    points = lines.read(given.numbers, spiral, *given.z)
    print(f"{len(points.row)} points of lines read, {time.time() - began:.0f} s", flush=True)
    context = multiprocessing.get_context("spawn")
    with (
        tempfile.TemporaryDirectory() as folder,
        ProcessPoolExecutor(given.workers, context) as pool,
    ):
        folder = pathlib.Path(folder)
        sheet = Sheet(points, frame, folder, (given.prediction, given.level), pool)
        print(f"first shape: {sheet.radius.shape}, {time.time() - began:.0f} s", flush=True)
        first = sheet.radius.copy()
        apart = sheet.pulled()
        rests, twice = sheet.rests_on()
        if given.raw:
            np.savez(
                given.raw,
                along=sheet.along,
                first=first,
                radius=sheet.radius,
                apart=apart,
                rests=rests,
                twice=twice,
                slices=frame.slices,
                center=frame.center,
                way=frame.way,
            )
        frame, rows = to_the_ends(frame, *given.z)
        kind = cut.kinds(rests, twice)
        grid = unrolled(frame, sheet.along, sheet.radius[rows], kind[rows], twice[rows], given)
        print(f"unrolled: {grid.along.shape}, {time.time() - began:.0f} s", flush=True)
        grid = supported(grid, sheet, given)
        grid = supported(smoothed(grid, frame, given.level), sheet, given, before=grid)
        print(f"looked up what it rests on, {time.time() - began:.0f} s", flush=True)
        grid, count = uncrossed(grid, given.um, folder, pool)
        grid = without_scraps(grid, given.um)
        written = write(given.out, grid, given)
        left_out = sorted(set(grid.numbers.tolist()) - {one["number"] for one in written})
        if left_out:
            print(f"turns of which nothing is left: {left_out}", flush=True)
        again = len(crossings(read(given.out, given.sense), folder, pool))
    size = cut.pieces(grid.kind > 0, cut.areas(grid.points, given.um))[1]
    size = np.sort(size)[::-1] / 100
    summary = {
        "slices": given.z,
        "level": given.level,
        "voxel_um": given.um,
        "turns": len(written),
        "numbers_left_out": left_out,
        "area_cm2": float(sum(one["area_cm2"] for one in written)),
        "pieces_cm2": size.round(3).tolist(),
        "crossings_cut": count,
        "crossings_in_the_files": again,
        "seconds": round(time.time() - began),
    }
    (given.out / "summary.json").write_text(json.dumps(summary, indent=1) + "\n")
    print(json.dumps(summary), flush=True)


if __name__ == "__main__":
    main()
