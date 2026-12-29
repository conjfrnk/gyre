"""Turns the counts of all cubes into one network, and finds the numbers that fit it best.

A node is a sheet on one ray of a cube, or a place on a line of curves.py (sheets.py). A link says
how many turns lie between two nodes:
  STEP      one, between neighbors on a ray
  LAYER     none, between two rays of a cube on the same layer
  CROSSING  none, between two cubes that see the same sheet at the same place
  TRACK     none, between nodes of cubes that follow each other on a track of the spiral fit
  LINE      none, between places that follow each other on a line
  BRIDGE    none, between two lines that grain.py has joined
  SLICE     none, between lines at the same place in two slices
  ON_LINE   none, between a node of a cube and the line that it lies on
Single links are wrong. start() gives whole numbers close to the best ones by least squares.
improved() moves groups of nodes that hang together, first many turns at once with leaps(), and
exact() goes the rest of the way with minimum cuts and proves that nothing better is left.

A sheet gains a turn when it is followed once around. So nodes are compared with the angle taken
out: number - angle is the same all along one sheet, and the number jumps by one at angle 0."""

import os
import pathlib
from typing import NamedTuple

import cubes
import numpy as np
from scipy.sparse import coo_matrix, csr_matrix, diags
from scipy.sparse.csgraph import breadth_first_order, connected_components, maximum_flow
from scipy.sparse.linalg import cg
from scipy.spatial import cKDTree

STEP, LAYER, CROSSING, TRACK, LINE, BRIDGE, SLICE, ON_LINE = range(8)
SEEN = 0.5  # share of the cells between two rays in which a layer must be seen to link them
SAME = 3  # voxels between a node and the layer of another cube that it is taken to lie on
ON_TRACK = 2.5  # voxels between a node and a track that passes through it
TRACKS_NEAR = 16  # points of tracks that are looked at around a node
TRACK_BLOCK = 4_000_000  # points of tracks in memory at a time
WEIGHT = {STEP: 1.0, CROSSING: 0.7, TRACK: 1.01}  # for start(); a LAYER link weighs the share seen
ROUNDS = 25  # of reweighting in start()
SHARP = 0.1  # turns; smaller misfits weigh no more than this one
LEAPS = 64, 32, 16, 8, 4, 2  # turns that leaps() moves regions by
WORTH = 0.01  # share of the price; leaps() leaves smaller gains to exact()
ROUNDS_OF_GROUPS = 3  # times that improved() puts groups together
MOST = 2**30  # what may flow at one node, so that SciPy's 32-bit cuts cannot overflow
FRACTION = 1000  # exact() works with whole numbers of this fraction of a price


class Spiral(NamedTuple):
    """The center line (rows z, y, x) and the way the scroll winds, as spiral_outward_sense of the
    spiral fit has it: "ACW" or "CW"."""

    line: np.ndarray
    sense: str

    def angle(self, points):
        """Angle around the center in turns, 0 to 1. A sheet lies further out as it grows less."""
        down, right = (points[:, 1:] - cubes.center_at(self.line, points[:, 0])).T
        way = {"ACW": 1, "CW": -1}[self.sense]
        return way * np.arctan2(down, right) / (2 * np.pi) % 1

    def in_cube(self, finer):
        """The center line in the voxels of a cube."""
        return to_cube(self.line, finer)


class Cube(NamedTuple):
    """A solved cube, and how many of its voxels lie along one voxel of the numbers' grid."""

    file: pathlib.Path
    finer: int

    def load(self):
        """Its Stack."""
        with np.load(self.file, allow_pickle=False) as stored:
            return cubes.Stack(**stored)


class Network(NamedTuple):
    """Nodes: points (z, y, x), cube, finer, layer, evidence. Links: ends (from, to), turns between
    them, kind, and seen: the share of the way between the ends on which a LAYER link is seen."""

    points: np.ndarray
    cube: np.ndarray
    finer: np.ndarray
    layer: np.ndarray
    evidence: np.ndarray
    ends: np.ndarray
    turns: np.ndarray
    kind: np.ndarray
    seen: np.ndarray

    def of_cubes(self):
        """The part without the nodes on lines, which come last."""
        count, links = (self.cube >= 0).sum(), self.kind < LINE
        nodes = [part[:count] for part in self[:5]]
        return Network(*nodes, *(part[links] for part in self[5:]))


