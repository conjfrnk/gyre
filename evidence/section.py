"""Builds the inputs of one section for the spiral fit from the open data, so that you can repeat our comparison without the team's whole data set.

usage: python section.py VILLA SECTION OUT [TRACKS]

VILLA    a checkout of villa (ours: d8f2247, November 5, 2026); this runs in the Python environment of its spiral-fitting folder
SECTION  PHercParis4, PHerc0139, PHerc0332 or PHerc0211
OUT      a new folder, or the one of a stopped run; it takes up to 3.5 GB
TRACKS   a second checkout, whose programs make the tracks (ours: adbc99a, December 21, 2026). d8f2247 cannot make them: its program imports a module that this commit does not
         hold. A later VILLA may do without TRACKS. On a Mac all 35,557 tracks of PHerc0332 were the same as ours, point for point, on a Linux machine .96 of those of
         PHerc0211 and .94 of PHercParis4. Whatever made them, they are the same for every fit

It fetches the surface prediction, the fields of normals and spacing and the center line for 576 slices, and lets the team's own programs make tracks and pack the
fields. For PHercParis4 it also brings the team's traced fibers in the section (team_inputs.py: about 1 GB out of a file of 11 GB) and its winding model (0.2 GB),
if a fit in settings/ needs them. Then OUT holds one data set for every fit in settings/ that it can bring all inputs for, and the command that starts each is printed.
No scan is fetched."""

import gzip
import importlib
import json
import os
import pathlib
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor

HERE = pathlib.Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent)]

from team_inputs import OPEN, TEAMS, fibers, winding_inference  # noqa: E402
from volumes import fetch  # noqa: E402

AT_ONCE = 24  # blocks fetched side by side
MARGIN = 192  # slices of the fields beyond the section: the fitter looks past its ends
FIELD = 4  # the level of the fields, whose voxels are 4 of ours wide
STAND_IN = '''"""The one function that the team's program for tracks takes from its package vc-reader. The pieces are the same, only their numbers may differ."""
import cc3d


def label_components(mask, connectivity=6):
    """(the number of its connected piece at every voxel, how many there are)"""
    return cc3d.connected_components(mask, connectivity=connectivity, return_N=True)
'''
SECTIONS = {
    "PHercParis4": {
        "slices": (15168, 15744),
        "sheet": "20260411134726-surface-20260413141734-surface-recto-2um-ps256-L0-th0.45.zarr/2",  # the level of the prediction that has voxels of 9.6 um
        "fields": "20260411134726-lasagna-20260419180421-L2/PHercParis4-20260411134726-las-sd2-5b17ff6c_",
        "center": f"{TEAMS}/umbilicus.json",
        "finer": 1,  # voxels of the center line in one of ours
        "down": False,  # does z run from the top of the scroll to its bottom?
        "voxel": 9.6,
    },
    "PHerc0139": {
        "slices": (5376, 5952),
        "sheet": "20260102150214-surface-20260203205514-surface-recto-2um-ps192-L0-th0.5.zarr/2",
        "fields": "20260102150214-lasagna-20260419180421-L2/PHerc0139-20260102150214-lasagna-20260724_",
        "center": "PHerc0139/representations/umbilicus/20260102150214-umbilicus-20260826112529.json",
        "finer": 4,
        "down": True,
        "voxel": 9.596,
    },
    "PHerc0332": {
        "slices": (2858, 3434),
        "sheet": "20251211183505-surface-20260413222639-surface-m7-L2-th0.2.zarr/0",
        "fields": "20251211183505-lasagna-20260419180421-L2/PHerc0332-20251211183505-lasagna-20260724_",
        "center": "PHerc0332/representations/umbilicus/20251211183505-umbilicus-20260828110920.json",
        "finer": 4,
        "down": True,
        "voxel": 9.596,
    },
    "PHerc0211": {
        "slices": (8384, 8960),
        "sheet": "20250821151803-surface-20260413222639-surface-m7-L0-th0.2.zarr/0",
        "fields": "20250821151803-lasagna-20260419180421/PHerc0211_",
        "level": 2,  # of the fields: this scan has voxels of 9.362 um from the start
        "center": "PHerc0211/representations/umbilicus/20250821151803-umbilicus-20260808112626.json",
        "finer": 1,
        "down": True,
        "voxel": 9.362,
    },
}


