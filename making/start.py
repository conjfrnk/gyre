"""The first shape of the sheet, straight from the numbered lines: how far from the center line it
lies on every ray and in every row. Nothing is moved onto papyrus yet (pull.py does that)."""

import numpy as np
from scipy import ndimage

RAYS = 720  # in a turn
TWICE = 6  # voxels between two lines of one number on a ray that cannot be one sheet
SHORT, FEW = (4, 1.5), 0.15  # rays and rows over which a hole is filled along the sheet; the share
# known around it that this needs
SPIKES, ROUGH = (9, 3), (3, 1)  # rays and rows of the median and of the smoothing at the end
STEP = 8  # voxels between two columns


def crossings(points, rows):
    """(first turn, turns x RAYS x rows: distance from the center line where a numbered line
    crosses the ray, NaN without; the same: whether lines of one number cross it far apart)."""
    a = np.flatnonzero(points.goes_on)
    b = a + 1
    one, two = points.along[a] * RAYS, points.along[b] * RAYS
    near = np.abs(two - one) < RAYS / 2  # False where the number changes on the way, or ends
    a, b, one, two = a[near], b[near], one[near], two[near]
    first = np.ceil(np.minimum(one, two)).astype(int)
    many = np.ceil(np.maximum(one, two)).astype(int) - first  # the upper end belongs to the next
    pair = np.repeat(np.arange(len(a)), many)
    ray = first[pair] + np.arange(len(pair)) - np.repeat(np.cumsum(many) - many, many)
    part = (ray - one[pair]) / (two - one)[pair]
    radius = points.radius[a[pair]] * (1 - part) + points.radius[b[pair]] * part
    row = points.row[a[pair]]

    turn = ray.min() // RAYS
    turns = ray.max() // RAYS + 1 - turn
    cell = (ray - turn * RAYS) * rows + row
    order = np.lexsort((radius, cell))
    cell, radius = cell[order], radius[order]
    start = np.flatnonzero(np.r_[True, np.diff(cell) != 0])
    size = np.diff(np.r_[start, len(cell)])
    found = np.full(turns * RAYS * rows, np.nan)
    found[cell[start]] = (radius[start + (size - 1) // 2] + radius[start + size // 2]) / 2
    step = np.where(np.diff(cell, prepend=-1) == 0, np.diff(radius, prepend=0), 0)
    twice = np.zeros(len(found), bool)
    twice[cell[start]] = np.maximum.reduceat(step, start) >= TWICE
    shape = turns, RAYS, rows
    return turn, found.reshape(shape), twice.reshape(shape)


def spacing(turns, inner):
    """The usual distance from one turn to the next, also if some turn is known nowhere. inner: for
    every turn and ray the last one up to there that is known, -1 without."""
    later = np.isfinite(turns[1:]) & (inner[:-1] >= 0)
    if not later.any():
        return 0.0  # no ray meets two turns
    before = np.take_along_axis(turns, np.maximum(inner[:-1], 0), 0)
    number = np.arange(1, len(turns)).reshape(-1, 1, 1)
    return np.median(((turns[1:] - before) / (number - inner[:-1]))[later])


def filled(found):
    """The distances without holes: short ones along the sheet, the others from the turns further in
    and further out on the same ray, and beyond those by the usual distance of two turns."""
    flat = found.reshape(-1, found.shape[2])
    there = np.isfinite(flat)
    near = ndimage.gaussian_filter(there.astype(float), SHORT, mode="nearest")
    mean = ndimage.gaussian_filter(np.where(there, flat, 0), SHORT, mode="nearest")
    flat = np.where(~there & (near > FEW), mean / np.maximum(near, 1e-9), flat)

    turns = flat.reshape(found.shape)
    empty = ~np.isfinite(turns).any(0)
    if empty.all():
        raise SystemExit("No numbered line crosses any ray")
    if empty.any():  # a ray without any line looks like the nearest one that has some
        ray, row = ndimage.distance_transform_edt(
            empty, return_distances=False, return_indices=True
        )
        turns = turns[:, ray, row]
    known = np.isfinite(turns)
    number = np.arange(len(turns)).reshape(-1, 1, 1)
    inner = np.maximum.accumulate(np.where(known, number, -1), 0)
    outer = np.minimum.accumulate(np.where(known, number, len(turns))[::-1], 0)[::-1]
    lowest, highest = outer[:1], inner[-1:]  # the first and the last turn that is known here
    usual = spacing(turns, inner)
    inner, outer = np.maximum(inner, lowest), np.minimum(outer, highest)
    one, two = (np.take_along_axis(turns, side, 0) for side in (inner, outer))
    part = np.clip((number - inner) / np.maximum(outer - inner, 1), 0, 1)
    beyond = np.maximum(number - highest, 0) - np.maximum(lowest - number, 0)
    turns = one * (1 - part) + two * part + usual * beyond

    smooth = ndimage.median_filter(turns.reshape(flat.shape), SPIKES, mode="nearest")
    smooth = ndimage.gaussian_filter(smooth, ROUGH, mode="nearest")
    return np.maximum(smooth, 1).reshape(found.shape)


def columns(turn, turns):
    """Places along the sheet about STEP voxels apart, over the middle of all heights. Every turn
    begins with a column of its own, on the ray of angle 0, and the last one ends with one."""
    flat = turns.reshape(-1, turns.shape[2])
    around = 2 * np.pi * flat / RAYS
    step = np.median(np.hypot(around, np.gradient(flat, axis=0)), axis=1).reshape(turns.shape[:2])
    found = []
    for number, steps in enumerate(step):
        length = np.r_[0, np.cumsum(steps)]
        count = int(np.ceil(length[-1] / STEP))
        at = np.interp(np.arange(count) / count * length[-1], length, np.arange(RAYS + 1))
        found.append(turn + number + at / RAYS)
    return np.append(np.concatenate(found), turn + len(turns))


def at_columns(turn, turns, along):
    """rows x places: the distances at places along the sheet."""
    flat = turns.reshape(-1, turns.shape[2])
    at = np.clip((along - turn) * RAYS, 0, len(flat) - 1)
    low = np.minimum(at.astype(int), len(flat) - 2)
    part = (at - low)[:, None]
    return (flat[low] * (1 - part) + flat[low + 1] * part).T
