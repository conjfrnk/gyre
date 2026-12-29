"""Works out the tables of the README again from points.npz, in seconds and with NumPy alone.

usage: python check_tables.py

points.npz holds, for every finished fit, the turn it puts each graded point on, up to one constant: at the marks and fibers that people placed on PHercParis4, at the
points of 37 published sheets of PHerc0139, at those of two sheets that people traced on PHerc0332, at those of the one published sheet of PHerc0211, and at those of the
published sheet of PHerc1667, which goes around about 30½ times. What is right follows from that and from the rules here."""

import pathlib

import numpy as np

from grade_fit import right

POINTS = pathlib.Path(__file__).with_name("points.npz")
OUTER, INNER = range(35, 60), range(23, 35)  # past a damaged place between them the numbers of the sheets do not go on, so each group gets a constant of its own
CORRECTED = {n: -1 for n in range(42, 60)} | {46: -2}  # our reading of the scan: w042 repeats w041, w046 repeats w045, and one more sheet is counted before w047
FINE = 500  # the turns at the sheets of PHerc0139 and PHerc1667, less a number of whole turns, are stored as whole numbers of 1/500
LONG = 20  # turns from which on a string of marks counts as long
SHIFTS = 0.05  # turns between the constants that are tried for a group of sheets
STRETCHED = np.arange(0.6, 1.2001, 0.01)  # constants by which all turns of a fit are multiplied, to see what a wrong spacing alone costs
SPACINGS = np.arange(8, 40, 0.1)  # voxels from turn to turn of a round spiral


def by_line(away, line, only=None):
    """Share of the points that are right, every string or stretch with a constant of its own. only: the lines that count, all by default."""
    only = np.unique(line) if only is None else only
    return sum(right(away[line == k]) for k in only) / np.isin(line, only).sum()


def lengths(line, along):
    """{line: turns from its one end to the other}"""
    return {k: np.ptp(along[line == k]) for k in np.unique(line)}


def near(value, shift):
    """Which points lie less than half a turn from a constant. Both are whole numbers of 1/FINE of a turn: as fractions, a point exactly half a turn off would come out right
    or wrong by the last bit of the sum. It is wrong."""
    return 2 * np.abs(value - shift) < FINE