def copy(source, target, low, high):
    """The blocks of one level of a Zarr store between two z. Blocks that are there already are not fetched again."""
    about = json.loads(fetch(f"{OPEN}/{source}/.zarray"))
    target.mkdir(parents=True, exist_ok=True)
    (target / ".zarray").write_text(json.dumps(about))
    mark, size = about.get("dimension_separator", "."), about["chunks"]
    count = [-(-length // chunk) for length, chunk in zip(about["shape"], size)]
    names = [mark.join(map(str, (z, y, x))) for z in range(max(low // size[0], 0), min(-(-high // size[0]), count[0])) for y in range(count[1]) for x in range(count[2])]

    def one(name):
        file, none = target / name, target / f"{name}.none"  # .none: asked before, the store has no such block
        if file.exists() or none.exists():
            return
        data = fetch(f"{OPEN}/{source}/{name}")
        file.parent.mkdir(parents=True, exist_ok=True)
        half = file.with_name(f"{file.name}.half")
        half.write_bytes(data or b"")
        half.rename(none if data is None else file)

    with ThreadPoolExecutor(AT_ONCE) as pool:
        list(pool.map(one, names))
    print(f"{target.parent.name}/{target.name}: {len(names)} blocks", flush=True)


def inputs(scroll, out):
    """Prediction, fields, center line, outer shell, and what the fits want of the team's fibers and winding model."""
    about = SECTIONS[scroll]
    low, high = about["slices"]
    predictions = f"{scroll}/representations/predictions"
    copy(f"{predictions}/surfaces/{about['sheet']}", out / "prediction.zarr/2", low, high)
    for field in ("nx", "ny", "grad_mag"):
        source, store = f"{predictions}/lasagna/{about['fields']}{field}.ome.zarr", out / f"lasagna_inputs/las_008_{field}.ome.zarr"
        copy(f"{source}/{about.get('level', FIELD)}", store / str(FIELD), (low - MARGIN) // 4, (high + MARGIN) // 4)
        for name in (".zattrs", ".zgroup"):
            (store / name).write_bytes(fetch(f"{OPEN}/{source}/{name}") or b'{"zarr_format": 2}')
    line = json.loads(fetch(f"{OPEN}/{about['center']}"))
    for point in line["control_points"]:
        point.update({axis: point[axis] / about["finer"] for axis in "xyz"})
    (out / "umbilicus.json").write_text(json.dumps(line))
    if scroll == "PHercParis4":  # the winding model needs the outer shell, so every fit there got it; the other scrolls have none
        (out / "outer_shell").mkdir(exist_ok=True)
        for name in ("meta.json", "x.tif", "y.tif", "z.tif"):
            (out / "outer_shell" / name).write_bytes(fetch(f"{OPEN}/{TEAMS}/outer_shell/{name}"))
    wanted = [told for _, told, missing in fits(scroll) if not missing]
    if any(told["input_use_fibers"] for told in wanted):
        fibers(out, low, high)
    if any(told["input_use_winding_inference"] for told in wanted):
        winding_inference(out)


def can_make_tracks(checkout):
    """Stops if the program for tracks of this checkout imports what the checkout does not hold."""
    needs = "vesuvius.data.utils"
    program = checkout / "spiral-fitting/extract_surface_tracks.py"
    if needs in program.read_text() and not (checkout / f"vesuvius/src/{needs.replace('.', '/')}.py").exists():
        raise SystemExit(f"{program} imports {needs}, which this version of villa does not hold. Give a later checkout as TRACKS, ours was adbc99a")


def surroundings(out):
    """The variables for the team's programs. Since December the one for tracks uses the package vc-reader, which the Python environment of November does not have.
    Where it is missing, cc3d does its part. Our own tracks were made that way, too."""
    try:
        importlib.import_module("vc_reader.geometry").label_components
        return dict(os.environ)
    except (ImportError, AttributeError):
        pass
    package = out / "stand-in/vc_reader"
    package.mkdir(parents=True, exist_ok=True)
    (package / "__init__.py").touch()
    (package / "geometry.py").write_text(STAND_IN)
    return os.environ | {"PYTHONPATH": os.pathsep.join(filter(None, (str(package.parent), os.environ.get("PYTHONPATH"))))}


def prepare(villa, tracks, scroll, out):
    """Tracks and packed fields, by the team's programs. About 10 minutes on three cores."""
    low, high = SECTIONS[scroll]["slices"]
    base = out / "tracks/default.dbm"
    base.parent.mkdir(exist_ok=True)
    variables = surroundings(out)

    def call(checkout, program, *words):
        subprocess.run([sys.executable, program, *map(str, words)], cwd=checkout / "spiral-fitting", env=variables, check=True)

    if not pathlib.Path(f"{base}.crossings.npz").exists():
        words = ["--predictions", out / "prediction.zarr/2", "--out", base, "--z-min", low, "--z-max", high, "--backend", "cpu"]
        if "--kimimaro-parallel" in (tracks / "spiral-fitting/extract_surface_tracks.py").read_text():  # not in the version of November
            words += ["--kimimaro-parallel", 3, "--downsample-factor", 4]
        call(tracks, "extract_surface_tracks.py", *words)
        call(tracks, "build_track_crossings.py", base)
    call(villa, "pack_resident_pools.py", out / "lasagna_inputs", "--what", "normals,grad_mag", "--normal-group", FIELD)


def lacking(scroll, name, told):
    """What a fit needs that this program does not bring, or None."""
    if scroll != "PHercParis4" and (told["input_use_fibers"] or told["input_use_winding_inference"]):
        return "traced fibers or a winding model, which the team's data set has for PHercParis4 only"
    if "turncount" in name:
        return "the constraint lines that turncount has published"
    if "first-version" in name:
        return "the numbers of the first version of this program, which are not published"
    if "by-itself" in name:
        return "the numbers of these slices numbered alone, which turn_numbers.py makes with --coarse; the ready-made ones are cut from a taller run"
    if told["input_use_pcl_relative"] and "turn-numbers" not in name:
        return "a copy of the ready-made numbers with other turns at the same points, which is a control and no help"
    return None


def fits(scroll):
    """(file, its settings, what it lacks or None) of every fit of a scroll in settings/."""
    for file in sorted((HERE / "settings").glob(f"{scroll}-*.json")):
        told = json.loads(file.read_text())
        yield file, told, lacking(scroll, file.stem, told)


def data_sets(villa, scroll, out):
    """One folder for every fit, linked to the common inputs, and the command that starts it."""
    section = SECTIONS[scroll]
    low, high = section["slices"]
    about = {
        "schema_version": 1, "name": scroll, "voxel_size_um": section["voxel"], "z_direction_is_top_to_bottom": section["down"], "left_handed_coordinates": False,
        "normal_zarr_group": str(FIELD), "lasagna_scale": 4, "paths": {"tracks_dbm": str(out / "tracks/default.dbm")},
    }
    found = list(fits(scroll))
    if not found:
        print(f"\nThe inputs are in {out}, but settings/ holds no fit of {scroll} yet")
    for file, told, missing in found:
        if missing:
            print(f"\n{file.stem} is left out: it also needs {missing}")
            continue
        folder = out / file.stem
        folder.mkdir(exist_ok=True)
        more = [kind for kind in ("outer_shell", "fibers", "winding_inference") if told.get(f"input_use_{kind}")]
        for name in ("umbilicus.json", "lasagna_inputs", *more):
            if not (folder / name).is_symlink():
                (folder / name).symlink_to(out / name)
        if told["input_use_pcl_relative"]:
            packed = HERE.parent / f"ready-made/{scroll}_{low}-{high}.json.gz"
            numbers = gzip.decompress(packed.read_bytes())
            if "strings-outward-alone" in file.stem:
                data = json.loads(numbers)
                data["collections"] = {
                    k: v for k, v in data["collections"].items()
                    if not v["name"].startswith("turn numbers around")
                }
                numbers = json.dumps(data, allow_nan=False).encode()
                del data
            (folder / "relative_windings.json").write_bytes(numbers)
        (folder / "spiral-scroll.json").write_text(json.dumps(about, indent=1))
        print(f'\nFIT_SPIRAL_CONFIG_OVERRIDES="$(cat {file})" FIT_SPIRAL_RUN_DIR={out}/{file.stem}-fit \\\n'
              f"    python {villa}/spiral-fitting/fit_spiral.py --dataset {folder} --cache {out}/cache")


def main():
    """See the top."""
    if len(sys.argv) not in (4, 5) or sys.argv[2] not in SECTIONS:
        raise SystemExit(__doc__)
    villa, scroll, out = pathlib.Path(sys.argv[1]).resolve(), sys.argv[2], pathlib.Path(os.path.abspath(sys.argv[3]))
    tracks = pathlib.Path(sys.argv[4]).resolve() if len(sys.argv) == 5 else villa
    can_make_tracks(tracks)
    out.mkdir(parents=True, exist_ok=True)
    holds = out / "section.txt"
    if holds.exists() and holds.read_text() != scroll:
        raise SystemExit(f"{out} holds the inputs of {holds.read_text()}; give another OUT")
    holds.write_text(scroll)
    inputs(scroll, out)
    prepare(villa, tracks, scroll, out)
    data_sets(villa, scroll, out)


if __name__ == "__main__":
    main()
