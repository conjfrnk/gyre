"""What it costs to number a network against its links.

Where papyrus is pressed together a layer is often missed. Then all nine rays of a cube miss it, and
the cubes that overlap it too: one mistake with many votes. So a step from layer to layer may be no
turn, one, two or three. Its price depends on its gap, the spacing around it, the evidence and what
other cubes count, and a step that is seen many times is discounted by how strongly such mistakes go
together. The price rises ever faster with the distance from one turn, so network.exact() still
finds the best answer and proves it.

The 28 numbers in prices.json are the coefficients of three logistic regressions, two correlations
and the prices of the four kinds of links of sheets.py. They were learned on slices 3072 to 3648
(level 2) of PHerc0139 from its published sheets. The four prices were then multiplied by one factor,
chosen on slices 8448 to 9024 of PHercParis4."""

import json
import pathlib
from typing import NamedTuple

import cubes
import network as net
import numpy as np
import sheets
from scipy.sparse import csr_matrix
from scipy.spatial import cKDTree

LEARNED = pathlib.Path(__file__).resolve().parent / "prices.json"
AROUND = 24  # steps whose median gap is the spacing of a place
USUAL = 12  # voxels, only a unit for the spacing
SURE = 0.8  # evidence, only a zero point
MOST = 3  # turns that one step may be
CHEAPEST = 0.01  # price of a link that says a layer goes on


class Prices(NamedTuple):
    """The learned numbers: odds of one turn against fewer and against more, correlation of the
    mistakes of repeated steps (rays of one cube, two cubes), odds that a layer goes on, price of a
    LINE, a BRIDGE, a SLICE and an ON_LINE."""

    fewer: np.ndarray
    more: np.ndarray
    together: np.ndarray
    level: np.ndarray
    line: np.ndarray


class Seen(NamedTuple):
    """What is known about the links before anything is solved."""

    step: np.ndarray  # which links are steps on a ray
    other: np.ndarray  # which are other links between nodes of cubes
    fewer: np.ndarray  # a row for every step, for the odds of one turn against none
    more: np.ndarray  # the same against two
    pairs: tuple  # pairs of steps that repeat each other: on rays of one cube, in two cubes
    level: np.ndarray  # a row for every such link, for the odds that a layer goes on
    share: np.ndarray  # part of its vote that such a link keeps


class Answer(NamedTuple):
    """The numbers of least price and what proves them."""

    number: np.ndarray  # a turn number for every node
    off: np.ndarray  # turns by which every link disagrees with them
    parts: tuple  # the terms of the price, as network.exact() takes them
    flow: csr_matrix  # the last flow of network.exact()


def learned():
    """The Prices of prices.json."""
    stored = json.loads(LEARNED.read_text())
    return Prices(**{name: np.array(values) for name, values in stored.items()})


def copies(network, crossing):
    """How often the same two nodes are linked: two cubes that see each other link them twice."""
    a, b = network.ends[crossing].T
    pair = np.minimum(a, b) * len(network.points) + np.maximum(a, b)
    _, which, often = np.unique(pair, return_inverse=True, return_counts=True)
    count = np.ones(len(network.ends), int)
    count[crossing] = often[which]
    return count


def witnesses(network, crossing, low):
    """What other cubes count between the two ends of a step, where both ends lie on one string of
    theirs: (which step was asked, turns by the other cube, that cube's own step or -1)."""
    number = np.full(len(network.points), -1)  # of the step that begins at a node
    number[low] = np.arange(len(low))
    string = np.cumsum(np.r_[True, number[:-1] < 0])
    x, y = network.ends[crossing].T
    width = network.cube.max() + 1
    key = x * width + network.cube[y]
    order = key.argsort()
    first = np.flatnonzero(number[x] >= 0)
    place = np.searchsorted(key[order], key[first] + width).clip(max=len(key) - 1)
    second = order[place]
    same = (key[second] == key[first] + width) & (string[y[first]] == string[y[second]])
    first, second = first[same], second[same]
    return number[x[first]], y[second] - y[first], number[y[first]]


def on_other_rays(network, low, high):
    """Pairs of steps between the same two layers of a cube, on different rays."""
    names = np.column_stack([network.cube[low], network.layer[low], network.layer[high]])
    _, family = np.unique(names, axis=0, return_inverse=True)
    order, found = family.argsort(kind="stable"), []
    for apart in range(1, len(cubes.RAYS) ** 2):
        left, right = order[:-apart], order[apart:]
        found.append(np.stack([left, right])[:, family[left] == family[right]])
    return np.hstack(found)


