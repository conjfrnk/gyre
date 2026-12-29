"""Follows every predicted sheet through single slices, as lines one voxel wide.

The cubes only know stacks of nearly flat layers. Where a scroll is folded, the layers turn sharply
within a few voxels, and no cube links the two sides. In a slice of the surface prediction a sheet
is a line that simply goes around the fold. So the prediction is thinned to lines. Where three or
more meet, two sheets touch and nobody can say which goes on, so all are cut there; what is left of
a line lies on one sheet. grain.py then joins lines over the holes of the prediction."""

import itertools
import multiprocessing
from concurrent.futures import ProcessPoolExecutor

import grain
import numpy as np
from scipy.sparse import csr_matrix
from scipy.sparse.csgraph import connected_components, dijkstra

EVERY = 8  # slices from one followed slice to the next
SPUR = 8  # voxels; a shorter side branch is roughness of the prediction and not a sheet
SHORTEST = 24  # voxels; a shorter line links nothing that a cube does not link
KEPT = 2  # voxels between the points that are kept of a line
RIM = 16  # voxels beyond the longest walk that its smoothed gray values depend on


def around(width):
    """Steps to the eight neighbors of a pixel in a flattened picture, clockwise from the top."""
    return np.array([-width, -width + 1, 1, width + 1, width, width - 1, -1, -width - 1])


def rules():
    """What the neighbors of a pixel mean, for every byte with one bit for each of them: (how many
    lines leave it, whether the first pass of thin() takes it away, whether the second does)"""
    near = (np.arange(256)[:, None] >> np.arange(8) & 1).astype(bool)
    leave = (~near & np.roll(near, -1, axis=1)).sum(1)
    up, right, down, left = near.T[::2]
    outside = (near.sum(1) >= 2) & (near.sum(1) <= 6) & (leave == 1)
    first = outside & ~(up & right & down) & ~(right & down & left)
    second = outside & ~(up & right & left) & ~(up & down & left)
    return leave, first, second


LEAVE, *PASSES = rules()


def neighbors(flat, pixels, width):
    """The byte of rules() for some pixels of a flattened picture of zeros and ones."""
    code = np.zeros(len(pixels), np.uint8)
    for bit, step in enumerate(around(width)):
        code |= flat[pixels + step] << bit
    return code


def thin(flat, width):
    """The lines of a flattened picture that keep its connections: thinning of Zhang and Suen
    (Communications of the ACM 27, 1984). The rim of the picture must be empty."""
    flat = flat.copy()
    pixels, before = np.flatnonzero(flat), None
    while len(pixels) != before:
        before = len(pixels)
        for goes in PASSES:
            gone = goes[neighbors(flat, pixels, width)]
            flat[pixels[gone]] = 0
            pixels = pixels[~gone]
    return flat


def linked(flat, width):
    """(set pixels, which of them touch as a sparse matrix, how many lines leave each)"""
    pixels = np.flatnonzero(flat)
    place = np.zeros(len(flat), np.int32)
    place[pixels] = np.arange(len(pixels))
    code = neighbors(flat, pixels, width)
    pixel, bit = np.nonzero(code[:, None] >> np.arange(8, dtype=np.uint8) & 1)
    touching = np.ones(len(pixel), np.int8), (pixel, place[pixels[pixel] + around(width)[bit]])
    return pixels, csr_matrix(touching, (len(pixels), len(pixels))), LEAVE[code]


def cut(flat, width):
    """(the lines without the places where three or more meet, these places)"""
    pixels, _, leave = linked(flat, width)
    meeting, left = pixels[leave >= 3], flat.copy()
    left[meeting] = 0
    left[(meeting[:, None] + around(width)).ravel()] = 0
    return left, meeting


