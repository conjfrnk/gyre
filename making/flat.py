"""The same sheet with columns that follow it, so that a letter keeps its shape.

While the sheet is pulled, every column keeps its angle around the center line. Where the sheet runs
steeply to the ray, such a column slides along the sheet from slice to slice, and letters would lean.
Here every point gets a coordinate that says how far along the unrolled sheet it lies. It has to
grow along a row as the way on the sheet does, and to stay the same on the way straight down. Both
at once are possible only where the sheet is not bent in two directions, so it is the coordinate
that misses them least. The new columns lie at equal steps of it. Rows stay in their slices."""

import numpy as np
from scipy import fft

DOUBTFUL = 0.01  # weight of a way to or from a place that will be cut away
LONGEST = 3.0  # steps of a column. No way along a row counts as longer, for that is a tear; neither
# does a doubtful one down. Others may be: a center line can step sideways from slice to slice
EXACT = 1e-6  # of the first error is left at the end
ROUNDS = 300


def ways(points):
    """(rows x places - 1: the length from place to place, rows - 1 x places: how far along the
    sheet a column slides on the way to the next row)"""
    along = np.diff(points, axis=1)
    length = np.linalg.norm(along, axis=-1)
    tangent = np.gradient(points, axis=1)
    tangent /= np.maximum(np.linalg.norm(tangent, axis=-1, keepdims=True), 1e-9)
    down = np.diff(points, axis=0)
    return length, ((tangent[1:] + tangent[:-1]) / 2 * down).sum(-1)


def spread(along, down):
    """What the differences between neighbors (rows x places - 1, rows - 1 x places) add up to at
    every place: the transpose of taking differences."""
    total = np.zeros((len(along), down.shape[1]))
    total[:, 1:] += along
    total[:, :-1] -= along
    total[1:] += down
    total[:-1] -= down
    return total


def coordinate(points, kind, step):
    """rows x places: how far along the unrolled sheet every point lies. Least squares, solved by
    conjugate gradients; the same without weights, which a cosine transform solves at once, shows
    them the way."""
    there = kind > 0
    both = there[:, 1:] & there[:, :-1], there[1:] & there[:-1]
    weights = [np.where(kept, 1.0, DOUBTFUL) for kept in both]
    along, down = ways(points)
    short = np.clip(down, -LONGEST * step, LONGEST * step)
    wanted = np.minimum(along, LONGEST * step), np.where(both[1], down, short)
    waves = [2 - 2 * np.cos(np.pi * np.arange(size) / size) for size in there.shape]
    stiffness = np.add.outer(*waves)
    stiffness[0, 0] = np.inf  # the same amount everywhere changes nothing

    def eased(error):
        return fft.idctn(fft.dctn(error, workers=-1) / stiffness, workers=-1)

    left = spread(*(weight * way for weight, way in zip(weights, wanted)))
    found = np.zeros(there.shape)
    way = eased(left)
    size = first = (left * way).sum()
    for _ in range(ROUNDS):
        steps = np.diff(way, axis=1) * weights[0], np.diff(way, axis=0) * weights[1]
        pushed = spread(*steps)
        share = size / (way * pushed).sum()
        found += share * way
        left -= share * pushed
        better = eased(left)
        size, before = (left * better).sum(), size
        if size <= EXACT**2 * first:
            break
        way = better + size / before * way
    return found


def regridded(place, along, radius, step, flags):
    """(place of the first column, rows x columns: along, radius and the flags) for columns at whole
    steps of the coordinate. flags: things that are true of some old places. They are true of a new
    point if they are of an old one beside it, or of one between it and the new point before.
    Where the sheet folds back, the first flag is set."""
    grown = np.maximum.accumulate(place, axis=1)
    folded = np.zeros(place.shape, bool)
    folded[:, 1:] = grown[:, :-1] >= place[:, 1:]
    flags = [flags[0] | folded, *flags[1:]]
    grown = grown + np.arange(place.shape[1]) * 1e-6  # so that no two are the same
    first, last = int(np.ceil(grown.min() / step)), int(np.floor(grown.max() / step))
    wanted = np.arange(first, last + 1) * step
    count = np.arange(place.shape[1])
    shape = len(place), len(wanted)
    new_along, new_radius = np.empty(shape), np.empty(shape)
    new_flags = [np.empty(shape, bool) for _ in flags]
    for row, known in enumerate(grown):
        at = np.interp(wanted, known, count)
        new_along[row] = np.interp(at, count, along)
        new_radius[row] = np.interp(at, count, radius[row])
        before, behind = np.floor(at).astype(int), np.ceil(at).astype(int)
        first_old = np.minimum(before, np.r_[before[0], behind[:-1]])
        for old, new in zip(flags, new_flags):
            total = np.r_[0, np.cumsum(old[row])]
            new[row] = total[behind + 1] > total[first_old]
        new_flags[0][row] |= (wanted < known[0]) | (wanted > known[-1])
    return wanted[0], new_along, new_radius, new_flags
