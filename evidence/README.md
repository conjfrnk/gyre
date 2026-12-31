# The evidence

Use the files here to check the scores of the spiral fits. The scores of our numbers before fitting, the other programs and the sector checks need additional files.

The marks, the traced fibers and the sheet points in `points.npz` come from the open data of the Vesuvius Challenge, which has terms of its own. The fitted turns are ours.

| File | What |
|---|---|
| `points.npz` | Fitted turns or turn offsets at 286 marks, 48 new marks and 8,168 fiber points on PHercParis4, 752,873 points on 37 sheets of PHerc0139, 93,552 on two sheets of PHerc0332, 35,093 on one sheet of PHerc0211 and 887,192 on the sheet of PHerc1667 |
| `surface_places.npz` | 100,000 random places on the papyrus of the published sheet of PHerc1667 in each of three sections, with the direction across the sheet, the turn and the area each stands for |
| `check_surfaces.py` | Grades the surfaces of PHerc1667 to download at these places |
| `check_tables.py` | Shows each fit and the round spiral on PHercParis4 using NumPy alone. Average unrounded scores across the indicated starts to get the summary rows. |
| `fits_*.csv` | One row per fit. The slice ranges, with the upper bound excluded, are PHercParis4 15168 to 15744, PHerc0139 5376 to 5952, PHerc0332 2858 to 3434, PHerc0211 8384 to 8960 and PHerc1667 5056 to 5632. |
| `settings/` | What each kind of fit changes in the defaults of `fit_spiral.py`. Between random starts only `optimizer_random_seed` changes |
| `grade_fit.py` | Grades a PHercParis4 checkpoint on the original marks and fiber points. The 48 new marks are scored from stored turns by `check_tables.py`. |
| [`check_fit.py`](../README.md#check-the-fit-afterward) | Flags possible slips by comparing a finished fit with the numbers, sector by sector, without marks. Either side can be wrong. |
| [`prize-scrolls/`](prize-scrolls) | Eleven more scrolls of the Grand Prize, December 30: the scores of our counts, and seven scrolls with four fits each, two of them with a second start of two fits. `check_prize_scrolls.py` works out the line scores of the seven scrolls again. For the count pages and settings it only checks that they are there |
| [`page-of-PHerc0211/`](page-of-PHerc0211) | The published ink of a strip of PHerc0211, and what the same ink model says on the published sheet and on ours. `check_page.py` compares them with NumPy alone |
| `section.py`, `team_inputs.py` | Prepare inputs for four scrolls and print one command for each supported settings file. PHerc1667 has scores and settings only. |

Each fit has a label, a spacing factor, a step count and a start. **The main comparison ran on one rented NVIDIA RTX PRO 6000 with 96 GB.** We have 90 fits of 3,000 steps and 37 of 30,000 on that card. “Held at the shell” means the outer shell loss was on. Only PHercParis4 has a shell file. The 23 M1 Max fits labeled “on a Mac” include 21 at 3,000 steps and two at 10,000. Of the 14 Mac fits on PHercParis4, 12 ran without the shell loss. The main README tables use only the card fits.

The archive contains 150 finished fits on the first five scrolls and 28 in `prize-scrolls/`, made in one hour on another rented card of the same kind. Fits on other sections where we tried settings are outside this archive.

## Three ways to check, from seconds to hours

**1. The tables, in seconds:**

    python check_tables.py

It also shows what one average hides:

- **Short strings.** For tracks on PHercParis4, start 1 at 30,000 steps, the fit without and with our strings got 28 and 89 of 93 marks right on the two longest strings. On the other 32 strings, the “short strings” column, the counts were 151 and 177 of 193.
- **The weight of each fiber.** “Fibers” counts each point equally. One fiber has 1,890 of the 8,168 points. “Every fiber alike” averages the 19 shares. At 30,000 steps this gives .82 for tracks with our strings over three starts and .87 for tracks with machine traces in start 1.
- **The spacing.** For each fit we try 61 multipliers from .60 to 1.20 in steps of .01 on the radial turn counts. We take the smallest multiplier that gets the most of the 286 marks right and use it for each column ending in “with it.” The choice uses the test marks themselves.
- **What needs no method:** a round spiral with the spacing that suits the marks best.

**2. A checkpoint, in seconds.** `grade_fit.py` needs the environment of the fitter and three things from the team's spiral data set of PHercParis4 (`PHercParis4/representations/spiral/20260411134726-spiral-dataset-20261019084150/` in the open data): `umbilicus.json`, `relative_windings.json` and `eval_fibers`, 0.3 GB.

    python grade_fit.py villa/spiral-fitting DATASET RUN/checkpoint_fitted.ckpt

DATASET must hold the team's own `relative_windings.json`, because that file holds the marks. It must not be the folder of a fit that got ours, or our numbers would grade themselves.

**3. The fits, in hours.** In the environment of the fitter:

    python section.py villa PHercParis4 inputs villa-december

The program fetches up to 4 GB, asks the team's programs to make the tracks, and prints the command for start 1 of each supported settings file. To repeat starts 2 and 3 change `optimizer_random_seed`. The program skips inputs it cannot supply. The script prepares PHercParis4, PHerc0139, PHerc0332 and PHerc0211. It takes two checkouts of villa. d8f2247 (November 5) runs the fits. adbc99a (December 21), here `villa-december`, makes the tracks, because the program for tracks in d8f2247 imports a module that this commit does not hold. The December program takes one function from the team's package vc-reader. Where that is missing, `section.py` lets cc3d do this step, as in our own runs.

For PHercParis4 it reads about 1 GB from an 11 GB file of traces and 0.2 GB for the winding model. When we rebuilt PHerc0139 and PHerc0332 on a Mac the center line, fields and all 115,567 and 35,557 tracks matched. When we rebuilt PHerc0211 and PHercParis4 on Linux the center line, packed fields and, where used, traces and winding model matched byte for byte. The share of identical tracks was .96 and .94 respectively.

On PHerc0211 at 3,000 steps, start 1, rebuilt tracks scored .591 alone and .960 with **outward strings only**. Our original tracks scored .587 and .962 in those two fits. The archive has no equivalent pair of fits for PHercParis4. A fit of 3,000 steps took 64 to 90 minutes on an M1 Max.

## The sheets of PHerc0139

Each published sheet should lie on its own turn. A point of sheet wN is right if its turn, less N, lies within half a turn of one common value for the whole group, outer sheets (w035 to w059) or inner ones (w023 to w034). Every sheet counts the same. The turn is followed along each sheet around the scroll, by a longer program that is not here; its result for every point is in `points.npz`.

For the corrected labels we subtract one from w042 through w059, except that we subtract two in total from w046. The checker also scores the original labels. In both cases it tries shifts in steps of .05 turns. Stored offsets on PHerc0139 and PHerc1667 are in units of 1/500 of a turn. The checker compares in these units, so a point exactly half a turn off is wrong. On the nine fits whose turns we still have from before the rounding, this costs less than .001. Their stored coordinates are whole voxels.

## When the rules were written

| Test | Rule | Result |
|---|---|---|
| Fits on PHerc0139 with the first version | December 26, 2026, before the section was numbered | December 27, 7:45 am: held |
| This version alone on PHercParis4 | December 27, before the section was numbered | December 27, 9:55 am: two of three claims held |
| First fits on PHercParis4 | December 27, 8:00 am | December 27 and 28, two starts each. These early fits ran without the shell loss. |
| This version alone on PHerc0332 | December 27, before the program had run there | December 27, 1:47 pm: held |
| This version alone on PHerc0211 | December 28, 1:05 am, before the program had run there | December 28, 3:20 am: held |
| Fits on PHerc0211 | December 28, 1:05 am and 3:28 am, before any fit there | December 28, 3:31 pm: held with one random start, and at 7:20 pm with three and at full length |
| Fits on PHercParis4 with the loss for the shell | December 28, 12:38 pm and 1:05 pm, before the first of them | December 28, 7:20 pm: held, with strings around. At 30,000 steps, start 1, the fit scored .82 on fiber points with tracks alone and .66 with tracks and outward strings alone |
| Strings that go around | December 28, 5:31 pm, after seeing scores with the outward strings | December 28, 6:31 pm. The short fits met the rule on all five scrolls. |
| Card fits on PHercParis4, PHerc0139 and PHerc0332 | December 28, 2:28 pm, before scoring the first fit with the shell loss | December 28, 8:50 pm. The main comparison used three starts at 3,000 steps and one at 30,000 steps on each scroll. More long starts came later that night, and every finished one is in the tables. |
| The 48 new marks without a shift | December 28, 10:05 pm, after start 1 of the default inputs with our strings had all 48 right and before starts 2 and 3 were finished: at least .90 in every start | December 28, 10:47 pm: held, 48 of 48 in all three |
| The matched control: default inputs with the samples and weight of our side, without our strings, at 30,000 steps | December 28, 10:49 pm for start 1 and 11:16 pm for all three, before any result. If the mean got at least 260 of the 286 marks right before rescaling, or more than 24 of the 48 right without a shift, we would credit our strings with neither gain for the default inputs. | December 29, 12:31 am. The three starts got 204, 203 and 201 of 286 after alignment and none of the 48 without a shift. Neither limit was reached. |
| Tracks, winding model and fibers together | December 28, 3:15 pm, after the first short fits were graded and before any long one was | December 28, by 6:31 pm. Without our numbers they scored .65 on the marks in short fits and .63 in the long fit. |
| Controls with other labels at our points and with more samples or weight | December 28, 3:33 pm, before the first of them | December 28, 7:20 pm. Labels from the fit with tracks gave no gain on the 286 marks. Extra fiber samples helped the default inputs. |
| PHerc1667 | [TESTS.md](../TESTS.md#the-published-sheet-of-pherc1667) gives the rules for the numbers and the fits. | In start 1 at 30,000 steps the fit scored .56 with tracks and .91 with tracks and our strings. |
| Our counts alone on eleven more Grand Prize scrolls | December 30, final at 3:10 am after three repairs of the judges, before the first score | December 30, 3:11 am to 2:14 pm: five held, six failed |
| The direction from the public catalog where our lines do not give it | December 30, 10:53 am, **after seven of these scores** and before any fit on these scrolls was graded | It let in three of the seven scrolls that were fitted. All three gained. |
| Fits on seven of these scrolls | December 30, 8:38 am, before any of these fits, with three of the counts already scored. At 11:36 am we added two fits with other spacing factors. | December 30, 12:16 pm to 3:08 pm: six gained, PHerc0813 lost. Without the change in the row above it would have been three of four, and we had asked for at least four. |
| A second start on PHerc1447 and PHerc0358, for the fit with our strings and the best one without | December 30, 3:21 pm, after the scores of the first starts and before these fits began. It changes no verdict. | December 30, 6:04 pm and 7:55 pm: gains of .614 and .204, after .629 and .185 |
| PHerc0211 with tracks alone and other spacing factors | December 30, 11:52 am: a score above .70 would have called for more starts | December 30, 1:32 pm and 2:38 pm: .55 with .25 and .56 with .17 |

Times are US Eastern. The dates of the rules come from private notes. We initially used .2206 on PHercParis4 without the outer shell loss. We corrected the settings and repeated the main comparisons with the loss on. We also replaced a rounded fiber score with an exact search, restored the original sheet labels for the “as published” check and removed a fiber measure dominated by one fiber. The changes to the strings and the check on PHerc0332 are described in [TESTS.md](../TESTS.md). On December 29 we corrected the count of the turns along the two traced sheets of PHerc0332. That changed 292 of the 93,552 stored places of every fit there and raised the scores by less than .003 ([why](../TESTS.md#a-third-scroll)).
