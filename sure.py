"""How firmly the numbers of two points hold together.

After the last cut of network.exact() the links have room left between two points. The most that
can still flow from one to the other is exactly the extra price of the best numbering in which
their difference is one turn larger; the other way, one turn smaller. The lower of the two is the
price of being wrong between them. "At least so much" is a relation that goes on from point to
point, so for every price the points fall into blocks, and nothing inside a block can move for less.

This is a price and not a probability: links that are wrong together make a wrong block firm."""

import numpy as np
from network import FRACTION
from scipy.sparse import csr_matrix
from scipy.sparse.csgraph import connected_components, maximum_flow

LEVELS = (1, 2, 4, 6, 8, 10, 12)  # prices that blocks are found for
FEW = 18  # links; paths through a point with more are left to the exact search
ROUNDS = 8  # of the quick search; only a matter of time


def room(count, number, parts, flow):
    """What can still flow from point to point, in 1 / FRACTION of a price. parts and flow:
    the terms and the last flow of network.exact(), whose answer the numbers are."""
    a, b, asked, price = parts
    price = np.round(price * FRACTION).astype(np.int64)
    off = number[b] - number[a] - asked
    held = off == 0
    both = np.r_[price[held], price[held]], (np.r_[a[held], b[held]], np.r_[b[held], a[held]])
    left = csr_matrix(both, (count, count)) - flow[:count, :count]
    push = np.sign(off) * price
    pull = np.bincount(a, push, count) - np.bincount(b, push, count)
    if left.data.min(initial=0) < 0 or (np.asarray(flow.sum(axis=1)).ravel()[:count] + pull).any():
        raise ValueError("This flow does not belong to these numbers")
    left.setdiag(0)
    left.eliminate_zeros()
    return left


def between(left, one, other):
    """Price of a difference other - one that is a turn larger, and of one that is smaller."""
    ends = (one, other), (other, one)
    return tuple(maximum_flow(left, *pair).flow_value / FRACTION for pair in ends)


# ---------------------------------------------------------------- blocks


def shrunk(left, block):
    """The network with every block as one point."""
    entries = left.tocoo()
    a, b = block[entries.row], block[entries.col]
    leaves = a != b
    size = block.max() + 1
    return csr_matrix((entries.data[leaves], (a[leaves], b[leaves])), (size, size))


def quick(left, least):
    """Blocks by what flows directly and over one point in between. They are never too large; the
    exact search joins what is missing."""
    into = left.T.tocsr()
    arrive, leave = np.diff(into.indptr), np.diff(left.indptr)
    paths = arrive * leave
    paths[(arrive > FEW) | (leave > FEW)] = 0
    middle = np.repeat(np.arange(len(paths)), paths)
    turn = np.arange(len(middle)) - np.repeat(np.cumsum(paths) - paths, paths)
    first = into.indptr[middle] + turn // leave[middle]
    second = left.indptr[middle] + turn % leave[middle]
    flow = np.minimum(into.data[first], left.data[second])
    over = csr_matrix((flow, (into.indices[first], left.indices[second])), left.shape)
    enough = (left + over).tocsr()
    enough.data = enough.data >= least
    enough.eliminate_zeros()
    return connected_components(enough, connection="strong")


def path(ahead, back, start, end):
    """(steps of a way from start to end that still has room, None), or (None, points on one side
    of a cut without room). Searches from both ends, always on from the smaller front."""
    seen, met = ({start: None}, {end: None}), None
    fronts = [[start], [end]]
    while met is None and fronts[0] and fronts[1]:
        sizes = [sum(len(way[i]) for i in front) for way, front in zip((ahead, back), fronts)]
        side = int(sizes[0] > sizes[1])
        way, own, other, reached = (ahead, back)[side], seen[side], seen[1 - side], []
        for i in fronts[side]:
            for j, free in way[i].items():
                if free and j not in own:
                    own[j] = i
                    reached.append(j)
                    if j in other:
                        met = j
                        break
            if met is not None:
                break
        fronts[side] = reached
    if met is None:
        return None, seen[0] if not fronts[0] else seen[1]
    steps, j = [], met
    while j != start:
        steps.append((seen[0][j], j))
        j = seen[0][j]
    j = met
    while j != end:
        steps.append((j, seen[1][j]))
        j = seen[1][j]
    return steps, None


