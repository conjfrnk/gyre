"""Pulls the sheet onto the predicted papyrus, block of height by block of height.

Every point of a numbered line knows its place on the long sheet, so it pulls there and nowhere
else. The sheet gives way by a distance that is smooth along it and from slice to slice.

stiff    first the sheet bends little and looks far. So of two lines with one number it follows the
         one that fits its surroundings.
soft     then every place follows the line that is nearest to it, closely.
papyrus  where a place has no such line, any predicted papyrus pulls that lies less than half a
         sheet's thickness away. As a rule that is nearer than any other turn.

Distances are measured across the sheet: where it runs steeply to the ray, a step along the ray is
longer than one across the sheet. After every step the turns are put in order again (order.py), and
the places where that moved the sheet hold it there in the next step. A turn on which nothing pulls
takes hardly any room: it must not push away one that lies on papyrus.

The settings were chosen on numbered papyrus that was kept out of the pull."""

import pathlib
from typing import NamedTuple

import numpy as np
from scipy import linalg, ndimage, sparse

from making import lines, order

STEEPEST = (
    0.2  # cosine between the ray and the way across the sheet; what is steeper counts as this
)
STAGES = {  # weight of the bending against one place with papyrus; voxels at which a line pulls
    # with a quarter, step by step
    "stiff": (10.0, (24, 16, 12, 8, 6, 4)),
    "soft": (0.1, (24, 8, 4, 3)),
    "papyrus": (0.1, (24, 8, 4, 3)),
}
HOME = 1e-4  # weight of the first shape itself: it counts only far from any papyrus
ENOUGH = 4  # points of a line that make a place count in full
FAR = 24  # voxels between the stiff sheet and a line that the soft one still follows
SAME = 3  # voxels by which points of one line differ at a place
CLOSE = 4  # voxels in which papyrus pulls whatever its number, half a sheet's thickness
QUIET = 0.5  # weight of a place with such papyrus
FINE = 0.5  # voxels between two looks at the prediction across a sheet
WALL = 1.0  # weight that holds a place where the order has moved it
LEAST = 3.0  # voxels across the sheet between two turns
EMPTY = 0.05  # weight of a place where nothing pulls when turns are put in order, and the share of
# the least distance that it asks for
AT_ONCE, OVERLAP = 1500, 120  # places along the sheet that are solved together


class Pulls(NamedTuple):
    """What pulls at the sheet: the row, the place (between two of them, too) and how far outward,
    across the sheet, it wants to have it there."""

    row: np.ndarray
    place: np.ndarray
    distance: np.ndarray

    def only(self, wanted):
        """Some of them."""
        return Pulls(*(values[wanted] for values in self))

    def joined(self, other):
        """These and the others."""
        return Pulls(*(np.concatenate(pair) for pair in zip(self, other)))

    def nodes(self, rows):
        """The number of the nearest place and row of each, places counted first."""
        return np.round(self.place).astype(int) * rows + self.row


def at_places(values, row, place):
    """Values (rows x places) at a place between two, by a straight line."""
    low = np.clip(np.floor(place).astype(int), 0, values.shape[1] - 2)
    part = place - low
    return values[row, low] * (1 - part) + values[row, low + 1] * part


def cosine_of(radius, along):
    """rows x places: the cosine between the ray and the way across the sheet."""
    slope = np.gradient(radius, along, axis=1) / (2 * np.pi * radius)
    return np.maximum(1 / np.sqrt(1 + slope**2), STEEPEST)


# ---------------------------------------------------------------- the smooth sheet


def bending(places, rows):
    """The energy of bending of a grid as an upper banded matrix, its points numbered place by
    place."""

    def second(count):
        ones = np.ones(count - 2)
        return sparse.diags([ones, -2 * ones, ones], [0, 1, 2], shape=(count - 2, count))

    def first(count):
        ones = np.ones(count - 1)
        return sparse.diags([-ones, ones], [0, 1], shape=(count - 1, count))

    parts = [
        sparse.kron(second(places), sparse.identity(rows)),
        np.sqrt(2) * sparse.kron(first(places), first(rows)),
        sparse.kron(sparse.identity(places), second(rows)),
    ]
    energy = sum(part.T @ part for part in parts).todia()
    upper = np.zeros((2 * rows + 1, places * rows))
    for offset, line in zip(energy.offsets, energy.data):
        if offset >= 0:
            upper[2 * rows - offset] = line
    return upper


def smooth(shape, pulls, weight, stiff):
    """The distances of all places (rows x places) that come near the Pulls, by their weight, and
    bend little."""
    rows, places = shape
    low = np.clip(np.floor(pulls.place).astype(int), 0, places - 2)
    part = pulls.place - low
    node, size = low * rows + pulls.row, rows * places
    own = np.bincount(node, weight * (1 - part) ** 2, size)
    own += np.bincount(node + rows, weight * part**2, size)
    both = np.bincount(node + rows, weight * part * (1 - part), size)
    right = np.bincount(node, weight * (1 - part) * pulls.distance, size)
    right += np.bincount(node + rows, weight * part * pulls.distance, size)
    found, kept = np.empty(size), {}
    for start in range(0, places, AT_ONCE):  # what lies further away than OVERLAP is not felt
        first, last = max(start - OVERLAP, 0), min(start + AT_ONCE + OVERLAP, places)
        if last - first not in kept:
            kept[last - first] = bending(last - first, rows)
        here = slice(first * rows, last * rows)
        matrix = kept[last - first] * stiff
        matrix[-1] += own[here] + HOME
        matrix[-1 - rows] += both[here]
        solved = linalg.solveh_banded(matrix, right[here], overwrite_ab=True, check_finite=False)
        end = min(start + AT_ONCE, places)
        found[start * rows : end * rows] = solved[(start - first) * rows : (end - first) * rows]
    return found.reshape(places, rows).T


