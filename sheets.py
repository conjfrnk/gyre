"""Gives every predicted sheet points of its own, and not only the places where a ray of a cube
meets one.

The cubes count turns, but only on nine rays each. The lines of curves.py carry what was counted
along a sheet, over a fold, and from slice to slice. So a line gets a node every APART points,
linked to the next one on its line, to the same sheet in the next slice, and to the nodes of cubes
that lie on it."""

from typing import NamedTuple

import curves
import network as net
import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
from scipy.spatial import cKDTree

APART = 48  # points of a line from node to node
SAME = 3.0  # voxels between a node and a line of the next slice that is the same sheet
ON_LINE = 2.5  # voxels in the slice between a node of a cube and a line that it lies on
TURN = 3  # points of a line before and behind a node that give its direction
SWEEPS = 60  # rounds of votes at most
MOVE = 0.7  # share of the nodes that may change at a time, or neighbors would trade places


class Lines(NamedTuple):
    """Nodes on lines: points z, y, x and unit vectors across the line in the slice; the links
    between them and their kinds; all points of the lines, and the closest node of each along its
    line, -1 on bridges."""

    points: np.ndarray
    across: np.ndarray
    ends: np.ndarray
    kind: np.ndarray
    trace: np.ndarray
    node: np.ndarray


def nodes(ends, trace, walked):
    """The Lines of what curves.follow() gives."""
    if not len(trace):
        return Lines(np.empty((0, 3)), np.empty((0, 3)), np.empty((0, 2), int),
                     np.empty(0, int), trace, np.empty(0, int))
    chain = np.repeat(np.arange(len(ends) - 1), np.diff(ends))
    changes = (np.diff(chain) != 0) | (np.diff(walked.astype(np.int8)) != 0)
    first = np.flatnonzero(np.r_[True, changes])  # of every stretch that is all line or all bridge
    size = np.diff(np.r_[first, len(trace)])
    stretch = np.repeat(np.arange(len(first)), size)
    offset = (size - 1) % APART // 2  # the nodes lie in the middle of what is left over
    place = np.arange(len(trace)) - (first + offset)[stretch]
    is_node = ~walked & (place % APART == 0)
    at = np.flatnonzero(is_node)

    number = np.cumsum(is_node) - 1
    last = (size - 1 - offset) // APART
    closest = np.clip(np.round(place / APART).astype(int), 0, last[stretch])
    node = np.where(walked, -1, number[first + offset][stretch] + closest)

    here = stretch[at]
    before = trace[np.maximum(at - TURN, first[here])]
    behind = trace[np.minimum(at + TURN, first[here] + size[here] - 1)]
    way = (behind - before).astype(float)
    across = np.column_stack([np.zeros(len(at)), -way[:, 2], way[:, 1]])
    across /= np.maximum(np.linalg.norm(across, axis=1), 1e-9)[:, None]

    follows = np.flatnonzero(np.diff(chain[at]) == 0)
    passed = np.r_[0, np.cumsum(walked)]
    over = passed[at[follows + 1]] > passed[at[follows]]
    links = [(follows, follows + 1, np.where(over, net.BRIDGE, net.LINE))]
    links += from_slice_to_slice(trace, node, at)
    a, b, kind = (np.concatenate(part) for part in zip(*links))
    return Lines(trace[at].astype(float), across, np.column_stack([a, b]), kind, trace, node)


def from_slice_to_slice(trace, node, at):
    """[(nodes, nodes on the same sheet in the next slice, kind)], up and down. at: the points that
    are nodes."""
    on_line, found = {}, []
    for z in np.unique(trace[at, 0]):
        on_line[z] = np.flatnonzero((node >= 0) & (trace[:, 0] == z))
    levels = sorted(on_line)
    for low, high in zip(levels, levels[1:]):
        if high - low > curves.EVERY:  # a slice without any line lies between them
            continue
        for here, there in ((low, high), (high, low)):
            mine, other = np.flatnonzero(trace[at, 0] == here), on_line[there]
            tree = cKDTree(trace[other, 1:])
            far, which = tree.query(trace[at[mine], 1:], distance_upper_bound=SAME,
                                    workers=net.workers())
            hit = np.isfinite(far)
            found.append((mine[hit], node[other[which[hit]]], np.full(hit.sum(), net.SLICE)))
    return found