def to_grid(points, finer):
    """Points of a cube in voxels of the numbers' grid. Voxel i covers 2i and 2i + 1 of a level
    that is twice as fine."""
    return points if finer == 1 else (points - (finer - 1) / 2) / finer


def to_cube(points, finer):
    """The way back."""
    return points if finer == 1 else points * finer + (finer - 1) / 2


# ---------------------------------------------------------------- the links


def facing(known, stack, ray, layer, narrow):
    """The node of a layer, or of its other face, on another ray of the cube; None without one."""
    if (ray, layer) in known:
        return known[ray, layer]
    height = stack.height[:, ray[0], ray[1]]
    for other in (layer - 1, layer + 1):
        if 0 <= other < len(height) and (ray, other) in known:
            if abs(height[other] - height[layer]) < narrow:
                return known[ray, other]
    return None


def within(known, stack, narrow):
    """LAYER links of one cube: nodes of the same layer on neighboring rays, with the share seen."""
    rays = sorted({ray for ray, _ in known})
    apart = [abs(a[0] - b[0]) + abs(a[1] - b[1]) for a in rays for b in rays if a != b]
    near = min(apart, default=0) + 1
    found = []
    for (ray, layer), node in known.items():
        for other in rays:
            if other <= ray or abs(other[0] - ray[0]) + abs(other[1] - ray[1]) > near:
                continue
            match = facing(known, stack, other, layer, narrow)
            rows = slice(ray[0], other[0] + 1)
            columns = slice(min(ray[1], other[1]), max(ray[1], other[1]) + 1)
            share = float((stack.quality[layer, rows, columns] >= cubes.EVIDENCE).mean())
            if match is not None and share >= SEEN:
                found.append((node, match, 0, LAYER, share))
    return found


def between(points, owner, number, cube, stack, known, tree):
    """CROSSING links from the nodes of other cubes to nodes of this one on the same sheet. tree: a
    cKDTree of the points."""
    reach = (cubes.MIDDLE - 4) / cube.finer
    middle = to_grid(stack.center, cube.finer)
    near = np.array(tree.query_ball_point(middle, reach, p=np.inf, return_sorted=True), int)
    asked = near[(np.abs(points[near] - middle) < reach).all(1) & (owner[near] != number)]
    if not len(asked):
        return []
    inside = to_cube(points[asked], cube.finer)
    narrow = cubes.NARROW * cube.finer
    on = cubes.on_layer(stack, inside, SAME * cube.finer)
    layer, _ = stack.nearest(inside)
    _, i, j, u, v, _ = stack.coordinates(inside)
    rays = np.array(sorted({ray for ray, _ in known}))
    away = np.abs(rays[None] - np.stack([i + u, j + v], 1)[:, None]).sum(2)
    closest = away.argmin(1)
    found = []
    for k in np.flatnonzero(on):
        node = facing(known, stack, tuple(rays[closest[k]].tolist()), int(layer[k]), narrow)
        if node is not None:
            found.append((asked[k], node, 0, CROSSING, 1.0))
    return found


def shortest_way(start, end):
    """Difference of two angles, at most half a turn either way."""
    return (end - start + 0.5) % 1 - 0.5


def workers():
    """How many workers SciPy can use, even on a system with no reported CPU count."""
    return os.cpu_count() or 1


def near_tracks(points, trace):
    """Distances from every point to the TRACKS_NEAR closest points of tracks, and which ones they
    are; infinite beyond ON_TRACK. A whole scroll's tracks do not fit in memory, so they are read in
    blocks."""
    far = np.full((len(points), TRACKS_NEAR), np.inf)
    which = np.zeros(far.shape, np.int64)
    for start in range(0, len(trace), TRACK_BLOCK):
        block = np.array(trace[start : start + TRACK_BLOCK])
        low, high = block[:, 0].min() - ON_TRACK, block[:, 0].max() + ON_TRACK
        rows = np.flatnonzero((points[:, 0] >= low) & (points[:, 0] <= high))
        if not len(rows):
            continue
        tree = cKDTree(block)
        found = tree.query(points[rows], k=TRACKS_NEAR, distance_upper_bound=ON_TRACK,
                           workers=workers())
        both = np.column_stack([far[rows], found[0]])
        places = np.column_stack([which[rows], found[1] + start])
        order = both.argsort(axis=1, kind="stable")[:, :TRACKS_NEAR]
        far[rows] = np.take_along_axis(both, order, axis=1)
        which[rows] = np.take_along_axis(places, order, axis=1)
    return far, which


