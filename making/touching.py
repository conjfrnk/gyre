"""Do two pieces of the surfaces cross? This test knows nothing of how the surfaces were made, so it
also finds what order.py lets through.

All points of a row lie in one slice. So a cell can only meet another one between the same two rows,
and a slice in between cuts each of its triangles in a straight piece. The pieces of two triangles
move evenly from row to row, so the slices in which they meet can be computed. A viewer may split a
cell along either diagonal, so all four triangles of a cell are tested against those of the other.

Cells side by side share points and always meet there. They cannot cross as long as there is a
direction in which all their edges along the two rows lead on. Where there is none, the sheet folds
back over itself, and that counts as a crossing."""

import numpy as np

SQUARE = 48.0  # voxels of level 0, about the size of a cell
AT_ONCE = 50_000  # pairs of cells
ENDS = [  # of the triangles of a cell, in the first and in the second row: from column to column
    [[0, 1], [0, 0]],
    [[1, 1], [0, 1]],
    [[0, 1], [1, 1]],
    [[0, 0], [0, 1]],
]


def in_one_square(cells):
    """Pairs of cells (n x 2 rows x 2 columns x 2) whose boxes overlap."""
    corners = cells.reshape(-1, 4, 2)
    least, most = corners.min(1), corners.max(1)
    low = np.floor(least / SQUARE).astype(int)
    size = np.floor(most / SQUARE).astype(int) - low + 1
    many = size.prod(1)
    which = np.repeat(np.arange(len(cells)), many)
    place = np.arange(len(which)) - np.repeat(np.cumsum(many) - many, many)
    x = low[which, 0] + place // size[which, 1]
    y = low[which, 1] + place % size[which, 1]
    order = np.lexsort((which, y, x))
    which, x, y = which[order], x[order], y[order]
    found = [np.empty((0, 2), int)]
    for step in range(1, len(which)):  # the next one in the same square, the one after it, ...
        same = np.flatnonzero((x[step:] == x[:-step]) & (y[step:] == y[:-step]))
        if not len(same):
            break
        one, two = which[same], which[same + step]
        boxes = (least[one] <= most[two]) & (least[two] <= most[one])
        found.append(np.column_stack([one, two])[boxes.all(1)])
    return np.unique(np.concatenate(found), axis=0)


def across(ways):
    """Vectors x, y turned by a right angle."""
    return np.stack([-ways[..., 1], ways[..., 0]], -1)


def not_apart(first, second):
    """Whether two cells reach over the same places across the first one."""
    way = across((first[:, :, 1] - first[:, :, 0]).sum(1))
    a, b = (np.einsum("nrck,nk->nrc", cells, way).reshape(-1, 4) for cells in (first, second))
    return (a.max(1) >= b.min(1)) & (b.max(1) >= a.min(1))


def meet(first, second):
    """Whether two pieces of straight lines meet in a slice from the first row to the second one.
    n x 2 rows x 2 ends x 2: where they lie in both rows; in between they move evenly and keep
    their direction, as the pieces of a triangle do.

    Two pieces meet if they reach over the same places seen across the one and across the other,
    and, if they are parallel, along them."""
    start = first[:, :1, :1]
    first, second = first - start, second - start
    along = [(ends[:, :, 1] - ends[:, :, 0]).sum(1) for ends in (first, second)]
    low, high = np.zeros(len(first)), np.ones(len(first))  # the part of the way where they do
    for way in (across(along[0]), across(along[1]), along[0]):
        a, b = (np.einsum("nrek,nk->nre", ends, way) for ends in (first, second))
        for over in (a.max(2) - b.min(2), b.max(2) - a.min(2)):  # below 0 they are apart
            slope = over[:, 1] - over[:, 0]
            zero = -over[:, 0] / np.where(slope == 0, 1, slope)
            low = np.where(slope > 0, np.maximum(low, zero), low)
            high = np.where(slope < 0, np.minimum(high, zero), high)
            high = np.where((slope == 0) & (over[:, 0] < 0), -1, high)
    return low <= high


def cross(first, second):
    """Whether two cells (n x 2 rows x 2 columns x 2) that share no point meet, whichever way each of
    them is split."""
    rows = np.arange(2)[:, None]
    ours, theirs = (cells[:, rows, np.array(ENDS)] for cells in (first, second))
    found = np.zeros(len(first), bool)
    for one, two in np.ndindex(4, 4):
        found |= meet(ours[:, one], theirs[:, two])
    return found


def folds(edges):
    """Columns of cells that may cross the next one: in no direction do the edges of both lead on.
    edges: 2 rows x columns - 1 x 2, along the rows, NaN beside a hole."""
    with np.errstate(invalid="ignore", divide="ignore"):
        edges = edges / np.linalg.norm(edges, axis=-1, keepdims=True)
        four = np.concatenate([edges[:, :-1], edges[:, 1:]])
        return np.flatnonzero((four * four.sum(0)).sum(-1).min(0) <= 0)


def crossing_pairs(cells, column):
    """Pairs of columns of the cells that cross and share no point."""
    pairs = in_one_square(cells)
    pairs = pairs[np.abs(np.diff(column[pairs], axis=1)[:, 0]) > 1]
    found = [np.empty((0, 2), int)]
    for start in range(0, len(pairs), AT_ONCE):
        some = pairs[start : start + AT_ONCE]
        some = some[not_apart(*(cells[side] for side in some.T))]
        found.append(some[cross(*(cells[side] for side in some.T))])
    return column[np.concatenate(found)]


def crossings(points):
    """Rows and columns of all cells of the long sheet (rows x places x 3, NaN in a hole) that
    cross another one: n x 3, the row and the two columns."""
    flat = points[..., :2].astype(np.float64, copy=False)
    corners = np.stack([flat[:, :-1], flat[:, 1:]], 2)  # rows x columns - 1 x 2 x 2
    edge = np.isfinite(corners).all((2, 3))
    cell = edge[:-1] & edge[1:]
    found = [np.empty((0, 3), int)]

    def told(row, pairs):
        found.append(np.column_stack([np.full(len(pairs), row), pairs]))

    for row, column in enumerate(map(np.flatnonzero, cell)):
        between = np.moveaxis(corners[row : row + 2, column], 0, 1)
        told(row, crossing_pairs(between, column))
        both = np.where(
            cell[row][:, None], corners[row : row + 2, :, 1] - corners[row : row + 2, :, 0], np.nan
        )
        fold = folds(both)
        told(row, np.column_stack([fold, fold + 1]))
    for row in range(1, len(points) - 1):  # a sheet that ends in this slice and one that begins
        column = np.flatnonzero(cell[row - 1] != cell[row])
        ends = cell[row - 1]
        pairs = crossing_pairs(np.stack([corners[row, column]] * 2, 1), column)
        told(row - 1, pairs[ends[pairs[:, 0]] != ends[pairs[:, 1]]])
    return np.concatenate(found)
