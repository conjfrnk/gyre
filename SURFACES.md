# From turn numbers to surfaces

`surfaces.py` turns the numbers of [`turn_numbers.py`](README.md) into surfaces, one tifxyz folder for every turn that is left. VC3D's converter (`vc_tifxyz2obj`) reads them. The program takes the numbers, the followed lines, the surface prediction and the center line. It does not read the scan, ink or any published surface. Nobody corrects a sheet by hand.

    python surfaces.py numbers PREDICTION.zarr \
        --center umbilicus.json --z 3072 3648 --sense ACW --um 2.399 --out surfaces

- `numbers` is the `--out` folder of `turn_numbers.py`, with its `cubes` folder still in it. A `relative_windings.json` alone is not enough. The prediction, `--center`, `--z` and `--sense` are the same as for the numbers. With the wrong sense it stops.
- `--um` is the width of a voxel of level 0. It is needed for areas and for the size of the smallest piece.
- `--level` is the level that was numbered, 2 unless given. The prediction must hold it under the same number. The m7 predictions of the 2.4 µm scans begin at 9.6 µm as their level 0, so put that level into a store of your own as level 2. The center line must be in voxels of level 0.

576 slices of PHerc1667 (5.5 mm) took a minute with 5 workers on an M1 Max. 8,576 slices (82 mm) took 10 minutes with 7 workers on the same computer. In a run of 62 mm no process needed more than 9.2 GB. That is without the numbers, which take hours. Copy the prediction to your computer first, because it is read four times. Tests, half a minute: `python -m unittest -v test_surfaces`.

## What it writes

`turn_01` is the innermost turn that is left, `turn_02` the next one. `summary.json` has the area, the pieces and the turns that were left out. Each turn has these files:

- `x.tif`, `y.tif`, `z.tif`: the points in voxels of level 0, -1 in a hole. Column 0 is the outer end of the turn and row 0 the top of the scroll, if the scan is right-handed. Points are 8 voxels of the numbered level apart. Turns side by side share a column.
- `winding.tif`: how far along the sheet a point lies, in turns. It grows outward, by one with every turn.
- `provenance.tif`: what a point rests on. 3: a line with its number lies within 4 voxels, half the thickness of a sheet. 2: predicted papyrus does, and a point beside it had such a line before the last cuts. 1: filled. 0: a hole.
- `meta.json`: `number` is the turn in `numbers.npz`. `turn` counts from the innermost turn that is left. If nothing is left of a turn, the count has a gap there.

## What is cut, and why

The sheet is pulled onto the numbered lines, and onto predicted papyrus where there is no line. The program tries to keep the turns in order. Then every point is looked up where it lies in the end. A kind of place stays if at least three of five such places were right on both sections below, with one exception that is marked. Right means within 4 voxels of the published sheet and on its turn. These are the main kinds. The first number is a kind's share of all places. The second says how many of them were right, counted where the published sheet lies within 20 voxels. Loose pieces are found after the rest, so the kinds overlap a little.

| Kind of place | 5056 to 5632: share, right | 3648 to 4224: share, right | |
|---|---|---|---|
| a line with its number | 73.2%, .91 | 69.1%, .94 | stays |
| papyrus without a number, a line within 1.5 points | 2.1%, .77 | 1.8%, .82 | stays |
| papyrus without a number, a line 1.5 to 3 points away | .6%, .62 | .5%, .68 | cut, against the rule: we had chosen that with an earlier center line and left it |
| papyrus without a number, further from a line | 1.1%, .27 | 1.3%, .25 | cut |
| short holes, up to 2 points across, less than 8 voxels from papyrus | 1.1%, .68 | .8%, .73 | filled |
| the same, 8 voxels or more from papyrus | .2%, .53 | .2%, .57 | cut |
| two lines with its number, 6 voxels apart or more | 2.6%, .57 | 1.7%, .70 | cut, but for short holes |
| nothing | 18.3%, .12 | 23.8%, .11 | cut |
| loose pieces under 50 mm2 | 1.5%, .35 | .7%, .33 | cut |

