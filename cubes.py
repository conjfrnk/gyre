"""Counts the layers of papyrus in one cube of the scan.

fit() solves a cube of 256 voxels: map3d finds the whole stack of layers at once, seen along the
mean normal of the sheets, and evidence() checks every place of every layer against the scan and the
prediction. strings() then goes along nine rays through the cube and lists the sheets they pass, one
turn after the other, from the inside out. Points are z, y, x in voxels of the level of the cube."""

import dataclasses
from typing import NamedTuple

import map3d
import numpy as np
import torch
from scipy.interpolate import interp1d
from scipy.ndimage import gaussian_filter, map_coordinates, maximum_filter
from torch.overrides import TorchFunctionMode

SIZE = 256  # voxels along each side of a cube; map3d is made and tested for this only
MIDDLE = (SIZE - 1) / 2
SIDE = 96  # rays of map3d along both sides of a cube
PITCH = 4  # voxels between them
MIDDLE_RAY = (SIDE - 1) / 2
ACROSS = (np.arange(SIDE) - MIDDLE_RAY) * PITCH
THREADS = 2  # of PyTorch; another number rounds differently and can move a layer a little

EDGE = 12  # voxels along the walls where no face is asked which side is bright
FACES = 40_000  # places on the predicted faces that are asked, at most
DEPTHS = (5, 6, 7, 8)  # voxels in front of and behind a face where its brightness is compared

RAYS = (-80, 0, 80)  # voxels from the middle of a cube, along both of its sides: nine rays
RIM = 12  # voxels at the walls of a cube that are not trusted
EVIDENCE = 0.30  # least evidence for a layer; anything from .06 on does nearly as well
NARROW = 5  # voxels; two layers closer than this are the two faces of one sheet
WIDE = 1.7  # a gap over this many times the middle one is not taken for one turn
SHORTEST = 3  # layers in a string
STEEP = 0.15  # cosine between a cube's rays and the way outward, at least


@dataclasses.dataclass
class Stack:
    """The layers of a cube. height and quality have the axes layer, row, column of the rays; the
    height is measured from the center along frame[0], the quality is the evidence, 0 to 1."""

    center: np.ndarray
    frame: np.ndarray
    height: np.ndarray
    quality: np.ndarray

    def coordinates(self, points):
        """Height, ray (row, column), the way to the next ray (0 to 1), and whether it is inside."""
        depth, row, column = np.moveaxis((points - self.center) @ self.frame.T, -1, 0)
        row = row / PITCH + MIDDLE_RAY
        column = column / PITCH + MIDDLE_RAY
        i = np.clip(row.astype(int), 0, SIDE - 2)
        j = np.clip(column.astype(int), 0, SIDE - 2)
        u = np.clip(row - i, 0, 1)
        v = np.clip(column - j, 0, 1)
        inside = (abs(points - self.center) < MIDDLE - 4).all(-1)
        inside &= (abs(row - MIDDLE_RAY) < MIDDLE_RAY) & (abs(column - MIDDLE_RAY) < MIDDLE_RAY)
        return depth, i, j, u, v, inside

    def nearest(self, points):
        """The layer closest to each point along the rays, and how far away it is."""
        depth, i, j, u, v, _ = self.coordinates(points)
        h = self.height
        low = h[:, i, j] * (1 - u) + h[:, i + 1, j] * u
        high = h[:, i, j + 1] * (1 - u) + h[:, i + 1, j + 1] * u
        distance = abs(low * (1 - v) + high * v - depth)
        return distance.argmin(0), distance.min(0)


# ---------------------------------------------------------------- the stack of a cube


def gradients(smooth):
    """np.gradient at every second voxel at least 8 from the walls, as rows of (z, y, x)."""
    here, after, before = np.s_[8:-8:2], np.s_[9:-7:2], np.s_[7:-9:2]
    along_z = smooth[after, here, here], smooth[before, here, here]
    along_y = smooth[here, after, here], smooth[here, before, here]
    along_x = smooth[here, here, after], smooth[here, here, before]
    slopes = [(up - down) / 2.0 for up, down in (along_z, along_y, along_x)]
    return np.stack(slopes, -1).reshape(-1, 3)