def push(ahead, back, steps, much):
    """Sends a flow along a way."""
    for i, j in steps:
        ahead[i][j] -= much
        back[j][i] -= much
        ahead[j][i] += much
        back[i][j] += much


def cut(ahead, back, start, end, least):
    """The points on one side of a cut between two points with less room than least, or None."""
    sent, side = [], None
    while least > 0:
        steps, side = path(ahead, back, start, end)
        if side is not None:
            break
        much = min(least, min(ahead[i][j] for i, j in steps))
        push(ahead, back, steps, much)
        sent.append((steps, much))
        least -= much
    for steps, much in sent:
        push(ahead, back, steps, -much)
    return side


def join(ahead, back, kept, gone):
    """Makes two points one."""
    for way, other in ((ahead, back), (back, ahead)):
        way[kept].pop(gone, None)
        way[gone].pop(kept, None)
        for i, free in way[gone].items():
            way[kept][i] = other[i][kept] = way[kept].get(i, 0) + free
            del other[i][gone]
        way[gone].clear()


def exactly(left, least):
    """The block of every point: two points are in one when no cut between them, in either
    direction, has less room than least."""
    count = left.shape[0]
    block = np.arange(count)
    most = np.minimum(np.asarray(left.sum(0)).ravel(), np.asarray(left.sum(1)).ravel())
    ahead, back = [{} for _ in range(count)], [{} for _ in range(count)]
    entries = left.tocoo()
    for i, j, free in zip(entries.row.tolist(), entries.col.tolist(), entries.data.tolist()):
        ahead[i][j] = back[j][i] = free
        ahead[j].setdefault(i, 0)
        back[i].setdefault(j, 0)
    groups = [set(np.flatnonzero(most >= least).tolist())]
    while groups:
        group = groups.pop()
        if len(group) < 2:
            continue
        one = max(group, key=most.__getitem__)
        group.remove(one)
        near = list(ahead[one])
        while group:
            while near and near[-1] not in group:
                near.pop()
            other = near.pop() if near else next(iter(group))
            side = cut(ahead, back, other, one, least) or cut(ahead, back, one, other, least)
            if side is None:
                group.remove(other)
                block[other] = one
                near.extend(ahead[other])
                join(ahead, back, one, other)
                continue
            apart = group.intersection(side)
            group -= apart
            if one in side:
                apart, group = group, apart
            groups.append(apart)  # the search goes on in the whole network, only for these points
    return np.unique(block, return_inverse=True)[1]


def blocks(left, levels=LEVELS):
    """{price: block of every point}. What holds at a high price also holds at a lower one, so the
    network shrinks from level to level."""
    points, found = np.arange(left.shape[0]), {}
    for level in sorted(levels, reverse=True):
        least = int(np.ceil(level * FRACTION))
        for _ in range(ROUNDS):
            count, block = quick(left, least)
            if count == left.shape[0]:
                break
            left, points = shrunk(left, block), block[points]
        block = exactly(left, least)
        left, points = shrunk(left, block), block[points]
        found[level] = points
    return found


def firmness(found, among):
    """(price that holds every point to the largest block, as far as it was looked for; a point of
    that block). among: the points that hang together at all."""
    top = found[max(found)]
    point = np.flatnonzero(among & (top == np.bincount(top[among]).argmax()))[0]
    price = np.zeros(len(top))
    for level in sorted(found):
        price[among & (found[level] == found[level][point])] = level
    return price, point
