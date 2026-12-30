"""Cuts a file of turn_numbers.py to the slices of a fit.

usage: python part.py relative_windings.json LOW HIGH OUT.json        (the first file may end in .gz)

Of every string the team's fitter keeps the longest unbroken run of at least two points between
z_begin and z_end and nothing else. The strings of a tall file go up and down between their points,
so a fit over a few millimeters would lose most of them. Here the points outside are taken out
beforehand.

From one point of a string to the next the fitter goes the short way around the center. A string
around the scroll stops in one sector after the other, so that the short way is the right one. Where
more than a third of a turn is left out this is no longer sure. There the string is cut, and only its
longest piece stays. So the turns between the points of a string are the same as before.

The names of the strings and the order of their points tell where to cut. So this is only for files as
turn_numbers.py writes them, and the fit needs the same center line and grid."""

import argparse
import gzip
import json
import pathlib
from ctypes import c_float

OURS, AROUND, SECTORS = "turn numbers", "turn numbers around", 48  # as in turn_numbers.py: names of the strings, and stops around
WIDEST = SECTORS // 3  # sectors from one stop to the next; at half a turn the short way may be the wrong one


def height(point):
    """The slice of a point as the fitter sees it, which rounds to 32 bits before it compares."""
    return c_float(point["p"][2]).value


def longest(string, low, high):
    """The points of a string in slices low to high, high excluded, up to a gap that is too wide."""
    points = string["points"]
    widest = len(points)
    if string["name"].startswith(AROUND):
        empty = SECTORS - len(points)  # sectors without a stop, which may all lie in one gap
        widest = max(WIDEST - empty, 1)  # the program that made the string saw to it that neighbors are near
    pieces, last = [{}], 0
    for place, (key, point) in enumerate(points.items()):
        if low <= height(point) < high:
            if place - last > widest:
                pieces.append({})
            pieces[-1][key] = point
            last = place
    return max(pieces, key=len)


def part(strings, low, high):
    """The strings with what is left of them in slices low to high, where it is two points or more."""
    found = {}
    for name, string in strings.items():
        points = longest(string, low, high)
        if len(points) > 1:
            found[name] = string | {"points": points}
    return found


def main():
    """See the top."""
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("numbers", type=pathlib.Path)
    parser.add_argument("low", type=int)
    parser.add_argument("high", type=int)
    parser.add_argument("out", type=pathlib.Path)
    given = parser.parse_args()
    if given.out.exists():
        raise SystemExit(f"{given.out} is there already")
    raw = given.numbers.read_bytes()
    data = json.loads(gzip.decompress(raw) if given.numbers.suffix == ".gz" else raw)
    strings = data["collections"]
    if not all(string["name"].startswith(OURS) for string in strings.values()):
        raise SystemExit("Only for files as turn_numbers.py writes them")
    data["collections"] = part(strings, given.low, given.high)
    if not data["collections"]:
        raise SystemExit("No string has two points left together in these slices")
    with given.out.open("x") as out:
        json.dump(data, out)
    left = data["collections"].values()
    inside = sum(given.low <= height(p) < given.high for s in strings.values() for p in s["points"].values())
    points = sum(len(s["points"]) for s in left)
    print(f"{len(left)} of {len(strings)} strings stay, with {points} of the {inside} points in these slices")


if __name__ == "__main__":
    main()
