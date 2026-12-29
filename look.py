"""Draws the numbers of one slice on the scan, to check them by eye. Needs Pillow.

usage: python look.py NUMBERS SCAN --z Z --out FILE.png

NUMBERS is the --out folder of turn_numbers.py, SCAN the scan that it was given. Every predicted
sheet is drawn in the color of its turn. There are six colors, and the next turn outward has the
next one. So a sheet keeps its color all the way around, but for one step to the right of the
center, where a new turn begins. Sheets without a number are left out."""

import argparse
import json
import pathlib

import curves
import numpy as np
import sheets
import turn_numbers
import volumes
from PIL import Image

COLORS = np.array([[230, 60, 60], [240, 160, 30], [230, 230, 60],
                   [70, 200, 90], [70, 150, 250], [190, 90, 230]], np.uint8)
MARGIN = 40  # pixels around the outermost sheets


def numbered(folder, z):
    """(height of the followed slice closest to z, places y, x on its sheets, their numbers)"""
    with np.load(folder / "numbers.npz") as found:
        points, number, piece = (found[name] for name in ("points", "number", "piece"))
    for file in sorted((folder / "cubes").glob("lines_*.npz")):
        low, high = map(int, file.stem.split("_")[1:])
        if not low <= z < high:
            continue
        with np.load(file) as kept:
            lines = sheets.nodes(kept["ends"], kept["points"], kept["walked"])
        count = len(lines.points)
        if count and np.array_equal(points[-count:], lines.points):  # not those of an earlier --z
            break
    else:
        raise SystemExit(f"{folder} has no numbers at slice {z}")
    largest = np.bincount(piece).argmax()
    number, piece = number[-count:], piece[-count:]
    slices = np.unique(lines.trace[:, 0])
    height = slices[np.abs(slices - z).argmin()]
    here = (lines.trace[:, 0] == height) & (lines.node >= 0)
    here[here] = piece[lines.node[here]] == largest
    return height, lines.trace[here, 1:], number[lines.node[here]]


def drawn(places, number, scan, height):
    """The slice in gray, cut to where there are numbers, with the sheets in their colors. Only that
    part of the scan is read."""
    first = np.maximum(places.min(0) - MARGIN, 0)
    last = np.minimum(places.max(0) + MARGIN, scan.shape[1:])
    plane = scan.box([height, *first], [1, *(last - first)])[0]
    picture = np.repeat(plane[:, :, None], 3, axis=2)
    for down, right in np.ndindex(curves.KEPT, curves.KEPT):  # lines keep every other voxel
        row, column = (places - first + [down, right]).T
        picture[row, column] = COLORS[number % len(COLORS)]
    return picture


def main():
    """Reads, draws and writes."""
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("numbers", type=pathlib.Path)
    parser.add_argument("scan")
    parser.add_argument("--z", type=int, required=True, help="slice of --level")
    parser.add_argument("--level", type=int, default=2, help="as for turn_numbers.py")
    parser.add_argument("--out", type=pathlib.Path, required=True)
    given = parser.parse_args()
    height, places, number = numbered(given.numbers, given.z)
    if not len(places):
        raise SystemExit(f"No sheet of slice {height} has a number")
    keep = given.numbers / "blocks/scan"  # what turn_numbers.py --keep has read already
    read = json.loads((given.numbers / "cubes/inputs.json").read_text())["inputs"][0][0]
    same = turn_numbers.place(volumes.child(given.scan, given.level)) == read
    scan = volumes.Volume(given.scan, given.level, keep if keep.exists() and same else None)
    Image.fromarray(drawn(places, number, scan, height)).save(given.out)
    print(f"slice {height}: {len(np.unique(number))} turns, {given.out}")


if __name__ == "__main__":
    main()
