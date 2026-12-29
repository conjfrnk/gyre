"""Finds the right `dense_grad_mag_factor` for the spiral fit from turn numbers, without a person.

usage: python spacing.py relative_windings.json FIELD [--level 4] [--voxels 4]

FIELD is the spacing field of the fit, the OME-Zarr store whose name ends in grad_mag: a local folder
or a public HTTPS address. --level is the level that the fit reads (`normal_zarr_group`), --voxels how
many voxels of the numbers one of its voxels is wide (`lasagna_scale`).

The field says how many turns a step through the scroll crosses, up to one factor. The fit wants to
know the factor, and with a wrong one it lays too many or too few turns. Here every string outward
is a yardstick: the field is added up along the straight line from its first point to its last, and
the sum has to be the number of turns between them. Sheets stand nearly upright, so only the way
across the slices counts, not how far a string climbs."""

import argparse
import json
import pathlib

import numpy as np
import turn_numbers
import volumes

TEAMS = 0.25  # the factor that the fitter has by itself; any other would give the same answer
STORED = 1000  # the field holds turns a voxel times this, as whole numbers (dense_grad_mag_encode_scale)
TURNS = 8  # that a string must cross to count
KNOWN = 0.6  # share of the way on which the field must have a value
PLANES = 32  # of the field, read at once


def ways(strings):
    """[(first point z, y, x, last point, turns between them)] of the strings outward that are long
    enough. Between two points of a string around lies the middle of the scroll."""
    found = []
    for string in strings:
        if string.get("name", "").startswith(turn_numbers.AROUND):
            continue
        rows = np.array([[*p["p"][::-1], p["wind_a"]] for p in string["points"].values()], float)
        first, last = rows[rows[:, 3].argmin()], rows[rows[:, 3].argmax()]
        if last[3] - first[3] >= TURNS:
            found.append((first[:3], last[:3], last[3] - first[3]))
    return found


def along(field, points):
    """The field at points in its own voxels, 0 outside. It is read a few planes at a time."""
    place = np.round(points).astype(int)
    inside = ((place >= 0) & (place < field.shape)).all(1)
    value = np.zeros(len(points), np.uint8)
    for start in np.unique(place[inside, 0] // PLANES) * PLANES:
        heights = range(start, min(start + PLANES, field.shape[0]))
        planes = field.slices(heights)
        block = np.stack([planes[z] for z in heights])
        here = np.flatnonzero(inside & (place[:, 0] >= start) & (place[:, 0] < start + PLANES))
        z, y, x = place[here].T
        value[here] = block[z - start, y, x]
    return value


def counted(field, found, voxels):
    """(turns that the field counts with the fitter's own factor, turns that there are) for every way
    along which the field is known well enough."""
    if not found:
        return np.empty((0, 2))
    steps, points = [], []
    for first, last, _ in found:
        count = int(np.linalg.norm(last - first) / voxels) + 2  # about one for a voxel of the field
        steps.append(count)
        points.append((first + (last - first) * np.linspace(0, 1, count)[:, None]) / voxels)
    value = along(field, np.concatenate(points)).astype(float)
    rows = []
    for (first, last, turns), here in zip(found, np.split(value, np.cumsum(steps)[:-1])):
        if (here > 0).mean() >= KNOWN:
            density = here[here > 0].mean() / STORED * TEAMS  # a gap in the field counts as its mean
            rows.append((density * np.linalg.norm((last - first)[1:]) * voxels, turns))
    return np.array(rows).reshape(-1, 2)


def main():
    """See the top."""
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("numbers", type=pathlib.Path)
    parser.add_argument("field")
    parser.add_argument("--level", type=int, default=4)
    parser.add_argument("--voxels", type=int, default=4)
    given = parser.parse_args()
    strings = json.loads(given.numbers.read_text())["collections"].values()
    rows = counted(volumes.Volume(given.field, given.level), ways(strings), given.voxels)
    if not len(rows):
        raise SystemExit(f"No string crosses {TURNS} turns where the field is known")
    sums = rows.sum(0)
    print(f"{len(rows)} strings: with {TEAMS} the field counts {sums[0] / sums[1]:.3f} turns for every one")
    print(f'"dense_grad_mag_factor": {TEAMS * sums[1] / sums[0]:.4f}')


if __name__ == "__main__":
    main()