def tracks(folder):
    """(ends of the tracks, their points z, y, x) from a .vctracks folder of the spiral fit."""
    offsets, file = folder / "offsets.i64", folder / "coordinates.i32"
    if not offsets.is_file() or offsets.stat().st_size % 8:
        raise SystemExit(f"{offsets} is missing or has an incomplete offset")
    ends = np.fromfile(offsets, "<i8")
    if not len(ends) or ends[0] != 0 or (ends[1:] < ends[:-1]).any():
        raise SystemExit(f"{offsets} must start at zero and never decrease")
    if not file.is_file() or file.stat().st_size != int(ends[-1]) * 12:
        raise SystemExit(f"{file} must have three complete coordinates per point of {offsets}")
    if not ends[-1]:
        return ends, np.empty((0, 3), np.int32)
    return ends, np.memmap(file, "<i4", "r", shape=(int(ends[-1]), 3))


def along(points, spiral, ends, trace):
    """TRACK links between the nodes on each of many long traces on the surface prediction. A trace
    may run far around the scroll between two nodes, so the angle is followed along it."""
    far, which = near_tracks(points, trace)
    node, place = np.nonzero(np.isfinite(far))
    if not len(node):
        return np.empty((0, 5))
    point, far = which[node, place], far[node, place]
    track = np.searchsorted(ends, point, side="right") - 1
    order = np.lexsort((far, track, node))
    node, track, point = node[order], track[order], point[order]
    closest = np.r_[True, (np.diff(node) != 0) | (np.diff(track) != 0)]
    node, track, point = node[closest], track[closest], point[closest]
    order = np.lexsort((point, track))
    node, track, point = node[order], track[order], point[order]
    pairs = np.flatnonzero(np.diff(track) == 0)
    a, b, first, last = node[pairs], node[pairs + 1], point[pairs], point[pairs + 1]
    angle = spiral.angle(points)
    way = np.empty(len(pairs))
    for k in range(len(pairs)):
        traced = np.r_[angle[a[k]], spiral.angle(trace[first[k] : last[k] + 1]), angle[b[k]]]
        way[k] = shortest_way(traced[:-1], traced[1:]).sum()
    short = np.round(angle[a] - angle[b])  # what wanted() takes out for a short link
    turns = short - np.round(angle[a] - angle[b] + way)
    return np.column_stack([a, b, turns, np.full(len(a), TRACK), np.ones(len(a))])


def build(found, spiral, traces=()):
    """The Network of a list of Cubes. traces: pairs of (ends, points) that along() follows."""
    points, nodes, links, of_cube, total = [], [], [], [], 0
    for number, cube in enumerate(found):
        stack, narrow = cube.load(), cubes.NARROW * cube.finer
        known = {}  # (ray, layer): node
        for string in cubes.strings(stack, spiral.in_cube(cube.finer), narrow):
            points.append(to_grid(string.points, cube.finer))
            for k, layer in enumerate(string.layer):
                known[string.ray, int(layer)] = total + k
                nodes.append((number, cube.finer, layer, stack.quality[(layer, *string.ray)]))
            count = len(string.layer)
            links += [(total + k, total + k + 1, 1, STEP, 1.0) for k in range(count - 1)]
            total += count
        links += within(known, stack, narrow)
        of_cube.append(known)
    if not points:
        raise SystemExit("No cube has layers that can be counted")
    points = np.concatenate(points)
    owner = np.repeat(np.arange(len(found)), [len(known) for known in of_cube])
    tree = cKDTree(points)
    for number, (cube, known) in enumerate(zip(found, of_cube)):
        if known:
            links += between(points, owner, number, cube, cube.load(), known, tree)
    links = np.array(links, float)
    links = np.concatenate([links, *(along(points, spiral, *some) for some in traces)])
    cube, finer, layer, evidence = np.array(nodes, float).T
    return Network(points, cube.astype(int), finer.astype(int), layer.astype(int), evidence,
                   links[:, :2].astype(int), links[:, 2], links[:, 3].astype(int), links[:, 4])


def wanted(network, spiral):
    """Difference of the numbers that every link asks for. One across the cut at angle 0 gains or
    loses a turn."""
    angle = spiral.angle(network.points)
    a, b = network.ends.T
    return (network.turns - np.round(angle[a] - angle[b])).astype(int)