def on_sheets(value, sheet, group, correction):
    """Share of the points that lie on their own sheet's turn, one constant for the group. Every sheet counts the same. value: turns less the sheet's number, as stored."""
    rows = [value[sheet == n] - FINE * correction.get(n, 0) for n in group]
    away = np.concatenate(rows)
    shifts = np.arange(away.min() // FINE * FINE, away.max() + FINE, round(SHIFTS * FINE))
    return max(np.mean([near(row, shift).mean() for row in rows]) for shift in shifts)


def fits(data, scroll):
    """[(input, spacing factor, steps, seed), name] of the fits on one scroll, in the order of the table."""
    names = {key.rsplit("/", 1)[0] for key in data if key.startswith(f"{scroll}/") and key.endswith("/written")}
    return sorted((tuple(name.split("/")[1:]), name) for name in names)


def people(data, name=None):
    """Grades of one fit on PHercParis4, without a name those of the round spiral that suits the marks best."""
    marks, stretches = data["marks/string"], data["fibers/stretch"]
    if name:
        turns, way = data[f"{name}/marks/turns"], data[f"{name}/marks/way"] + data["marks/turn"]
        along, around = data[f"{name}/fibers/turns"], data[f"{name}/fibers/way"]
        counted = data[f"{name}/counted"]
        stretched = STRETCHED
    else:
        sense = max((1, -1), key=lambda s: max(by_line(data["marks/radius"] / d - s * data["marks/angle"] - data["marks/turn"], marks) for d in SPACINGS[::10]))
        turns, way = data["marks/radius"], sense * data["marks/angle"] + data["marks/turn"]
        along, around = data["fibers/radius"], sense * data["fibers/run"]
        counted = data["counted/radius"]  # times the constant below; the marks lie almost on one ray, so the angle is left out
        stretched = 1 / SPACINGS
    shares = [by_line(turns * c - way, marks) for c in stretched]
    best = stretched[int(np.argmax(shares))]
    lined = lengths(marks, data["marks/turn"])
    short = [k for k in lined if lined[k] < LONG]
    as_is = 1.0 if name else best
    owner = data["fibers/name"]
    each = [np.flatnonzero(owner == one) for one in np.unique(owner)]  # the stretches of every fiber
    return {
        "marks": by_line(turns * as_is - way, marks), "short strings": by_line(turns * as_is - way, marks, short), "fibers": by_line(along * as_is - around, stretches),
        "every fiber alike": np.mean([by_line(along * as_is - around, stretches, some) for some in each]),
        "48 new marks": right(counted * as_is - data["counted/turn"]) / len(counted),
        "without a shift": float((np.abs(counted * as_is - data["counted/turn"]) < 0.5).mean()),  # these marks are counted from the center, as the fit counts
        "best constant": best, "marks with it": max(shares), "fibers with it": by_line(along * best - around, stretches),
        "every fiber alike with it": np.mean([by_line(along * best - around, stretches, some) for some in each]), "new marks with it": right(counted * best - data["counted/turn"]) / len(counted),
    }


def published(data, name):
    """Grades of one fit on PHerc0139."""
    value, sheet = data[f"{name}/sheets"].astype(int), data["sheets/number"]
    return {"outer": on_sheets(value, sheet, OUTER, CORRECTED), "inner": on_sheets(value, sheet, INNER, {}), "outer as published": on_sheets(value, sheet, OUTER, {})}


def traced(data, name):
    """Grades of one fit on PHerc0332."""
    value, sheet = data[f"{name}/traced"], data["traced/sheet"]
    found = {f"sheet {n}": by_line(value[sheet == n], sheet[sheet == n]) for n in np.unique(sheet)}
    return found | {"mean": float(np.mean(list(found.values())))}


def lone(data, name):
    """Grade of one fit on PHerc0211."""
    value = data[f"{name}/sheet"]
    return {"right": right(value) / len(value)}


def whole(data, name):
    """Grades of one fit on PHerc1667: the whole sheet with one constant, every point the same, and then every turn the same."""
    value, turn = data[f"{name}/turns"].astype(int), np.floor(data["turns/gone"])
    share = right(value, FINE) / len(value)
    middles = np.arange(value.min(), value.max() + 1, round(SHIFTS * FINE))
    best = middles[np.argmax([near(value, middle).mean() for middle in middles])]
    return {"right": share, "every turn alike": float(np.mean([near(value[turn == n], best).mean() for n in np.unique(turn)]))}


JUDGES = {"PHercParis4": people, "PHerc0139": published, "PHerc0332": traced, "PHerc0211": lone, "PHerc1667": whole}


def show(rows):
    """One table: what a fit was given, and its grades."""
    print(f"{'':42} factor  steps seed  " + "  ".join(rows[0][1]))
    for (what, factor, steps, seed), grades in rows:
        print(f"{what:42} {factor:6} {steps:>6} {seed:>4}  " + "  ".join(f"{value:.3f}".rjust(len(word)) for word, value in grades.items()))


def main():
    """See the top."""
    with np.load(POINTS) as stored:
        data = {key: stored[key] for key in stored.files}
    turns = lengths(data["marks/string"], data["marks/turn"])
    long = [k for k in turns if turns[k] >= LONG]
    print(f"{len(data['marks/turn'])} marks on {len(turns)} strings, {np.isin(data['marks/string'], long).sum()} of them on the {len(long)} strings over {LONG} turns or more")
    print(f"{len(data['fibers/run'])} points on {data['fibers/stretch'].max() + 1} stretches of {len(set(data['fibers/name']))} fibers")
    for scroll, judge in JUDGES.items():
        rows = [(key, judge(data, name)) for key, name in fits(data, scroll)]
        if rows:
            print(f"\n{scroll}")
            show(rows + ([(("a round spiral, best spacing", "", "", ""), people(data))] if judge is people else []))


if __name__ == "__main__":
    main()
