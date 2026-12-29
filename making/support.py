"""What each point of the sheet rests on: a line with its number, or predicted papyrus whose number
comes from its surroundings, or nothing. Looked up twice: for the shape that was pulled, because the
flattening trusts some places more than others, and for every point of the files at the place where
it lies in the end. Only the second one decides what is kept and what provenance.tif says."""

import numpy as np
from scipy.spatial import cKDTree

from making import pull

LINE, PAPYRUS, NOTHING = 3, 2, 0
NEAR = 4.0  # voxels between a point and what it rests on, half a sheet's thickness
SHEET = 8.0  # voxels, a sheet's thickness; a filled point lies nearer than that to papyrus
TWICE = 6.0  # voxels across the sheet between two lines of one number that cannot be one sheet
SAME_TURN = 0.5  # turns along the sheet; what lies further away belongs to another turn


def rests_on(task):
    """(rows x places: LINE, PAPYRUS or NOTHING; whether lines of one number lie TWICE apart
    there) for a block of the pulled shape."""
    block, pulls = pull.opened(task)
    rows, places = block.base.shape
    found = np.full(block.base.size, NOTHING, np.uint8)
    papyrus = pull.across(block, pull.marked_at(task), task.frame)
    found[papyrus.nodes(rows)] = PAPYRUS
    node = pulls.nodes(rows)
    found[node[np.abs(pulls.distance) <= NEAR]] = LINE
    inner, outer = np.full(block.base.size, np.inf), np.full(block.base.size, -np.inf)
    np.minimum.at(inner, node, pulls.distance)
    np.maximum.at(outer, node, pulls.distance)
    twice = outer - inner >= TWICE
    return tuple(of.reshape(places, rows).T for of in (found, twice))


def on_a_line(points, along, line, line_along):
    """Whether a line with the number of each point lies NEAR it. points, line: y and x in one
    slice; along: their places along the sheet."""
    pairs = cKDTree(points).sparse_distance_matrix(cKDTree(line), NEAR, output_type="ndarray")
    same = np.abs(along[pairs["i"]] - line_along[pairs["j"]]) < SAME_TURN
    return np.bincount(pairs["i"][same], minlength=len(points)) > 0


def at_last(task):
    """(rows x columns: LINE, PAPYRUS or NOTHING; whether anything of that lies less than a SHEET
    away) for some rows of the finished grid."""
    marked = pull.marked_at(task)
    points, along = (
        np.array(pull.held(task.folder, name)[task.first : task.last])
        for name in ("points", "counted")
    )
    known = np.asarray(pull.held(task.folder, "along"))
    begins = pull.held(task.folder, "begins")
    rests, beside = np.full(along.shape, NOTHING, np.uint8), np.zeros(along.shape, bool)
    for row, height in enumerate(task.frame.slices.astype(int)):
        some = slice(begins[task.first + row], begins[task.first + row + 1])
        place, distance = (
            np.asarray(pull.held(task.folder, name)[some]) for name in ("place", "distance")
        )
        line_along = np.interp(place, np.arange(len(known)), known)
        line = task.frame.center[row] + distance[:, None] * task.frame.directions(line_along)
        own = on_a_line(points[row], along[row], line, line_along)
        papyrus = cKDTree(np.argwhere(marked[height] > 0))
        away = papyrus.query(points[row], distance_upper_bound=SHEET)[0]  # inf without any
        rests[row] = np.where(own, LINE, np.where(away <= NEAR, PAPYRUS, NOTHING))
        beside[row] = own | (away < SHEET)
    return rests, beside
