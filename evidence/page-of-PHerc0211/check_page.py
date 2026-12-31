"""Works out how well the ink on our sheet of PHerc0211 agrees with the published ink, from page.npz, with NumPy alone.

usage: python check_page.py

page.npz holds one value for every second pixel of the published ink map in slices 8384 to 8960:

published                the published map, 0 to 255
along                    where the pixel lies along the page, in hundredths of a millimeter
again, gyre              what reader-v3 says at this place on the published sheet, and on ours: thousandths, 0 where the
                         sheet does not pass within 8 voxels on the right turn or where its picture ends
again_reversed, gyre_reversed   the same with the layers of the scan in the wrong order

away: how far our sheet of the right turn passes from the 35,093 points of the published sheet there, in voxels along the
normal, infinite where no crossing was found within 16 voxels."""

import pathlib

import numpy as np

HERE = pathlib.Path(__file__).resolve().parent
INK = 128  # of 255: what counts as ink in the published map
PASSES = 0.05  # share of the blank papyrus that may stand above the limit of "found"
HALF = 500  # thousandths: one limit for every sheet
SHEETS = {"again": "the published sheet, read again", "gyre": "Gyre's sheet"}


def scores(published, read, reversed_layers):
    """The numbers of one sheet, by name."""
    there = read > 0
    filled = np.where(there, read, np.median(read[there]))  # a hole counts as blank papyrus
    ink, blank = published > INK, published < np.median(published)
    turned = reversed_layers > 0
    return {
        "papyrus shared with the page": there.mean(),
        "correlation with the published map there": np.corrcoef(read[there], published[there])[0, 1],
        "the same with the layers reversed": np.corrcoef(reversed_layers[turned], published[turned])[0, 1],
        "correlation on the whole page": np.corrcoef(filled, published)[0, 1],
        "published ink above blank papyrus": (filled[ink] > np.quantile(filled[blank], 1 - PASSES)).mean(),
        "other papyrus above blank papyrus": (filled[~ink] > np.quantile(filled[blank], 1 - PASSES)).mean(),
        "published ink above one half": (filled[ink] > HALF).mean(),
        "other papyrus above one half": (filled[~ink] > HALF).mean(),
    }


def main():
    """See the top."""
    with np.load(HERE / "page.npz") as stored:
        page = {name: stored[name].astype(float) for name in stored.files}
    found = [scores(page["published"], page[name], page[f"{name}_reversed"]) for name in SHEETS]
    print(f"{'':42}" + "".join(f"{words:>34}" for words in SHEETS.values()))
    for name in found[0]:
        print(f"{name:42}" + "".join(f"{one[name]:34.3f}" for one in found))
    away = np.abs(page["away"])
    for reach in (2, 4, 8):
        print(f"our sheet of the right turn passes within {reach} voxels of {(away <= reach).mean():.3f} of the page's points")


if __name__ == "__main__":
    main()