def brighter_side(scan, on_face, normal):
    """1 if the scan is brighter ahead of the predicted faces, along the normal, else -1."""
    inner = np.s_[EDGE:-EDGE:3]
    faces = np.argwhere(on_face[inner, inner, inner]) * 3 + float(EDGE)
    faces = faces[np.random.default_rng(0).permutation(len(faces))[:FACES]]
    volume = map3d.tensor(scan)[None]

    def brightness(depth):
        return map3d.sample(volume, map3d.tensor(faces + depth * normal)[None]).numpy()

    ahead = sum(brightness(depth) for depth in DEPTHS).mean()
    behind = sum(brightness(-depth) for depth in DEPTHS).mean()
    return 1 if ahead > behind else -1


def axes(scan, on_face):
    """The map3d.Frame of a cube: the mean normal of the faces, toward the papyrus behind them."""
    slopes = gradients(gaussian_filter(on_face.astype(np.float32), 2))
    into = np.linalg.eigh(slopes.T @ slopes)[1][:, 2]
    into = into * brighter_side(scan, on_face, into)
    up = np.array([0.0, 1, 0]) if abs(into[0]) > 0.9999 else np.array([1.0, 0, 0])
    up = up - (up @ into) * into
    up /= np.linalg.norm(up)
    across = np.cross(up[::-1], into[::-1])[::-1]
    return map3d.Frame(into, up, across)


