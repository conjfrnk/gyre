"""The numbered lines of turn_numbers.py as points of one long sheet.

A scroll is one sheet, wound around the center line. How far along it a point lies is counted in
turns: "along" is the number of the turn minus the angle around the center line. It grows outward,
by one with every turn, and does not jump where the angle starts again. With its distance from the
center line that is all a point needs here.

The program follows every predicted sheet through each eighth slice, so rows are those slices."""

import pathlib
from typing import NamedTuple

import numpy as np

import cubes
import curves
import network
import sheets
import volumes

BROKEN = 0.34  # nodes with more than this share of their links broken are not used, as in the
# strings that turn_numbers.py writes for the spiral fit
JUMP = 2 * curves.KEPT  # voxels from a point of a line to the next one; usual is half of it


class Frame(NamedTuple):
    """Where rows and angles lie in the scan: the slice of every row, the center line there (y, x),
    and 1 if the sheet winds counterclockwise outward as the program counts it (ACW), else -1."""

    slices: np.ndarray
    center: np.ndarray
    way: int

    def directions(self, along):
        """Unit vectors y, x from the center line out to places along the sheet."""
        around = 2 * np.pi * np.asarray(along)
        return np.stack([-self.way * np.sin(around), np.cos(around)], -1)

    def points(self, radius, along):
        """rows x places x 3: the points z, y, x at these distances from the center line."""
        flat = self.center[:, None] + radius[..., None] * self.directions(along)
        height = np.broadcast_to(self.slices[:, None, None], flat.shape[:2] + (1,))
        return np.concatenate([height, flat], -1)

    def along(self, points, near):
        """Places along the sheet of points as from points(), less than half a turn from near."""
        y, x = np.moveaxis(points[..., 1:] - self.center[:, None], -1, 0)
        angle = np.arctan2(-self.way * y, x) / (2 * np.pi)
        return near + (angle - near + 0.5) % 1 - 0.5


class Points(NamedTuple):
    """Points of the lines, slice by slice: row, along (NaN without a good number), distance from
    the center line, and whether the next one goes on along the same line."""

    row: np.ndarray
    along: np.ndarray
    radius: np.ndarray
    goes_on: np.ndarray


def spiral_of(center, sense, level):
    """The center line in voxels of the level (its file is in voxels of level 0) and the sense."""
    return network.Spiral(volumes.center_line(center) / 2.0**level, sense)


def frame_of(spiral, low, high):
    """The Frame of the slices that the program follows between two heights."""
    slices = np.arange(low + curves.EVERY // 2, high, curves.EVERY, dtype=float)
    way = {"ACW": 1, "CW": -1}[spiral.sense]
    return Frame(slices, cubes.center_at(spiral.line, slices), way)


def followed(found, ends, number, angle, *, require_sense=False):
    """(where along the sheet every point of the lines lies, in turns, NaN where nothing says it;
    whether the next point goes on along the same line). found, ends: the nodes of the lines and
    where each line ends; number: of the turn of every node, NaN if it is not good; angle: of every
    point around the center line, 0 to 1.

    A point has the number of its node, and one more or less for every time that the way between
    them passes the ray of angle 0. A few lines jump from one sheet to another. Nothing is carried
    across a jump."""
    trace, node = found.trace, found.node
    chain = np.repeat(np.arange(len(ends) - 1), np.diff(ends))
    step = np.abs(np.diff(trace[:, 1:], axis=0)).max(1)
    goes_on = (np.diff(chain) == 0) & (step <= JUMP)
    stretch = np.r_[0, np.cumsum(~goes_on)]
    passed = np.r_[0, np.cumsum(np.round(np.diff(angle)).astype(int))]

    own = np.flatnonzero((node >= 0) & (trace == found.points[node]).all(1))
    _, first = np.unique(node[own], return_index=True)
    home = own[first]  # the place of every node in its line
    good = (node >= 0) & (stretch == stretch[home[node]])
    along = np.where(good, number[node] + passed - passed[home[node]] - angle, np.nan)
    fits(stretch[home], number, passed[home], require_sense)
    return along, np.append(goes_on, False)


def fits(stretch, number, passed, require_sense=False):
    """Stops where the numbers belong to the other sense. Between two nodes of a line that has
    passed the ray of angle 0 on the way, the number has to change as often."""
    ray = np.diff(passed)
    here = (np.diff(stretch) == 0) & (ray != 0) & np.isfinite(np.diff(number))
    if require_sense and not here.any():
        raise SystemExit("No numbered pair crosses the zero ray to verify --sense")
    if here.any() and np.mean(np.diff(number)[here] == ray[here]) <= 0.5:
        raise SystemExit("The numbers do not wind this way around the center line: check --sense")


def read(folder, spiral, low, high):
    """The Points of all lines in a folder that turn_numbers.py has written for these slices."""
    folder = pathlib.Path(folder)
    with np.load(folder / f"cubes/lines_{low}_{high}.npz") as stored:
        ends, trace, walked = (stored[name] for name in ("ends", "points", "walked"))
    with np.load(folder / "numbers.npz") as stored:
        points, number, piece, doubt = (
            stored[name] for name in ("points", "number", "piece", "disagreeing")
        )
    found = sheets.nodes(ends, trace, walked)
    behind = len(points) - len(found.points)  # the nodes of the cubes come first
    if not np.array_equal(points[behind:], found.points):
        raise SystemExit(f"The lines and the numbers in {folder} do not belong together")
    good = (piece == np.bincount(piece).argmax()) & (doubt <= BROKEN)

    trace = trace.astype(float)
    known = np.where(good, number, np.nan)[behind:]
    along, goes_on = followed(found, ends, known, spiral.angle(trace), require_sense=True)
    middle = cubes.center_at(spiral.line, trace[:, 0])
    radius = np.linalg.norm(trace[:, 1:] - middle, axis=1)
    row = (trace[:, 0].astype(int) - low - curves.EVERY // 2) // curves.EVERY
    return Points(row, along, radius, goes_on)