def pieces(network):
    """Which connected piece of the network every node belongs to."""
    size = len(network.points)
    joined = coo_matrix((np.ones(len(network.ends)), tuple(network.ends.T)), (size, size))
    return connected_components(joined, directed=False)[1]


# ---------------------------------------------------------------- the solver


def start(network, asked):
    """Whole numbers close to the best ones for the nodes of cubes: least squares, reweighted until
    it acts like least absolute differences, then rounded piece by piece."""
    a, b = network.ends.T
    size, count = len(network.points), len(a)
    kinds = [network.kind == kind for kind in WEIGHT]
    weight = np.select(kinds, list(WEIGHT.values()), network.seen)
    rows = np.tile(np.arange(count), 2)
    signs = np.repeat([1.0, -1.0], count)
    link = coo_matrix((signs, (rows, np.r_[b, a])), (count, size)).tocsr()
    value, off = np.zeros(size), np.ones(count)
    for turn in range(ROUNDS):
        strength = weight / np.maximum(off, SHARP) if turn else weight
        normal = (link.T @ diags(strength) @ link + diags(np.full(size, 1e-7))).tocsr()
        right = link.T @ (strength * asked)
        ready = diags(1 / normal.diagonal())
        value, _ = cg(normal, right, x0=value, rtol=1e-6, maxiter=3000, M=ready)
        off = np.abs(link @ value - asked)
    piece = pieces(network)
    for one in np.flatnonzero(np.bincount(piece) > 1):  # a piece may still be moved as a whole
        here = piece == one
        value[here] -= np.angle(np.exp(2j * np.pi * value[here]).mean()) / (2 * np.pi)
    return np.round(value).astype(int)


def chosen(matrix, which):
    """The entries of a sparse matrix that a mask selects."""
    rows, columns = matrix.row[which], matrix.col[which]
    return csr_matrix((matrix.data[which], (rows, columns)), matrix.shape)


def leaps(value, a, b, asked, price, tell=None, sizes=LEAPS, worth=WORTH):
    """Better numbers, by lowering sets of nodes by one of these sizes at a time, as long as a cut
    saves more than the share worth of the price. With worth 0, no set of nodes is left that any of
    the sizes makes better.

    When only one end of a link moves by size turns, a link that is off by x turns costs up to
    size - |x| more, besides what it gains or loses by the way it is off. So one minimum cut finds
    the best set, as in exact(). Where a region is many turns off, this saves most of its cuts."""
    count, price = len(value), np.round(price * FRACTION).astype(np.int64)
    source, sink, shape = count, count + 1, (count + 2, count + 2)
    for far in sizes:
        while True:
            off = value[b] - value[a] - asked
            push, both = np.clip(off, -far, far) * price, np.maximum(far - np.abs(off), 0) * price
            pull = np.bincount(a, push, count) - np.bincount(b, push, count)
            most = np.bincount(np.r_[a, b], np.r_[both, both], count) + np.abs(pull)
            if most.max() >= MOST:
                raise OverflowError("The prices at one node are too high for SciPy's 32-bit cuts")
            held, gain, loss = both > 0, np.flatnonzero(pull < 0), np.flatnonzero(pull > 0)
            rows = np.r_[a[held], b[held], np.full(len(gain), source), loss]
            columns = np.r_[b[held], a[held], gain, np.full(len(loss), sink)]
            room = np.r_[both[held], both[held], -pull[gain], pull[loss]].astype(np.int64)
            room = csr_matrix((room, (rows, columns)), shape)
            flow = maximum_flow(room, source, sink)
            saved = -pull[gain].sum() - flow.flow_value
            if tell:
                tell((np.abs(off) * price).sum() / FRACTION, saved / FRACTION)
            if saved >= 0.5:
                value = value.copy()
                value[lowered(room - flow.flow, source)] -= far
            if saved < 0.5 or saved <= worth * (np.abs(off) * price).sum():
                break
    return value


def lowered(left, source):
    """The nodes on the source's side of a cut, from the room that is left."""
    left.data = (left.data > 0).astype(np.int8)
    left.eliminate_zeros()
    side = breadth_first_order(left, source, return_predecessors=False)
    return side[side < source]


