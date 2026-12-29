"""Grades spiral fits of PHercParis4 with what people marked by hand: the program behind the table at the top of the README.

usage: python grade_fit.py villa/spiral-fitting DATASET CHECKPOINT [CHECKPOINT ...]

Runs in the Python environment of the fitter, on the processor. DATASET is the folder of the team's spiral data set for PHercParis4 with umbilicus.json,
relative_windings.json (the marks) and eval_fibers. It must be theirs: with our own relative_windings.json in it, our numbers would grade themselves.
Only strings that lie wholly in the slices of the fit are used, and the stretches of fibers inside them. A fiber that leaves the slices and comes back has several.

A point of a fit has a radius and an angle. Radius over spacing, less the angle followed along the string or fiber, is the turn it lies on, up to one constant. Each
string and each stretch gets the constant that suits it best. A point is right if it then lies within half a turn of where it should."""

import json
import pathlib
import sys

import numpy as np

FINER = 4  # the fibers are stored in voxels of 2.4 um, the fit works in voxels of 9.6 um
STEP = 16  # voxels between two graded points of a fiber
LEAST = 0.25  # turns that a stretch must run around the center to be graded
AT_A_TIME = 50_000


def marks(dataset, low, high):
    """[(points z y x, turns between them)] for the strings of marks inside the slices."""
    found = []
    for string in json.loads((dataset / "relative_windings.json").read_text())["collections"].values():
        if str(string.get("name")).startswith("turn numbers"):
            raise SystemExit(f"{dataset}/relative_windings.json was written by turn_numbers.py. The judge needs the file of the team, with the marks of people")
        points = (string.get("points") or {}).values()
        rows = np.array([[*p["p"][::-1], p["wind_a"]] for p in points if p.get("wind_a") is not None], float).reshape(-1, 4)
        if len(rows) > 1 and (rows[:, 0] >= low).all() and (rows[:, 0] < high).all():
            rows = rows[np.argsort(rows[:, 3], kind="stable")]
            found.append((rows[:, :3], rows[:, 3].round()))
    return found


def fibers(dataset, low, high):
    """[(points z y x, turns that the fiber has run around the center, name)] for the stretches of horizontal fibers inside the slices."""
    center = json.loads((dataset / "umbilicus.json").read_text())["control_points"]
    z, y, x = np.array(sorted([p[axis] for axis in "zyx"] for p in center)).T
    found = []
    for file in sorted((dataset / "eval_fibers").glob("*.json")):
        fiber = json.loads(file.read_text())
        said = fiber["hv_classification"]
        if (said.get("manual_tag") or said.get("automatic_tag")) != "H":
            continue
        line = np.array(fiber["line_points"], float)[:, ::-1] / FINER
        inside = (line[:, 0] >= low) & (line[:, 0] < high)
        ends = np.flatnonzero(np.diff(np.r_[0, inside.astype(int), 0]))
        for a, b in zip(ends[::2], ends[1::2]):
            if b - a < 2:
                continue
            way = np.r_[0, np.linalg.norm(np.diff(line[a:b], axis=0), axis=1).cumsum()]
            points = np.column_stack([np.interp(np.arange(0, way[-1], STEP), way, line[a:b, axis]) for axis in range(3)])
            angle = np.arctan2(points[:, 1] - np.interp(points[:, 0], z, y), points[:, 2] - np.interp(points[:, 0], z, x)) / (2 * np.pi)
            run = np.unwrap(angle, period=1)
            if len(points) > 1 and np.ptp(run) >= LEAST:
                found.append((points, run, file.stem))
    return found


def turns(checkpoint, dataset, lines):
    """For every string or stretch two numbers for each of its points: radius over spacing, and the turns that its angle has gone around since the first point. The first
    less the second is the turn that the fit puts it on, up to one constant."""
    import torch
    from flatten_spiral_checkpoint import _build_model, _checkpoint_config
    from sample_spiral import get_theta_and_radii

    ends = np.cumsum([0] + [len(points) for points in lines])
    flat = torch.from_numpy(np.concatenate(lines).astype(np.float32))
    with torch.inference_mode():
        model = _build_model(checkpoint, _checkpoint_config(checkpoint), dataset / "umbilicus.json", torch.device("cpu"))
        transform, spacing = model.get_slice_to_spiral_transform(), model.get_dr_per_winding()
        parts = [get_theta_and_radii(transform(flat[i : i + AT_A_TIME])[..., 1:], spacing) for i in range(0, len(flat), AT_A_TIME)]
    angle, radius = (torch.cat([part[i] for part in parts]).numpy().astype(float) for i in (0, 1))
    turn, angle = radius / float(spacing), angle / (2 * np.pi)
    return [(turn[a:b], np.unwrap(angle[a:b], period=1)) for a, b in zip(ends, ends[1:])]


def right(away, turn=1):
    """How many points lie within half a turn of one common value, the best there is. Points without a value are wrong. turn: one turn in the unit of the values."""
    away = np.sort(away[np.isfinite(away)])
    return int((np.searchsorted(away, away + turn, "left") - np.arange(len(away))).max(initial=0))


def values(file, dataset):
    """(strings, what turns() says at their marks, stretches, what it says along them) of one checkpoint."""
    from checkpoint_io import load_checkpoint_cpu

    checkpoint = load_checkpoint_cpu(str(file))
    low, high = int(checkpoint["z_begin"]), int(checkpoint["z_end"])
    strings, around = marks(dataset, low, high), fibers(dataset, low, high)
    if not strings or not around:
        raise SystemExit(f"{dataset} has {len(strings)} strings of marks and {len(around)} stretches of fibers in slices {low} to {high}; both are needed")
    found = turns(checkpoint, dataset, [one[0] for one in strings + around])
    return strings, found[: len(strings)], around, found[len(strings) :]


def grade(file, dataset):
    """Shares that are right: of the marks, and of the points on fibers."""
    strings, by_mark, around, by_fiber = values(file, dataset)
    marked = sum(right(turn - way - true) for (turn, way), (_, true) in zip(by_mark, strings)) / sum(len(true) for _, true in strings)
    return marked, sum(right(turn - way) for turn, way in by_fiber) / sum(len(turn) for turn, _ in by_fiber)


def main():
    """See the top."""
    if len(sys.argv) < 4:
        raise SystemExit(__doc__)
    sys.path.insert(0, sys.argv[1])
    print("marks   fibers")
    for file in sys.argv[3:]:
        print("{:.4f}  {:.4f}".format(*grade(pathlib.Path(file), pathlib.Path(sys.argv[2]))), " ", pathlib.Path(file).parent.name, flush=True)


if __name__ == "__main__":
    main()