def on_lines(points, lines):
    """(which points lie on a line of the closest slice, the closest node of that line)"""
    on_line = np.flatnonzero(lines.node >= 0)
    slices = np.unique(lines.trace[:, 0])
    closest = slices[np.abs(points[:, :1] - slices).argmin(1)]
    apart = 1000  # keeps the slices from each other in one tree
    tree = cKDTree(lines.trace[on_line] * [apart, 1, 1])
    asked = np.column_stack([closest * apart, points[:, 1:]])
    far, which = tree.query(asked, distance_upper_bound=ON_LINE, workers=net.workers())
    hit = np.flatnonzero(np.isfinite(far) & (np.abs(points[:, 0] - closest) <= curves.EVERY))
    return hit, lines.node[on_line[which[hit]]]


def added(network, lines):
    """The Network with the nodes of the Lines behind its own. They belong to no cube."""
    count, more = len(network.points), len(lines.points)
    if not more:
        return network
    own, node = on_lines(network.points, lines)
    ends = np.concatenate([lines.ends + count, np.column_stack([own, node + count])])
    kind = np.r_[lines.kind, np.full(len(own), net.ON_LINE)]
    none = np.full(more, -1)
    return net.Network(
        np.concatenate([network.points, lines.points]),
        np.r_[network.cube, none], np.r_[network.finer, none], np.r_[network.layer, none],
        np.r_[network.evidence, np.zeros(more)],
        np.concatenate([network.ends, ends]), np.r_[network.turns, np.zeros(len(ends))],
        np.r_[network.kind, kind], np.r_[network.seen, np.ones(len(ends))])


# ---------------------------------------------------------------- first numbers


def votes(value, known, a, b, asked, price):
    """What the neighbors with a known number say: (node, the number that most of the price of its
    links speaks for, that price, the price that speaks for the number it has)"""
    out, back = known[a], known[b]
    node = np.r_[b[out], a[back]]
    said = np.r_[value[a[out]] + asked[out], value[b[back]] - asked[back]]
    weight = np.r_[price[out], price[back]]
    order = np.lexsort((said, node))
    node, said, weight = node[order], said[order], weight[order]
    first = np.flatnonzero(np.r_[True, (np.diff(node) != 0) | (np.diff(said) != 0)])
    node, said, weight = node[first], said[first], np.add.reduceat(weight, first)
    present, same = np.zeros(len(value)), said == value[node]
    present[node[same]] = weight[same]
    best = np.lexsort((-weight, node))
    best = best[np.r_[True, np.diff(node[best]) != 0]]
    return node[best], said[best], weight[best], present[node[best]]


def spread(value, known, a, b, asked, price):
    """Numbers for all nodes, passed on from the known ones by the votes of their neighbors, and
    then voted on again and again by the others. Only a start: it leaves less to the cuts."""
    value, known, free = value.copy(), known.copy(), ~known
    joined = coo_matrix((np.ones(len(a)), (a, b)), (len(value),) * 2)
    piece = connected_components(joined, directed=False)[1]
    first = np.unique(piece, return_index=True)[1]
    known[first[np.bincount(piece, known) == 0]] = True  # one node of every piece without any
    while True:
        some = known[a] != known[b]
        if not some.any():
            break
        node, said, *_ = votes(value, known, a[some], b[some], asked[some], price[some])
        value[node], known[node] = said, True
    chance = np.random.default_rng(67)
    for _ in range(SWEEPS):
        node, said, weight, present = votes(value, known, a, b, asked, price)
        moves = free[node] & (weight > present) & (chance.random(len(node)) < MOVE)
        if not moves.any():
            break
        value[node[moves]] = said[moves]
    return value
