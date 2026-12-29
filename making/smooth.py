"""A last light smoothing. Every slice was followed for itself, on whole voxels, so the sheet is
rough from row to row by a fraction of a voxel. Whoever cuts layers along it would see that.

In every round each point goes a quarter of the way to the points beside it, first down the sheet
and then along it. Two rounds are a Gaussian of one place. Only what leads across the sheet counts,
so rims stay where they are, and a point never leaves its slice, for touching.py relies on that.
Points that are cut away do not count, so nothing reaches over a hole or a tear."""

import numpy as np

ROUNDS = 2
LEVEL = 0.5  # where less of a normal lies in the slice, a point does not go all the way


def ways(points, kept, axis):
    """From every kept point the ways to the one before it and to the one after it, 0 to a point
    that is not kept."""
    here = (slice(1, None), slice(None))[:: 1 - 2 * axis]
    before = (slice(None, -1), slice(None))[:: 1 - 2 * axis]
    way = np.where((kept[here] & kept[before])[..., None], points[here] - points[before], 0)
    back, on = np.zeros_like(points), np.zeros_like(points)
    back[here], on[before] = -way, way
    return back, on


def normals(points, kept):
    """Unit normals of the sheet at all kept points, 0 where one stands alone."""
    down, along = (on - back for back, on in (ways(points, kept, axis) for axis in (0, 1)))
    found = np.cross(down, along)
    return found / np.maximum(np.linalg.norm(found, axis=-1, keepdims=True), 1e-9)


def smoothed(points, kept):
    """The points (rows x columns x 3, as x, y, z), smoothed where they are kept."""
    points = points.copy()
    normal = normals(points, kept)
    flat = normal[..., :2]
    level = flat / np.maximum((flat**2).sum(-1, keepdims=True), LEVEL)
    for _ in range(ROUNDS):
        for axis in (0, 1):
            across = (sum(ways(points, kept, axis)) / 4 * normal).sum(-1, keepdims=True)
            points[..., :2] += across * level
    return points
