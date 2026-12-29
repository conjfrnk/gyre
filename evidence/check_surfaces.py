"""Grades surfaces of PHerc1667 against the published sheet, by a sample.

    python evidence/check_surfaces.py SURFACES

SURFACES is a folder that surfaces.py has written at level 2, for example the one to download. It must cover slices 3648
to 4224, 5056 to 5632 or 7040 to 7616. For each of these, surface_places.npz holds 100,000 places on the papyrus of the
published sheet, drawn at random, with the direction across the sheet, the turn and the area each stands for. From each
place we go up to 4 voxels to both sides. The place counts if we meet the surface there and it has the right turn. One
shift by whole turns is free for each section, the one that suits the most area.

It is for PHerc1667 at level 2 only and does not notice another scroll. It trusts winding.tif and tries the 16 nearest cells
at each place. It does not test crossings, folds, windows, the file format or the absolute turn numbers."""

import json
import pathlib
import sys

import numpy as np
from PIL import Image
from scipy.spatial import cKDTree

NEAR = 4.0  # voxels of level 2, about half a sheet
CELLS = 16  # cells of our surface that are tried at each place, the nearest ones
AROUND = 16  # slices beside a section in which cells are kept


def cells(folder, low, high):
    """(cells x 4 corners x 3 in voxels of level 2, cells x 4 turns) of all files between two slices."""
    corners, turns = [], []
    for one in sorted(folder.glob("turn_*")):
        grid = np.stack([np.asarray(Image.open(one / f"{axis}.tif"), float) for axis in "zyx"], -1)
        turn = np.asarray(Image.open(one / "winding.tif"), float)
        there = grid[..., 0] > 0
        grid = grid / 4  # as the places, which come from the published files in the same way
        there &= (grid[..., 0] > low - AROUND) & (grid[..., 0] < high + AROUND)
        whole = there[:-1, :-1] & there[1:, :-1] & there[:-1, 1:] & there[1:, 1:]
        four = [(slice(None, -1), slice(None, -1)), (slice(1, None), slice(None, -1)), (slice(None, -1), slice(1, None)), (slice(1, None), slice(1, None))]
        corners.append(np.stack([grid[at][whole] for at in four], 1))
        turns.append(np.stack([turn[at][whole] for at in four], 1))
    if not corners:
        raise SystemExit("No turn files found")
    return np.concatenate(corners), np.concatenate(turns)


def met(points, ways, corners, turns):
    """(distance along the way at which a line through each point meets its triangle, infinite if it does not; the turn there)"""
    first, second = corners[:, 1] - corners[:, 0], corners[:, 2] - corners[:, 0]
    cross = np.cross(ways, second)
    size = np.einsum("ij,ij->i", first, cross)
    with np.errstate(divide="ignore", invalid="ignore"):
        start = points - corners[:, 0]
        one = np.einsum("ij,ij->i", start, cross) / size
        other = np.cross(start, first)
        two = np.einsum("ij,ij->i", ways, other) / size
        far = np.einsum("ij,ij->i", second, other) / size
    inside = (one >= -1e-6) & (two >= -1e-6) & (one + two <= 1 + 1e-6)
    return np.where(inside, np.abs(far), np.inf), turns[:, 0] + one * (turns[:, 1] - turns[:, 0]) + two * (turns[:, 2] - turns[:, 0])


def share(places, corners, turns):
    """(share of the area that has our surface within NEAR on the right turn, on any turn; the shift)"""
    points, ways, count, cm2 = (places[name].astype(float) for name in ("points", "normals", "turns", "cm2"))
    count_cells = min(CELLS, len(corners))
    if count_cells == 0:
        return [0.0, 0.0, None]
    ranks = list(range(1, count_cells + 1))  # keep a second axis even for one cell
    near = cKDTree(corners.mean(1)).query(points, k=ranks)[1]
    apart = np.full((len(points), count_cells * 2), np.nan)
    for k in range(count_cells):
        for side, three in enumerate(((0, 1, 2), (3, 2, 1))):
            far, turn = met(points, ways, corners[near[:, k]][:, three], turns[near[:, k]][:, three])
            apart[:, 2 * k + side] = np.where(far <= NEAR, np.round(turn - count), np.nan)
    rows, cols = np.nonzero(np.isfinite(apart))
    if not len(rows):
        return [0.0, 0.0, None]
    shifts, which = np.unique(apart[rows, cols], return_inverse=True)
    # A fold or a shared edge can give more than one hit at a place.
    places_hit, choices = np.divmod(np.unique(rows * len(shifts) + which), len(shifts))
    area = np.bincount(choices, weights=cm2[places_hit])
    shift = shifts[area.argmax()]
    return [cm2[found.any(1)].sum() / cm2.sum() for found in (apart == shift, np.isfinite(apart))] + [int(shift)]


def main():
    """See the top."""
    folder = pathlib.Path(sys.argv[1])
    summary = json.loads((folder / "summary.json").read_text())
    if summary.get("level") != 2:
        raise SystemExit("Expected PHerc1667 at level 2")
    turns = list(folder.glob("turn_*"))
    if len(turns) != summary.get("turns"):
        raise SystemExit("Turn folder count does not match summary.json")
    low, high = summary["slices"]
    reported = False
    with np.load(pathlib.Path(__file__).with_name("surface_places.npz")) as stored:
        for begin in sorted({int(name.split("_")[0]) for name in stored.files}):
            if begin < low or begin + 576 > high:
                continue
            reported = True
            places = {name: stored[f"{begin}_{name}"] for name in ("points", "normals", "turns", "cm2")}
            right, any_turn, shift = share(places, *cells(folder, begin, begin + 576))
            label = "no shift available" if shift is None else f"shift {shift}"
            print(f"{begin} to {begin + 576}: {right:.3f} within 4 voxels on the right turn, {any_turn:.3f} on any turn ({label})")
    if not reported:
        raise SystemExit("This folder covers none of the three complete test sections")


if __name__ == "__main__":
    main()