def pruned(flat, width):
    """The lines without spurs: short pieces with one end at a meeting place and one loose end."""
    left, meeting = cut(flat, width)
    pixels, touching, _ = linked(left, width)
    if not len(pixels) or not len(meeting):
        return flat
    count, piece = connected_components(touching, directed=False)
    end = np.asarray(touching.sum(1)).ravel() <= 1
    close, ring = np.zeros(len(flat), bool), (meeting[:, None] + around(width)).ravel()
    # Two interior pixels within two steps always have a path that avoids the empty rim.
    row, column = np.divmod(ring, width)
    inside = (row > 0) & (row < len(flat) // width - 1) & (column > 0) & (column < width - 1)
    close[(ring[inside, None] + around(width)).ravel()] = True
    held = np.bincount(piece[end & close[pixels]], minlength=count)
    loose = np.bincount(piece[end & ~close[pixels]], minlength=count)
    spur = (np.bincount(piece, minlength=count) < SPUR) & (held == 1) & (loose == 1)
    flat = flat.copy()
    flat[pixels[spur[piece]]] = 0
    return thin(flat, width)


def lines(mask):
    """[rows and columns along every line] of one slice of a prediction."""
    mask = np.pad(mask[1:-1, 1:-1], 1).astype(np.uint8)
    width = mask.shape[1]
    flat = thin(mask.ravel(), width)
    for _ in range(2):  # a spur may hide another one
        flat = pruned(flat, width)
    left, _ = cut(flat, width)
    pixels, touching, _ = linked(left, width)
    if not len(pixels):
        return []
    count, piece = connected_components(touching, directed=False)
    long = np.bincount(piece, minlength=count) >= SHORTEST
    ends = np.flatnonzero((np.asarray(touching.sum(1)).ravel() <= 1) & long[piece])
    ends = ends[np.unique(piece[ends], return_index=True)[1]]  # one of each; a ring has none
    if not len(ends):
        return []
    far = dijkstra(touching, indices=ends, min_only=True, unweighted=True)
    reached = np.flatnonzero(np.isfinite(far))
    order = reached[np.lexsort((far[reached], piece[reached]))]
    places = np.column_stack(np.divmod(pixels[order], width))
    return [part[::KEPT] for part in np.split(places, np.flatnonzero(np.diff(piece[order])) + 1)]


def followed(job):
    """[(points z, y, x along a chain of lines, which of them are on a bridge)] of one slice. job:
    its height, its shape, the prediction packed to bits, the gray values."""
    z, shape, bits, plane = job
    found = lines(np.unpackbits(bits, count=shape[0] * shape[1]).reshape(shape))
    if not found:
        return []
    if not plane.any():
        raise RuntimeError(f"The scan is empty at slice {z}, but the prediction is not")
    places = np.concatenate(found)  # only the part that a walk can reach, to save memory
    corner = np.maximum(places.min(0) - grain.FAR - RIM, 0)
    part = plane[tuple(map(slice, corner, places.max(0) + grain.FAR + RIM))].astype(np.float32)
    joined = grain.bridges(part, [line - corner for line in found])
    chains = grain.chains([line - corner for line in found], joined, KEPT)
    return [(np.column_stack([np.full(len(line), z), line + corner]), walked)
            for line, walked in chains]


def slices(scan, surface, low, high):
    """The jobs for followed(), a list for every layer of blocks."""
    heights = range(low + EVERY // 2, high, EVERY)
    for _, some in itertools.groupby(heights, lambda z: z // surface.chunks[0]):
        some = list(some)
        planes, gray = surface.slices(some), scan.slices(some, grain.AROUND)
        yield [(z, planes[z].shape, np.packbits(planes[z] > 0), gray[z]) for z in some]


def follow(scan, surface, low, high, workers):
    """(ends of the chains of lines, their points z, y, x, which of these are on a bridge) between
    two heights."""
    with ProcessPoolExecutor(workers, multiprocessing.get_context("spawn")) as pool:
        found = [chain for jobs in slices(scan, surface, low, high)
                 for some in pool.map(followed, jobs) for chain in some]
    if not found:
        return np.zeros(1, np.int64), np.empty((0, 3), np.int32), np.zeros(0, bool)
    ends = np.cumsum([0] + [len(line) for line, _ in found])
    points, walked = (np.concatenate(part) for part in zip(*found))
    return ends, points.astype(np.int32), walked
