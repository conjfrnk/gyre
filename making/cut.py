"""What of the sheet is kept. Everything else becomes a hole that everyone can see.

One principle for all kinds of places: a kind stays only if at least three of five places of it lay
right on both sections of PHerc1667 where we checked (SURFACES.md). What stays rests on one line with
its number, on predicted papyrus right beside such a line, or closes a hole that is hardly wider than
the points of the sheet lie apart; no cell of it is three times as long or as short as it should be;
and it hangs together with half a square centimeter of such sheet."""

import numpy as np
from scipy import ndimage

from making import support

GAP = 1  # what fills a short hole; the other kinds are those of support.py
BESIDE = 1.5  # places between papyrus without a number and the nearest place with a line
HOLE = 1.5  # places from the edge of a hole to its middle that are filled
SMALLEST_MM2 = 50.0  # a piece of sheet that hangs together and is smaller is dropped
MOST = 3.0  # times as long as a cell should be, or as short; what is longer is a tear
CORNERS = [[0, 1, 0], [1, 1, 1], [0, 1, 0]]  # cells that share an edge hang together


def closed(there, hole=HOLE):
    """The same with its short holes filled. Nothing grows beyond the outline."""
    rim = int(np.ceil(hole)) + 1
    padded = np.pad(there, rim)
    wide = ndimage.distance_transform_edt(~padded) <= hole
    back = ndimage.distance_transform_edt(np.pad(wide, 1))[1:-1, 1:-1] > hole
    return back[rim:-rim, rim:-rim] | there


def kinds(rests, twice, barred=False):
    """rows x places: the kind of every place that is kept, 0 for the others. A place with two lines
    of its number is a hole. A short hole is filled whatever made it, unless the sheet lies on
    neither of two lines there or the place is barred: torn, or too far from any papyrus."""
    barred = np.broadcast_to(barred, rests.shape)
    line = (rests == support.LINE) & ~twice & ~barred
    near = ndimage.distance_transform_edt(np.pad(~line, 1, constant_values=True))[1:-1, 1:-1]
    papyrus = (rests == support.PAPYRUS) & line.any() & (near <= BESIDE) & ~twice & ~barred
    found = np.where(line, support.LINE, np.where(papyrus, support.PAPYRUS, support.NOTHING))
    never = barred | (twice & (rests != support.LINE))
    holes = closed(found != support.NOTHING) & (found == support.NOTHING) & ~never
    return np.where(holes, GAP, found).astype(np.uint8)


def cells(there):
    """rows - 1 x places - 1: whether a cell has all of its four corners."""
    return there[:-1, :-1] & there[1:, :-1] & there[:-1, 1:] & there[1:, 1:]


def areas(points, voxel_um):
    """mm2 of every cell of a mesh (rows x places x 3), as the sum of its two triangles."""
    corner, right, down = points[:-1, :-1], points[:-1, 1:], points[1:, :-1]
    last = points[1:, 1:]
    twice = np.linalg.norm(np.cross(right - corner, down - corner), axis=-1)
    twice += np.linalg.norm(np.cross(down - last, right - last), axis=-1)
    return twice / 2 * (voxel_um / 1000) ** 2


def pieces(there, area):
    """(rows - 1 x places - 1: the number of the piece that a cell hangs together with, 0 without a
    cell; mm2 of every piece, from number 1 on)"""
    names, count = ndimage.label(cells(there), CORNERS)
    return names, ndimage.sum_labels(area, names, np.arange(1, count + 1))


def torn(points, step):
    """rows x places: whether the way to a place beside it in the row is a tear."""
    long = np.linalg.norm(np.diff(points, axis=1), axis=-1) > MOST * step
    return np.pad(long, ((0, 0), (1, 0))) | np.pad(long, ((0, 0), (0, 1)))


def distorted(points, step):
    """rows - 1 x places - 1: whether a cell is drawn out or squeezed too much in any direction,
    whichever way it is split into triangles."""
    down, right = points[1:] - points[:-1], points[:, 1:] - points[:, :-1]
    found = np.zeros((len(points) - 1, points.shape[1] - 1), bool)
    for one in (down[:, :-1], down[:, 1:]):
        for two in (right[:-1], right[1:]):
            both = (one**2).sum(-1), (two**2).sum(-1)
            middle = (both[0] + both[1]) / 2
            apart = np.hypot((both[0] - both[1]) / 2, (one * two).sum(-1))
            found |= (middle + apart > (MOST * step) ** 2) | (middle - apart < (step / MOST) ** 2)
    return found


def without_distorted(kind, points, step):
    """The kinds without the cells that are distorted. Each of them loses the corner that most of
    them share. step: between two points."""
    bad = distorted(points, step) & cells(kind > 0)
    around = np.pad(bad, 1).astype(int)
    around = around[:-1, :-1] + around[1:, :-1] + around[:-1, 1:] + around[1:, 1:]
    row, column = np.nonzero(bad)
    corners = np.array([[0, 0], [0, 1], [1, 0], [1, 1]])
    most = around[row[:, None] + corners[:, 0], column[:, None] + corners[:, 1]].argmax(1)
    kind = kind.copy()
    kind[row + corners[most, 0], column + corners[most, 1]] = 0
    return kind


def without_specks(kind, area):
    """The kinds without the pieces that are smaller than SMALLEST_MM2, and without points that
    belong to no cell."""
    names, size = pieces(kind > 0, area)
    large = np.r_[False, size >= SMALLEST_MM2][names]
    held = np.zeros(kind.shape, bool)
    for rows in (slice(None, -1), slice(1, None)):
        for columns in (slice(None, -1), slice(1, None)):
            held[rows, columns] |= large
    return np.where(held, kind, 0).astype(np.uint8)
