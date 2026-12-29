"""Look for relative disagreements between a spiral fit and the turn numbers, without marks.

usage: python check_fit.py villa/spiral-fitting DATASET NUMBERS CHECKPOINT [CHECKPOINT ...]

Run in the fitter's environment on the CPU. DATASET supplies umbilicus.json.
NUMBERS must include complete outward and around strings in the fitted slices. The fit need not have used them.

Shares count sampled points strictly within half a turn of their string's median offset. The outward slope estimates
how much the error grows per counted turn. The table uses around strings only. Its first median is the offset after
centering each string. The second compares the higher and lower halves of z within each string and sector, then
takes the median of these differences. Sectors 0 to 15 follow the fitted angle from zero.
A question mark means no data. Compare sectors with one another. Neither the reference side nor the cause is known.
Wrong spacing or wrong numbers can mimic a slip, and zero medians can hide local errors."""

import json
import pathlib
import sys

import grade_fit
import numpy as np

SOME = 1500  # strings of each kind, drawn at random
SECTORS = 16


def strings(file, low, high):
    """{kind: [(points z y x, turns that the string says)]} of some strings inside the slices of the fit."""
    found = {"outward": [], "around": []}
    for string in json.loads(file.read_text())["collections"].values():
        points = string["points"]
        if len(points) < 2:
            continue
        ordered = (points[k] for k in sorted(points, key=int))  # the order used by the fitter
        rows = np.array([[*p["p"][::-1], p["wind_a"]] for p in ordered], float)
        if (rows[:, 0] >= low).all() and (rows[:, 0] < high).all():
            found["around" if string["name"].startswith("turn numbers around") else "outward"].append((rows[:, :3], rows[:, 3]))
    if not all(found.values()):
        missing = ", ".join(kind for kind, lines in found.items() if not lines)
        raise SystemExit(f"{file} lacks complete strings ({missing}) in [{low}, {high}). Use numbers made for this range.")
    chance = np.random.default_rng(1)
    return {kind: [some[k] for k in chance.permutation(len(some))[:SOME]] for kind, some in found.items()}


def differences(checkpoint, dataset, some):
    """Return offsets from the median of each string and the fitted sector of each point."""
    away, sector = [], []
    for (turn, way), (_, said) in zip(grade_fit.turns(checkpoint, dataset, [points for points, _ in some]), some):
        off = turn - way - said
        if not np.isfinite(off).all():
            raise SystemExit("Non-finite fit or turn number. Check the checkpoint and input data.")
        away.append(off - np.median(off))
        sector.append((way % 1 * SECTORS).astype(int) % SECTORS)
    return np.concatenate(away), np.concatenate(sector)


def by_height(lines, away, sector, middle):
    """Within each string, compare like sectors across the two halves of z."""
    changes = [[] for _ in range(SECTORS)]
    start = 0
    for points, _ in lines:
        stop = start + len(points)
        offsets, bins = away[start:stop], sector[start:stop]
        high = points[:, 0] >= middle
        for k in np.intersect1d(bins[high], bins[~high]):
            here = bins == k
            changes[k].append(np.median(offsets[here & high]) - np.median(offsets[here & ~high]))
        start = stop
    return changes


def summary(values):
    """Median in turns and sample count, or ? without observations."""
    return f"{np.median(values):+z.2f} ({len(values)})" if len(values) else "?"


def main():
    """See the top."""
    if len(sys.argv) < 5:
        raise SystemExit(__doc__)
    sys.path.insert(0, sys.argv[1])
    from checkpoint_io import load_checkpoint_cpu

    dataset, numbers = map(pathlib.Path, sys.argv[2:4])
    for file in map(pathlib.Path, sys.argv[4:]):
        checkpoint = load_checkpoint_cpu(str(file))
        # A resumed fit may use only part of the model's z range.
        cfg = checkpoint.get("cfg") or {}
        low = int(cfg.get("z_begin", checkpoint["z_begin"]))
        high = int(cfg.get("z_end", checkpoint["z_end"]))
        some = strings(numbers, low, high)
        out, _ = differences(checkpoint, dataset, some["outward"])
        away, sector = differences(checkpoint, dataset, some["around"])
        change = by_height(some["around"], away, sector, (low + high) / 2)
        print(f"{file}\n  Within half a turn of each string's median"
              f"  outward {(np.abs(out) < 0.5).mean():.3f}, around {(np.abs(away) < 0.5).mean():.3f}")
        # Fit a common slope with a separate intercept for each outward string.
        x = np.concatenate([said - said.mean() for _, said in some["outward"]])
        slope = f"{(x @ out) / (x @ x):+z.3f}" if np.any(x) else "?"
        print(f"  Outward error per counted turn  {slope}")
        print("  Fitted sector    Relative turns (points)    High z minus low z (strings)")
        for k, changes in enumerate(change):
            print(f"  {k:13d}    {summary(away[sector == k]):>23}    {summary(changes):>28}")
        print("  ? means no data. Spacing or numbering errors can also cause differences.", flush=True)


if __name__ == "__main__":
    main()