Cells that are three times too long or too short are cut as well, and so are both sides of every crossing. The written files are tested for crossings again. The first and last row lie 4 voxels beyond the lines and count as filled.

The grades are in the [README](README.md) and, in full, in [TESTS.md](TESTS.md#the-surfaces-of-pherc1667).

## What it looks like in the scan

![An ordinary place on the published sheet and on our surface](pictures/place-middle.jpg)

*An ordinary place of PHerc1667, 11 mm wide. Green is the published sheet, light blue ours. Our surface is within 4 voxels on 83% of the papyrus here. Dark blue is a hole. Most of what is missing here has no predicted papyrus.*

![The worst place on the published sheet and on our surface](pictures/place-failure.jpg)

*The worst place of the same section. Our surface covers 6% of the papyrus here. We had lines with the right number on 92% of it, but nearly everywhere there two layers carry that number, so the program cut the sheet away.*

We fixed how to choose the two places before we made these files, but after seeing them on earlier ones. Both lie in slices 5056 to 5632, which we used to build the program. Our surfaces cover 84% of the papyrus there and 69% in the held-out section.

## Limits

- **A surface is as good as its numbers and its prediction.** Where the numbers are off by a turn, the surface is too. Where no sheet is predicted, there is none. A wrong number that fits the turns beside it goes unnoticed. Sections made apart are not one sheet, so number and unroll one tall section.
- **The outer turns.** Both causes above meet there. In the held-out section we have 91% of the papyrus of the 17 inner turns and 48% of the rest, and next to nothing of the last three turns. Our count drifts there. From about turn 25 of the published sheet, counted from the inside, nearly all wrong numbers are too low, most of them by one turn and some by two or three.
- **Two layers with one number leave a hole.** The program cuts the sheet where two lines of one number lie 6 voxels apart or more, even if one of them is right. Only a short hole is filled again, if a line with that number lies within 4 voxels. In every section that we checked this takes 12 to 33% out of one inner turn, as much as a strip .5 to 1.2 cm wide. On PHerc0332 cuts cost 10 and 14% of the two traced sheets, most of them for this reason. This is the first thing we would repair.
- **Inner turns.** The published sheet ends before the core. In each graded section our six or seven innermost turns lie further in, so nobody could compare them. The first ones are scraps.
- **What has seen what.** No surface prediction is published for this scroll. We made one with the team's released model m7. Which scrolls it learned from is not published, so read the grades as if it had seen this one. We chose our settings on two of the three graded sections. On the third the surfaces failed the 80% that we had asked for, and on PHerc0332 as well.
- **The center line was drawn by eye.** An AI model read the middle of the innermost turn off plain slices, at 33 heights over 82 mm. The line must lie inside the innermost turn at every height.
- **It does not check that your files belong together.** With the prediction of another place it still writes surfaces. Look at the shapes of the stores and at the levels yourself.
- **Heights.** Give a height that can be divided by 8 slices and ends inside the scan. One end row lies at the upper end of the range, one slice beyond the last one that was used. With `ACW` it is the last row, with `CW` the first.
- **Crossings.** We found none in our files. The test can miss an overlap of two cells that share a corner or of one twisted cell. The program tries to keep the turns in order along 2,048 rays per turn. Small reversals can stay.
- **Small pieces.** Pieces under 50 mm2 go first and turns under 10 mm2 after that, so a smaller piece can stay behind. If nothing is left at all, the program ends with an error.
- **Folds.** The sheet has one distance from the center line at each angle and turn. Where it folds back on itself, only one layer is followed.
- **Two turns can claim the same papyrus** where it has no number. This is so for 17% and 13% of the points of kind 2 on the two sections of the table. .78 and .77 of them were right, against .78 and .82 of the others, so they stay.