def gathered(value, a, b, asked, price):
    """A group for every node: it goes with the neighbor that its heaviest kept link leads to."""
    kept = np.flatnonzero(value[b] - value[a] == asked)
    node, link = np.r_[a[kept], b[kept]], np.r_[kept, kept]
    order = np.lexsort((link, -price[link], node))
    first = order[np.r_[True, np.diff(node[order]) != 0]] if len(order) else order
    ends = a[link[first]], b[link[first]]
    joined = coo_matrix((np.ones(len(first)), ends), (len(value),) * 2)
    return connected_components(joined, directed=False)[1]


def grouped(value, a, b, asked, price, group):
    """The terms of the price for moving whole groups. Links between the same two groups that ask
    for the same become one."""
    rest = asked - (value[b] - value[a])
    one, other = group[a], group[b]
    back = one > other
    rows = np.column_stack([np.minimum(one, other), np.maximum(one, other),
                            np.where(back, -rest, rest)])[one != other]
    if not len(rows):
        return *np.zeros((3, 0), int), np.zeros(0)
    order = np.lexsort(rows.T)
    rows, price = rows[order], price[one != other][order]
    first = np.flatnonzero(np.r_[True, (np.diff(rows, axis=0) != 0).any(1)])
    return *rows[first].T, np.add.reduceat(price, first)


def improved(value, a, b, asked, price, tell=None, rounds=ROUNDS_OF_GROUPS):
    """Better numbers in little time: groups of nodes that hang together move as one, then smaller
    groups, and so on. Only a start for exact(), which has every node move on its own."""
    if not rounds or not len(a):
        return value
    group = gathered(value, a, b, asked, price)
    parts = grouped(value, a, b, asked, price, group)
    count = group.max() + 1
    if len(parts[0]):
        most = np.bincount(np.r_[parts[0], parts[1]], np.r_[parts[3], parts[3]], count).max()
        light = min(1.0, MOST / FRACTION / most / (4 * max(LEAPS)))  # so that no cut can overflow
        parts = *parts[:3], parts[3] * light
        move = improved(np.zeros(count, int), *parts, tell, rounds - 1)
        if rounds == 1:
            move = leaps(move, *parts, tell)
        value = value + exact(move, *parts, tell)[0][group]
    return value


def exact(value, a, b, asked, price, tell=None, flow=None):
    """The whole numbers that make the sum of price * |value[b] - value[a] - asked| as small as
    it can be, from numbers that are close, with prices rounded to 1 / FRACTION; and the last flow.

    One minimum cut finds the set of nodes that gains most when it is lowered by one turn. When no
    set gains anything, nothing better exists, because such a sum has no other valleys.
    What has flowed between two nodes stays in the next cut, taken out of the room there and added
    to what the nodes cost. That changes no cut, only the time it takes.
    tell: called with the price left and what the next cut saves.
    flow: what an earlier call gave back, if value is its answer and no price has fallen since."""
    size, price = len(value), np.round(price * FRACTION).astype(np.int64)
    if np.bincount(np.r_[a, b], np.r_[price, price], size).max() >= MOST:
        raise OverflowError("The prices at one node are too high for SciPy's 32-bit cuts")
    source, sink, shape = size, size + 1, (size + 2, size + 2)
    kept = csr_matrix(shape, dtype=np.int64) if flow is None else flow
    while True:
        off = value[b] - value[a] - asked
        push = np.sign(off) * price
        # what it costs to lower a node alone
        pull = np.bincount(a, push, size) - np.bincount(b, push, size)
        pull += np.asarray(kept.sum(axis=1)).ravel()[:size]
        held, gain, loss = off == 0, np.flatnonzero(pull < 0), np.flatnonzero(pull > 0)
        rows = np.r_[a[held], b[held], np.full(len(gain), source), loss]
        columns = np.r_[b[held], a[held], gain, np.full(len(loss), sink)]
        room = np.r_[price[held], price[held], -pull[gain], pull[loss]].astype(np.int64)
        room = csr_matrix((room, (rows, columns)), shape) - kept
        flow = maximum_flow(room, source, sink)
        saved = -pull[gain].sum() - flow.flow_value
        if tell:
            tell((np.abs(off) * price).sum() / FRACTION, saved / FRACTION)
        whole = (kept + flow.flow).tocoo()
        stays = (whole.row < size) & (whole.col < size)
        if saved < 0.5:
            return value, chosen(whole, stays)
        falls = np.zeros(size + 2, bool)
        falls[lowered(room - flow.flow, source)] = True
        kept = chosen(whole, stays & (falls[whole.row] == falls[whole.col]))
        value = value - falls[:size]
