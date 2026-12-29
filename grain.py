"""Joins the lines of curves.py where the prediction breaks off, by the grain of the papyrus.

At a sharp fold the prediction has holes, but in the scan the layers can be seen to go around. From
every end of a line a point walks on along the layers, in the direction in which the gray values
change least. Where it meets the end of another line, and the walk from there comes back to the
first one, the two are one sheet. A wrong bridge mixes up two sheets at one place only."""

import numpy as np
from scipy.ndimage import gaussian_filter, map_coordinates

AROUND = 2  # slices above and below that are averaged
FINE, WIDE = 1.0, 3.0  # voxels: smoothing of the gray values before the gradient, and after it
FAR = 200  # voxels that a walk may last
BACK = 6  # points of a line that give the direction of its end
NEAR = 2  # voxels between a walk and a line that it meets
END = 12  # points of a line that count as its end
ALIKE = 0.8  # cosine between a walk and the line that it meets
HAIRPIN = -0.85  # cosine between the ends of a bridge: no sheet turns back on itself around a crumb
PLAIN, PATIENCE = 0.2, 12  # directions that agree less than this for so many steps are no grain


def grain(plane):
    """(two parts of twice the angle of the gradient, weighted by its strength; the strength)"""
    down = gaussian_filter(plane, FINE, order=(1, 0))
    right = gaussian_filter(plane, FINE, order=(0, 1))
    parts = down * down - right * right, 2 * down * right, down * down + right * right
    return [gaussian_filter(part, WIDE) for part in parts]


def onward(field, place, before):
    """(direction of the layers at some places, on in the sense of the direction before; how much
    the gradients around agree)"""
    even, odd, strength = (map_coordinates(part, place.T, order=1) for part in field)
    angle = np.arctan2(odd, even) / 2  # of the gradient; the layers run across it
    way = np.column_stack([-np.sin(angle), np.cos(angle)])
    way *= np.where((way * before).sum(1) < 0, -1, 1)[:, None]
    return way, np.hypot(even, odd) / np.maximum(strength, 1e-6)


def painted(lines, shape):
    """(which line lies at every pixel, counted from 1; which of its points)"""
    owner, spot = np.zeros(shape, np.int32), np.zeros(shape, np.int32)
    steps = np.mgrid[-NEAR : NEAR + 1, -NEAR : NEAR + 1].reshape(2, -1).T
    for number, line in enumerate(lines, 1):
        for down, right in steps[np.hypot(*steps.T) <= NEAR]:
            row, column = line[:, 0] + down, line[:, 1] + right
            inside = (row >= 0) & (row < shape[0]) & (column >= 0) & (column < shape[1])
            here = row[inside], column[inside]
            owner[here] = number
            spot[here] = np.flatnonzero(inside)
    return owner, spot


def met(line, at, way, first):
    """Which end of a line (0 or 1) a walk goes on with that meets it at one of its points; None if
    it does not. way, first: directions of the walk now and at its start."""
    rest = len(line) - 1 - at
    if min(at, rest) > END:
        return None
    end = int(at > rest)
    goes = line[max(at - BACK, 0) if end else min(at + BACK, len(line) - 1)] - line[at]
    goes = goes / np.linalg.norm(goes)
    return end if goes @ way > ALIKE and goes @ first > HAIRPIN else None


def walks(field, lines, shape):
    """{(line, its end 0 or 1): (line that the walk from there meets, its end, places between)}"""
    owner, spot = painted(lines, shape)
    starts = [(number, end) for number in range(len(lines)) for end in (0, 1)]
    own = np.array([number for number, _ in starts])
    place = np.array([lines[n][-end] for n, end in starts], float)
    inner = [lines[n][-1 - BACK if end else BACK] for n, end in starts]
    way = place - inner
    way /= np.linalg.norm(way, axis=1, keepdims=True)
    first, path, found = way.copy(), [], {}
    alive, plain = np.arange(len(own)), np.zeros(len(own), int)
    for _ in range(FAR):
        half, _ = onward(field, place[alive] + way[alive] / 2, way[alive])
        way[alive], agree = onward(field, place[alive] + half / 2, way[alive])
        place[alive] += way[alive]
        plain[alive] = np.where(agree < PLAIN, plain[alive] + 1, 0)
        pixel = np.round(place[alive]).astype(int)
        inside = ((pixel > NEAR) & (pixel < np.array(shape) - NEAR - 1)).all(1)
        row, column = np.where(inside[:, None], pixel, 0).T
        hit = np.where(inside, owner[row, column] - 1, -1)
        hits = (hit >= 0) & (hit != own[alive])
        for k in np.flatnonzero(hits):
            walk = alive[k]
            end = met(lines[hit[k]], spot[row[k], column[k]], way[walk], first[walk])
            if end is not None:
                between = np.array([places[walk] for places in path]).reshape(-1, 2)
                found[starts[walk]] = int(hit[k]), end, between
        path.append(place.copy())
        alive = alive[inside & ~hits & (plain[alive] < PATIENCE)]
        if not len(alive):
            break
    return found


def bridges(plane, lines):
    """{(line, end): (other line, its end, places between)}, both ways, where the walks from both
    ends find each other. plane: gray values of a slice."""
    found = walks(grain(plane), lines, plane.shape)
    both = {}
    for one, (*other, path) in found.items():
        other = tuple(other)
        if one < other and found.get(other, (None, None))[:2] == one:
            both[one], both[other] = (*other, path), (*one, path[::-1])
    return both


def chains(lines, joined, every):
    """[(places along a chain of lines, which of them are on a bridge)]. joined: from bridges();
    every: voxels between the points of a line. A ring is opened at one bridge."""
    used, found = set(), []
    loose = {n: [end for end in (0, 1) if (n, end) not in joined] for n in range(len(lines))}
    for here in sorted(loose, key=lambda n: not loose[n]):  # rings last
        if here in used:
            continue
        enter = loose[here][0] if loose[here] else 0
        places, walked = [], []
        while True:
            used.add(here)
            places.append(lines[here][:: -1 if enter else 1])
            walked.append(np.zeros(len(places[-1]), bool))
            here, enter, path = joined.get((here, 1 - enter), (None, None, None))
            if here is None or here in used:
                break
            places.append(np.round(path[::every]).astype(int))
            walked.append(np.ones(len(places[-1]), bool))
        found.append((np.concatenate(places), np.concatenate(walked)))
    return found