class SmallBatches(TorchFunctionMode):
    """Runs convolutions in pieces, which keeps their large buffers out of the memory."""

    def __torch_function__(self, function, types, args=(), kwargs=None):
        kwargs = kwargs or {}
        if function in (torch.conv1d, torch.conv2d):
            data, kernel, *rest = args
            step = max(1, 2_000_000 // (data[0].numel() * kernel.numel()))
            if step < len(data):
                parts = [function(part, kernel, *rest, **kwargs) for part in data.split(step)]
                return torch.cat(parts)
        return function(*args, **kwargs)


def build(scan, faces, frame):
    """map3d.build with bounded memory. Only independent rays are split, so nothing changes."""
    sample = map3d.sample

    def strips(volumes, points):
        if points.numel() < 4_000_000:
            return sample(volumes, points)
        out = volumes.new_empty((len(volumes), *points.shape[:-1]))
        for i in range(0, len(points), 4):
            out[:, i : i + 4] = sample(volumes, points[i : i + 4])
        return out

    try:
        map3d.sample = strips
        with SmallBatches():
            return map3d.build(scan, faces, frame)
    finally:
        map3d.sample = sample


def evidence(scan, faces, frame, height, support):
    """How well the scan and the prediction show a face at each place of each layer, 0 to 1."""
    into, up, across = frame
    base = MIDDLE + ACROSS[:, None, None] * up + ACROSS[None, :, None] * across
    out = np.zeros_like(support)
    for k, layer in enumerate(height):
        points = base + layer[..., None] * into
        inside = (abs(points - MIDDLE) <= MIDDLE - 5).all(-1)
        rays = points[inside, None] + np.arange(-5, 6)[:, None] * into
        raw, predicted = (
            map_coordinates(volume, rays.T, order=1, output=np.float32) for volume in (scan, faces)
        )
        ridge = (predicted[3:8].max(0) / 255 - predicted.min(0) / 255).clip(0, 1)
        contrast = np.clip(np.ptp(raw, axis=0) / 35, 0, 1)
        contrast *= (raw[3:8].max(0) >= 30) & (np.ptp(raw, axis=0) >= 6)
        out[k, inside] = np.sqrt(support[k, inside].clip(0, 1)) * ridge * contrast
    return out


def fit(scan, faces, corner):
    """The Stack of a cube; without layers where there is nothing to see. faces: 0 or 255."""
    center = np.asarray(corner) + MIDDLE
    empty = np.empty((0, SIDE, SIDE), np.float32)
    nothing = Stack(center, np.eye(3), empty, empty)
    if not faces.any() or faces.all() or scan.min() == scan.max():
        return nothing
    on_face = faces > 0
    asked = (slice(EDGE, -EDGE, 3),) * 3
    if not on_face[asked].any():
        on_face = maximum_filter(on_face, size=3)  # thin faces can lie between the asked voxels
        if not on_face[asked].any():
            return nothing
    torch.set_num_threads(THREADS)
    frame = axes(scan, on_face)
    if not np.isfinite(frame.into).all():
        return nothing
    field = build(scan, faces, frame)
    height, support = (np.moveaxis(part, -1, 0) for part in (field.height, field.support))
    if not np.isfinite(height).all() or not np.isfinite(support).all():
        raise ValueError(f"The layers of the cube at {corner} are not finite")
    return Stack(center, np.array(frame), height, evidence(scan, faces, frame, height, support))


# ---------------------------------------------------------------- its strings


class String(NamedTuple):
    """Sheets on one ray of a cube, one turn after the other, from the inside out."""

    points: np.ndarray
    layer: np.ndarray  # the number of each one's layer in the stack
    ray: tuple  # row and column


def center_at(line, z):
    """The center (y, x) at these heights. Beyond the ends of the line it runs on straight, as in
    the spiral fit."""
    return interp1d(line[:, 0], line[:, 1:], axis=0, assume_sorted=True,
                    fill_value="extrapolate")(z)


def outward(stack, line):
    """Cosine between the rays of a cube and the way out from the center line (rows z, y, x)."""
    away = stack.center[1:] - center_at(line, stack.center[0])
    length = np.linalg.norm(away)
    return float(stack.frame[0, 1:] @ away / length) if length else 0.0


def strings(stack, line, narrow):
    """The counted strings of a cube. narrow: NARROW in the voxels of the cube."""
    into, up, across = stack.frame
    slope = outward(stack, line)
    if len(stack.height) < SHORTEST or abs(slope) < STEEP:
        return []
    rays = [round(MIDDLE_RAY + ray / PITCH) for ray in RAYS]
    trust = stack.quality[:, rays][:, :, rays] >= EVIDENCE
    gaps = np.diff(stack.height[:, rays][:, :, rays], axis=0)
    seen = trust[1:] & trust[:-1] & (gaps >= narrow)
    if not seen.any():
        return []
    widest = WIDE * np.median(gaps[seen])
    found = []
    for i in rays:
        for j in rays:
            height, quality = stack.height[:, i, j], stack.quality[:, i, j]
            new_sheet = np.flatnonzero(np.diff(height) >= narrow) + 1
            sheets = np.split(np.arange(len(height)), new_sheet)
            kept = np.array([layers[quality[layers].argmax()] for layers in sheets])
            points = stack.center + height[kept, None] * into
            points = points + (i - MIDDLE_RAY) * PITCH * up + (j - MIDDLE_RAY) * PITCH * across
            # three or more layers close together may be two sheets
            single = np.array([np.ptp(height[layers]) for layers in sheets]) < narrow
            good = (quality[kept] >= EVIDENCE) & single
            good &= (np.abs(points - stack.center) < MIDDLE - RIM).all(1)
            # Near the center a ray can go in on one side and out on the other.
            away = points[:, 1:] - center_at(line, points[:, 0])
            radial = (away @ into[1:]) * np.sign(slope)
            good &= radial >= STEEP * np.maximum(np.linalg.norm(away, axis=1), 1e-9)
            joined = good[1:] & good[:-1] & (np.diff(height[kept]) <= widest)
            for part in np.split(np.arange(len(kept)), np.flatnonzero(~joined) + 1):
                if len(part) >= SHORTEST:
                    part = part if slope > 0 else part[::-1]
                    found.append(String(points[part], kept[part], (i, j)))
    return found


def on_layer(stack, points, close):
    """Which points lie on the layer nearest to them, and that layer is seen there."""
    depth, i, j, u, v, inside = stack.coordinates(points)
    nearest, distance = stack.nearest(points)
    row, column = np.round(i + u).astype(int), np.round(j + v).astype(int)
    seen = stack.quality[nearest, row, column] >= EVIDENCE
    return inside & seen & (distance <= close)