def look(network):
    """The Seen of a network."""
    a, b = network.ends.T
    step, crossing = network.kind == net.STEP, network.kind == net.CROSSING
    other = ~step & (network.kind < net.LINE)
    low, high = a[step], b[step]
    asked, says, own = witnesses(network, crossing, low)
    one = says == 1
    twins = np.unique(np.sort([asked[one], own[one]], axis=0), axis=1)

    gap = np.linalg.norm(network.points[b] - network.points[a], axis=1)
    middle = (network.points[low] + network.points[high]) / 2
    count = min(AROUND + 1, len(low))
    near = cKDTree(middle).query(middle, k=count, workers=net.workers())[1][:, 1:]
    spacing = np.median(gap[step][near], axis=1)
    evidence = 5 * (np.minimum(network.evidence[a], network.evidence[b]) - SURE)

    def told(which):
        """Which steps have a witness of this kind."""
        return np.bincount(asked[which], minlength=len(low)) > 0

    rows = np.column_stack([
        np.ones(len(low)),
        3 * np.log(gap[step] / spacing),
        3 * np.log(spacing / USUAL),
        evidence[step],
        network.finer[low] > 1,
        np.abs(network.layer[high] - network.layer[low]) > 1,
        told(one),
    ])
    often, track = copies(network, crossing), network.kind == net.TRACK
    kind = np.select([track, often > 1, crossing], [3, 2, 1], 0)[other]
    level = np.column_stack([np.eye(4)[kind], np.log1p(gap[other] / 40), evidence[other]])
    share = np.where(kind == 0, network.seen[other], 1.0) / often[other]
    pairs = (on_other_rays(network, low, high), twins)
    fewer, more = (np.column_stack([rows, told(which)]) for which in (says < 1, says > 1))
    return Seen(step, other, fewer, more, pairs, level, share)


def priced(network, asked, seen, prices):
    """The links as absolute differences (a, b, difference, price). A step becomes three of them,
    which ask for 0, 1 and 2 turns, so that together they cost what the odds say."""
    fewer, more = seen.fewer @ prices.fewer, seen.more @ prices.more
    lift = np.minimum((fewer + more) / 2, 0)  # below one turn's price on both sides: not solvable
    fewer, more = fewer - lift, more - lift
    beyond = np.maximum(fewer, more)
    repeated = [np.bincount(pairs.ravel(), minlength=len(fewer)) for pairs in seen.pairs]
    scale = 1 / (1 + np.column_stack(repeated) @ prices.together)
    step, price = seen.step, np.empty(len(asked))
    price[step] = scale * (fewer + more) / 2
    price[seen.other] = seen.share * np.maximum(CHEAPEST, seen.level @ prices.level + np.log(2))
    on_line = ~step & ~seen.other
    price[on_line] = prices.line[network.kind[on_line] - net.LINE]
    a, b = network.ends.T
    parts = [
        (a, b, asked, price),
        (a[step], b[step], asked[step] - 1, scale * (beyond - fewer) / 2),
        (a[step], b[step], asked[step] + 1, scale * (beyond - more) / 2),
    ]
    return tuple(np.concatenate(part) for part in zip(*parts))


def first(network, asked, parts, tell=None):
    """Numbers for exact() to begin with: least squares for the nodes of cubes, votes for those on
    lines, and then whole regions moved many turns at once."""
    own, more = network.of_cubes(), np.zeros((network.cube < 0).sum(), int)
    value = net.start(own, asked[network.kind < net.LINE])
    if len(more):
        piece = net.pieces(own)
        known = piece == np.bincount(piece).argmax()
        links = *network.ends.T, asked, parts[3][: len(asked)]
        value = sheets.spread(np.r_[value, more], np.r_[known, more > 0], *links)
    return net.improved(value, *parts, tell)


def number(network, spiral, tell=None):
    """The Answer with the least price."""
    asked = net.wanted(network, spiral)
    seen = look(network)
    parts = base = priced(network, asked, seen, learned())
    value, flow = net.exact(first(network, asked, parts, tell), *parts, tell)
    fee = 1.0
    a, b = network.ends.T
    i, j, one = a[seen.step], b[seen.step], asked[seen.step]
    while True:
        turns = value[j] - value[i] - one + 1
        if ((turns >= 0) & (turns <= MOST)).all():
            return Answer(value, value[b] - value[a] - asked, parts, flow)
        # two more links that cost the same everywhere from 0 to MOST turns, and more beyond
        extra = (i, i), (j, j), (one - 1, one - 1 + MOST), np.full((2, len(i)), fee)
        parts = tuple(np.concatenate([own, *more]) for own, more in zip(base, extra))
        value, flow = net.exact(value, *parts, tell, flow)
        fee *= 10
