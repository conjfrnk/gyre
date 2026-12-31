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

We ran one fit of 3,000 steps with each in that section. In the mean of the two traced sheets, .81 of the points are on the right turn with the whole-scroll file as it is, and .84 with the file cut first. The fits with the file made for the section have .84, too, and those without counts .70 ([details](../TESTS.md#a-third-scroll)). On PHerc1667 it matters more. With the [counts of 82 mm](https://github.com/conjfrnk/gyre/releases) one fit over slices 5056 to 5632 got .62 with the file as it is and .91 with the file cut first ([details](../TESTS.md#the-published-sheet-of-pherc1667)).

**The counts need their center line.** The open data has none for PHerc1667. Ours is `PHerc1667_umbilicus.json` with the [download](https://github.com/conjfrnk/gyre/releases). An AI model read it off plain slices. The counts of the 82 mm there were made with it. `PHerc1667_5056-5632.json.gz` and our fits with it had the line of the published sheet, which is not in the open data as a file. Ours nearly fits those counts, too: 9 of the 2,027 outward strings count differently with it, and 11 of the 2,027 around.

## Seven scrolls of the Grand Prize

[Download them](https://github.com/conjfrnk/gyre/releases/tag/prize-scrolls), 10 to 26 MB each. They are the files that our fits of December 30 read, byte for byte, made with `--level 0 --coarse`. The slices are of level 0 of the scan, with voxels of 8.64 or 9.36 µm. All points lie inside the slices, so nothing has to be cut.

| File | Scan | `z_begin`, `z_end` | `spiral_outward_sense` | `dense_grad_mag_factor` | Lines right in the fit with them | Without them, best of three |
|---|---|---|---|---|---|---|
| `PHerc1447_6208-6784.json.gz` | 20250521151220 | 6208, 6784 | `ACW` | .1231 | **.90** | .27 |
| `PHerc0800_11712-12288.json.gz` | 20250521135224 | 11712, 12288 | `CW` | .1073 | **.87** | .44 |
| `PHerc1545_13824-14400.json.gz` | 20250821151648 | 13824, 14400 | `ACW` `*` | .0553 | **.92** | .62 |
| `PHerc1218_14848-15424.json.gz` | 20250521120456 | 14848, 15424 | `CW` `*` | .0625 | **.78** | .57 |
| `PHerc1203_14976-15552.json.gz` | 20250820131727 | 14976, 15552 | `CW` | .0780 | **.64** | .42 |
| `PHerc0358_3840-4416.json.gz` | 20250821151737 | 3840, 4416 | `ACW` `*` | .0781 | **.55** | .37 |
| `PHerc0813_11008-11584.json.gz` | 20250821151723 | 11008, 11584 | `CW` | .0702 | **.43** | .51 |

**Our counts passed a test of their own on the first three and failed it on the other four.** That test uses the same lines as the scores here. We have not found a way to tell this on a scroll without such patches ([every score](../TESTS.md#seven-more-scrolls-of-the-grand-prize-in-the-fit)). On PHerc0813 the fit with them scored .07 less than the best one without them. With only ten pairs of patches that may be chance. `*` The direction comes from the public catalog, because too few lines of the prediction go all the way around there to show it. The center lines are those of the team's open data, and for PHerc1447, PHerc1545 and PHerc1218 those that [Alexey Drobkov](https://github.com/AlexeyDrobkovStrikesBack/herculaneum-umbilici) placed by hand (MIT). Put the same line into your data set. The settings are those of the [main README](../README.md#use-them-in-the-spiral-fit) with the factor of the table.

The numbers are ours and have the license of the code. The scans they were made from belong to the open data of the Vesuvius Challenge, which has terms of its own.
