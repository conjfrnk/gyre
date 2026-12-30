# Ready-made turn numbers

For sections of five scrolls and one whole scroll the numbers are done, so you can try them in a fit without hours of counting. Unpack one with `gunzip`, put it into the data set of `fit_spiral.py` as `relative_windings.json`, and use the settings of the [main README](../README.md#use-them-in-the-spiral-fit). **On PHercParis4 the team's data set already has a file of that name, with the marks that people placed.** Ours takes its place, so use a copy of the data set, or you lose the marks. The first five files are the ones in the fits of the main README, byte for byte. [`look.py`](../README.md#try-it) cannot draw these files, it needs the folder of a run.

| File | Scroll and scan | `z_begin`, `z_end` | `spiral_outward_sense` | `dense_grad_mag_factor` | Different points | Strings |
|---|---|---|---|---|---|---|
| `PHercParis4_15168-15744.json.gz` | PHercParis4, 20260411134726 | 15168, 15744 | `CW` | .1706 | 1,154,419 | 36,356 |
| `PHerc0139_5376-5952.json.gz` | PHerc0139, 20260102150214 | 5376, 5952 | `ACW` | .1830 | 596,702 | 18,920 |
| `PHerc0332_2858-3434.json.gz` | PHerc0332, 20251211183505 | 2858, 3434 | `ACW` | .1592 | 200,839 | 8,488 |
| `PHerc0211_8384-8960.json.gz` | PHerc0211, 20250821151803 | 8384, 8960 | `ACW` | .0897 | 479,130 | 15,258 |
| `PHerc1667_5056-5632.json.gz` | PHerc1667, 20251217075048 | 5056, 5632 | `ACW` | .1801 | 120,845 | 4,054 |
| `PHerc0332_704-8320.json.gz`, the whole scroll | PHerc0332, 20251211183505 | 704, 8320 | `ACW` | as above | 2,415,924 | 75,780 |

Many points are in two strings, one of each kind, so the files have more entries than that.

The factor is what [`spacing.py`](../README.md#the-spacing-of-the-fit) finds for the team's spacing field of that scan. The fits had .1705, .1829, .1576, .0896 and .1801, in the order of the table, the first four from an earlier version of that program, which weighs the strings a little differently. All are on the grid of level 2 of the scan, voxels of 9.6 µm, but for PHerc0211, whose scan starts at 9.4 µm: level 0. The first two were made with both levels. The third is cut from a run over slices 2282 to 4586 with `--coarse`, because it is better there than the section numbered alone ([how much](../TESTS.md#a-third-scroll)). The fourth was made with `--level 0 --coarse`. The fifth was made with `--coarse` from a surface prediction of our own, by the team's released model m7, because none is published for that scroll. **Its four outermost turns are mostly wrong** ([why we know](../TESTS.md#the-published-sheet-of-pherc1667)). The last is one run over the whole scroll, also with `--coarse`; it takes 370 MB unpacked, and no fit has been run with it over its whole height. All are from the program as it is here.

**For a fit over fewer slices cut a file first.** Of each string the fitter keeps only the longest unbroken run of at least two points inside the slices. In slices 2858 to 3434 that leaves 17% of the outward points that the whole-scroll file has there, and 14% of those around. [`part.py`](../part.py) keeps 92% of all entries there, and no turn between the points that stay changes. Give it the packed file, without `gunzip`, and the `z_begin` and `z_end` of your fit:

    python part.py ready-made/PHerc0332_704-8320.json.gz 2858 3434 relative_windings.json

It stops if the new file is there already. Put the new file into a copy of the data set.

We ran one fit of 3,000 steps with each in that section. In the mean of the two traced sheets, .81 of the points are on the right turn with the whole-scroll file as it is, and .84 with the file cut first. The fits with the file made for the section have .84, too, and those without counts .70 ([details](../TESTS.md#a-third-scroll)).

**The counts need their center line.** The open data has none for PHerc1667. Ours is `PHerc1667_umbilicus.json` with the [download](https://github.com/conjfrnk/gyre/releases). An AI model read it off plain slices. The counts of the 82 mm there were made with it. `PHerc1667_5056-5632.json.gz` and our fits with it had the line of the published sheet, which is not in the open data as a file. Ours nearly fits those counts, too: 9 of the 2,027 outward strings count differently with it, and 11 of the 2,027 around.

The numbers are ours and have the license of the code. The scans they were made from belong to the open data of the Vesuvius Challenge, which has terms of its own.