# ---------------------------------------------------------------- one block of height


class Block:
    """Some rows of the sheet while they are pulled. base: the shape from which distances count,
    cosine: what a step across the sheet is of one along the ray there."""

    def __init__(self, base, along, rays):
        self.base, self.along, self.rays = base, along, rays
        self.cosine = cosine_of(base, along)

    def pulls(self, row, place, radius):
        """The Pulls of points at these distances from the center line."""
        out = radius - at_places(self.base, row, place)
        return Pulls(row, place, out * at_places(self.cosine, row, place))

    def nearest(self, pulls):
        """The Pulls of the line that is nearest to the sheet at each place, if one is near."""
        node, away = pulls.nodes(len(self.base)), np.abs(pulls.distance)
        least = np.full(self.base.size, np.inf)
        np.minimum.at(least, node, away)
        return pulls.only((least[node] <= FAR) & (away <= least[node] + SAME))

    def in_order(self, moved, held):
        """(the distances with all turns in order, Pulls that keep what this has moved). held: where
        something pulls at the sheet."""
        weight = np.where(held, 1.0, EMPTY)
        radius = self.base + moved / self.cosine
        apart = self.rays.in_order(radius, LEAST * weight / self.cosine, weight)
        found = (apart - self.base) * self.cosine
        row, place = np.nonzero(np.abs(found - moved) > order.SLACK)
        return found, Pulls(row, place.astype(float), found[row, place])

    def robust(self, pulls, trust, stiff, widths):
        """The smooth distances that most Pulls agree on. A pull counts the less the further it is
        from the last answer, by the function of Geman and McClure with one width after the
        other."""
        shape = self.base.shape
        node = pulls.nodes(shape[0])
        many = np.bincount(node, minlength=self.base.size)
        share = trust / np.maximum(many[node], ENOUGH)  # a place counts once, not every point
        held = many.reshape(shape[::-1]).T > 0
        moved = np.zeros(shape)
        walls = Pulls(np.empty(0, int), np.empty(0), np.empty(0))
        for width in widths:
            apart = pulls.distance - at_places(moved, pulls.row, pulls.place)
            weight = np.r_[share / (1 + (apart / width) ** 2) ** 2, np.full(len(walls.row), WALL)]
            moved = smooth(shape, pulls.joined(walls), weight, stiff)
            moved, walls = self.in_order(moved, held)
        return moved


def across(block, marked, frame):
    """The Pulls of every piece of predicted papyrus that a ray meets less than CLOSE from the
    sheet, by its middle; only the nearest one at a place. marked: {slice: prediction there}."""
    reach = np.arange(-2 * CLOSE, 2 * CLOSE + FINE / 2, FINE)
    way = frame.directions(block.along)
    found = []
    for row, height in enumerate(frame.slices.astype(int)):
        steps = block.base[row][:, None] + reach / block.cosine[row][:, None]
        places = frame.center[row] + steps[..., None] * way[:, None]
        seen = ndimage.map_coordinates(
            (marked[height] > 0).astype(np.float32), places.reshape(-1, 2).T, order=1
        ).reshape(steps.shape)
        padded = np.pad(seen > 0.5, ((0, 0), (1, 1)))
        place, start = np.nonzero(padded[:, 1:] & ~padded[:, :-1])
        _, end = np.nonzero(~padded[:, 1:] & padded[:, :-1])
        away = (reach[start] + reach[end - 1]) / 2
        order_here = np.lexsort((np.abs(away), place))
        nearest = order_here[np.diff(place[order_here], prepend=-1) > 0]
        nearest = nearest[np.abs(away[nearest]) <= CLOSE]
        found.append(Pulls(np.full(len(nearest), row), place[nearest].astype(float), away[nearest]))
    return Pulls(*(np.concatenate(part) for part in zip(*found)))


class Task(NamedTuple):
    """One block of one stage: the folder with the arrays, its rows, the Frame of these rows, and
    the prediction (its path and level)."""

    stage: str
    folder: pathlib.Path
    first: int
    last: int
    frame: lines.Frame
    prediction: tuple


def held(folder, name):
    """An array that all processes read from one file."""
    return np.load(folder / f"{name}.npy", mmap_mode="r")


def opened(task):
    """(the Block of a Task, the Pulls of its numbered lines)"""
    along = np.asarray(held(task.folder, "along"))
    block = Block(np.array(held(task.folder, "radius")[task.first : task.last]), along, None)
    block.rays = order.Rays(along)
    begins = held(task.folder, "begins")
    some = slice(begins[task.first], begins[task.last])
    row = np.asarray(held(task.folder, "row")[some]) - task.first
    place = np.asarray(held(task.folder, "place")[some], float)
    radius = np.asarray(held(task.folder, "distance")[some], float)
    return block, block.pulls(row, place, radius)


def marked_at(task):
    """{slice: the prediction there} for the rows of a Task."""
    heights = task.frame.slices.astype(int).tolist()
    return lines.volumes.Volume(*task.prediction).slices(heights)


def pulled(task):
    """The distances from the center line of a block after one stage."""
    block, pulls = opened(task)
    trust = 1.0
    if task.stage != "stiff":
        pulls = block.nearest(pulls)
    if task.stage == "papyrus":
        empty = np.ones(block.base.size, bool)
        empty[pulls.nodes(len(block.base))] = False
        more = across(block, marked_at(task), task.frame)
        more = more.only(empty[more.nodes(len(block.base))])
        trust = np.r_[np.ones(len(pulls.row)), np.full(len(more.row), QUIET * ENOUGH)]
        pulls = pulls.joined(more)
    moved = block.robust(pulls, trust, *STAGES[task.stage])
    return block.base + moved / block.cosine
