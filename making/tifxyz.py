"""One folder for every turn, as VC3D and the team's programs read a surface: x.tif, y.tif, z.tif
with the points in voxels of level 0, -1 at a hole, and meta.json. Two more channels say what every
point rests on (provenance.tif) and where along the sheet it lies, in turns (winding.tif). The files
are compressed without loss."""

import json
import uuid

import numpy as np
from PIL import Image

from making import cut, support

KINDS = {
    support.LINE: "line",
    support.PAPYRUS: "papyrus beside a line",
    cut.GAP: "filled",
}


def in_level_0(points, level):
    """Points x, y, z in voxels of level 0 from points z, y, x of a coarser level. There a voxel is
    the mean of the 2 ** level voxels a side whose middle it lies in."""
    finer = 2**level
    return points[..., ::-1] * finer + (finer - 1) / 2


def in_level(points, level):
    """The way back: points z, y, x of a coarser level from points x, y, z in voxels of level 0."""
    finer = 2**level
    return (points[..., ::-1] - (finer - 1) / 2) / finer


def save(values, file):
    """Writes one channel."""
    Image.fromarray(values).save(file, compression="tiff_adobe_deflate")


def write(folder, points, along, kind, step, voxel_um, more):
    """Writes one surface: points (rows x columns x 3: x, y, z) and their place along the sheet where
    kind is not 0. step: voxels of level 0 between two points, nominally. Returns what meta.json
    says."""
    folder.mkdir(parents=True)
    there = kind > 0
    kept = np.where(there[..., None], points, -1).astype(np.float32)
    for name, values in zip("xyz", np.moveaxis(kept, -1, 0)):
        save(values, folder / f"{name}.tif")
    save(np.where(there, along, np.nan).astype(np.float32), folder / "winding.tif")
    save(kind, folder / "provenance.tif")
    whole = cut.cells(there)
    area = cut.areas(kept.astype(float), voxel_um)[whole].sum() / 100
    known = kept[there]
    about = {
        "format": "tifxyz",
        "type": "seg",
        "uuid": str(uuid.uuid4()),
        "name": folder.name,
        "scale": [1 / step, 1 / step],
        "bbox": [known.min(0).tolist(), known.max(0).tolist()],
        "area_vx2": float(area * 1e8 / voxel_um**2),
        "area_cm2": float(area),
        "provenance": {
            words: float(np.mean(kind[there] == value)) for value, words in KINDS.items()
        },
        "share_of_grid_kept": float(there.mean()),
        **more,
    }
    (folder / "meta.json").write_text(json.dumps(about, indent=1) + "\n")
    return about


def read(folder):
    """(points x, y, z with NaN at holes, kind) of a surface that was written."""
    axes = [np.asarray(Image.open(folder / f"{name}.tif"), np.float64) for name in "xyz"]
    points = np.stack(axes, -1)
    points[(points == -1).all(-1)] = np.nan
    return points, np.asarray(Image.open(folder / "provenance.tif"))
