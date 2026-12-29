# Gyre

*Turning and turning in the widening gyre* (W. B. Yeats)

Gyre picks points on a rolled scroll and counts the turns between them. It writes the counts as strings of points in `relative_windings.json` for `fit_spiral.py`. Nobody has to place the points by hand.

On one 5.5 mm section of PHercParis4 we checked the fit against 286 marks placed by hand. **With the team's default inputs the fit got 71% right without our strings and 96% with them, at the same settings.** The best setup we found without our strings got 82%. Each number is the mean of three starts at 30,000 steps. We allowed one shift for each of the 34 strings of marks.

[Try the ready-made files](ready-made) · [Use them in a fit](#use-them-in-the-spiral-fit) · [Check the scores with NumPy](evidence)

![Turns that four fits count along two strings of marks](pictures/long-strings.png)

*PHercParis4, start 1 at 30,000 steps. Gray shows the counts people made on the two longest strings of marks. They counted 50 and 41 turns. “Nothing added” means tracks alone, which gave 57 and 46. “Turn numbers” means tracks with our strings, which gave 50 and 41. “More fibers” means the default inputs with more samples from the same machine traces. The [other inputs table](#other-inputs-on-phercparis4) includes the default inputs with our strings.*

This addresses the team's [open problem](https://scrollprize.org/2026_open_problems) of automating relative winding annotations.

Give it the 8-bit scan, a surface mask, the center line and the winding direction. It runs on the CPU and writes relative winding annotations as a VC3D point collection. The [ready-made files](ready-made) cover five sections and all 73 mm of PHerc0332. The five sections range from about 121,000 to 1.15 million distinct points.

## What it does for the spiral fit

We ran the team's fitter on 576 slices of each scroll, about 5.5 mm (5.4 mm on PHerc0211). In this table both sides used tracks, the same fields and a common spacing factor estimated from our strings. Neither used verified patches. For the second fit in each pair we enabled the relative windings and set their sample count, minimum point spacing, track exclusion radius and loss weight. Neither side in this table used the winding model or machine traces.

A point counts if the error is less than half a turn after alignment. We allow one shift per string of marks, per stretch of fiber and per sheet on PHerc0332 and PHerc0211. PHerc0139 gets one shift per group of sheets, with each sheet weighted equally. PHerc1667 gets one shift for the whole sheet in the section.

| Scroll | What we scored | Tracks, 3,000 steps | **With strings** | Tracks, 30,000 steps | **With strings** |
|---|---|---|---|---|---|
| PHercParis4 | 286 marks that people set across the turns | .64 | **.94** | .62 | **.94** |
| | 48 more marks on one line from turn 16 to 63, after one shift | .35 | **.99** | .33 | **1.00** |
| | 8,168 points on fibers that people traced around the scroll | .80 | **.86** | .81 | **.86** |
| PHerc0139 | 25 published outer sheets | .38 | **.70** | .36 | **.70** |
| | 12 published inner sheets | .41 | **.80** | .56 | **.80** |
| PHerc0332 | two sheets that people traced | .70 | **.84** | .70 | **.84** |
| PHerc0211 | one published sheet near the center | .55 | **.96** | .47 | **.96** |
| PHerc1667 | 887,192 points across about 30½ turns of one sheet | .25 | **.91** | .56 | **.91** |

This table averages three starts at 3,000 steps. At 30,000 steps it averages three on PHercParis4 and two on the other scrolls. [Every start](TESTS.md#the-fits-one-by-one) is listed. On PHerc0332 we took the numbers from a 22 mm run. On PHerc1667 the center line came from the published sheet itself and the surface model had seen parts of the scroll.

**Counting from the center.** The 48 marks lie on one line on slice 15694 of PHercParis4, from turn 16 to 63. At 30,000 steps, tracks alone got 16 right after one shift and 2 without it in each start. Tracks with our strings got 48 and 0. With the default inputs and our strings, all three fits got all 48 right without a shift. With the same inputs and settings but without our strings, each of the three got 19 after one shift and none without it. In separate runs of 3,000 steps with the default inputs and our strings the median count was about three turns low.

**Two strings of marks account for most of the difference.** They hold 93 of the 286 marks. Over the three starts at 30,000 steps, the default inputs with our strings got 212 more marks right than the same fits without them. Of those, 158 came from these two strings. For tracks in start 1, the counts without and with our strings were 28 and 89 of 93 on these strings and 151 and 177 of 193 on the other 32.

**Do extra points alone help the fit with tracks?** At 3,000 steps on PHercParis4, start 1, tracks alone scored .64. With our points and strings, the fit scored .62 when tracks supplied the labels and .95 when our program supplied them.

### Other inputs on PHercParis4

The fit can use machine traces of fibers. We score the fitted turns on fibers traced by hand in `eval_fibers`. The default inputs here are the winding model and machine traces without tracks. Rows with the winding model use its spacing.

**The sample settings.** For the default inputs we first raised the sample setting to 16,500 and left the loss weight at its default. With our strings there it is 33,000 at a loss weight of 40, with minimum point spacing and track exclusion set to zero. The matched control has exactly these settings and inputs, but not our strings. At 30,000 steps its three starts got 204, 203 and 201 of the 286 marks. With our strings they got 273, 273 and 274. The row with tracks, winding model, machine traces and our strings also uses 33,000 and 40. With tracks and our strings alone the settings are 16,500 and 20. [All settings](evidence/settings)

In both tables the first three scores are for 3,000 steps and the last three for 30,000. The new marks get one shift. Short fits average three starts except the matched control, which uses start 1. At 30,000 steps five setups average three starts. They are tracks alone, tracks with both kinds of strings, and the default inputs at 16,500, in the matched control and with our strings. All other fitted rows at 30,000 steps use start 1. A blank means we have no such fit.

| Inputs on slices 15168 to 15744 | marks | new marks | fibers | marks, full length | new marks, full length | fibers, full length |
|---|---|---|---|---|---|---|
| round spiral, no fit | .58 | .42 | .14 | | | |
| tracks | .64 | .35 | .80 | .62 | .33 | .81 |
| tracks and winding model | .65 | .34 | .81 | .63 | .33 | .83 |
| tracks and machine traces | .64 | .34 | .84 | .64 | .31 | .87 |
| tracks, winding model and machine traces | .65 | .34 | .84 | .63 | .31 | .85 |
| default inputs (winding model and machine traces, no tracks) | .64 | .49 | .29 | .79 | .71 | .68 |
| default inputs, sample setting 16,500 | .86 | .80 | .62 | .82 | .69 | .90 |
| default inputs, 33,000 at weight 40, no strings (matched control) | .70 | .40 | .89 | .71 | .40 | .92 |
| tracks and outward strings only | .93 | .97 | .80 | .93 | .98 | .66 |
| **tracks and both kinds of strings** | .94 | .99 | .86 | .94 | 1.00 | .86 |
| **default inputs, 33,000 at weight 40, both kinds of strings** | .94 | .99 | .88 | .96 | 1.00 | .91 |
| **tracks, winding model, machine traces and both kinds of strings** | .94 | 1.00 | .89 | .94 | 1.00 | .88 |

**Why two kinds of strings?** Strings that go outward tell the fit how far apart the layers are. Strings around the scroll tie one side to the other. We added them after seeing a slip here. With tracks at 30,000 steps, start 1, the fit scored .66 on fiber points with outward strings alone and .86 with both kinds. The marks stayed at .93. [What changed](TESTS.md#strings-that-go-around)

**How much can a change of scale explain?** For each fit we chose the multiplier that scored highest on the 286 marks themselves, then used it on all three measures. This is a check after fitting. At 30,000 steps the mean for the default inputs at 16,500 goes from .82 to .89. For the default inputs with our strings it rounds to .96 both times. The matched control goes from .71 to .83.

| turns rescaled | marks | new marks | fibers | marks, full length | new marks, full length | fibers, full length |
|---|---|---|---|---|---|---|
| tracks | .73 | .59 | .85 | .77 | .75 | .86 |
| tracks and winding model | .76 | .73 | .86 | .79 | .88 | .87 |
| tracks and machine traces | .72 | .64 | .89 | .73 | .62 | .92 |
| tracks, winding model and machine traces | .76 | .70 | .89 | .80 | .81 | .89 |
| default inputs (winding model and machine traces, no tracks) | .68 | .37 | .29 | .83 | .88 | .70 |
| default inputs, sample setting 16,500 | .86 | .82 | .61 | .89 | .91 | .91 |
| default inputs, 33,000 at weight 40, no strings (matched control) | .81 | .79 | .92 | .83 | .88 | .94 |
| **tracks and both kinds of strings** | .95 | .99 | .86 | .94 | .99 | .86 |
| **default inputs, 33,000 at weight 40, both kinds of strings** | .94 | 1.00 | .89 | .96 | 1.00 | .91 |
| **tracks, winding model, machine traces and both kinds of strings** | .94 | 1.00 | .89 | .94 | 1.00 | .88 |

**On fibers the result depends on what you count.** At 30,000 steps before rescaling, tracks alone and tracks with our strings score .81 and .86 by point. When each of the 19 fibers counts equally the scores are .81 and .82. Tracks with machine traces score .87 by both measures in start 1. The default inputs at 16,500 and the default inputs with our strings score .90 and .91 by point. Both round to .88 when each fiber counts equally. The matched control scores .92 by point and .90 with each fiber equal, a little more than with our strings. So with the default inputs our strings bring the marks and not the fibers.

### What it looks like on the papyrus

![The published sheet of PHerc0211 in two fits](pictures/prize-sheet.jpg)

*PHerc0211 near the middle of the section. At the upper right the published sheet passes twice, one turn apart. The fit with tracks counts about three turns there. The percentages cover all 35,093 points on this sheet in the section. The picture shows start 1 at 30,000 steps. The table averages two starts.*

![All 37 published sheets of PHerc0139 in two fits, in the color of how far each is counted wrong](pictures/all-sheets.jpg)

*PHerc0139, sheets w023 to w059, start 1 at 30,000 steps. Above is a view near slice 5664. Below are the median error and middle half of the errors on each sheet over the full section. The inner and outer groups are aligned separately. We corrected the [published numbering](TESTS.md#in-the-fit-on-pherc0139) before scoring.*

![Cross sections and fitted surfaces along the longest graded stretch of a fiber](pictures/along-a-fiber.jpg)

*PHercParis4, start 1 at 30,000 steps. From left to right the fits use tracks alone, tracks with the winding model and machine traces, default inputs at 16,500, and tracks with our strings. The longest continuous stretch by angle spans 1.2 turns. Each fit draws a surface through the middle of the stretch. Blue dots are within half a turn of the reference surface. The percentages can be reproduced using the median fitted turn at the middle five points as the reference. From left to right, the shares are 55%, 60%, 91% and 98%. On the [next longest stretch](pictures/along-the-second-fiber.jpg), 0.8 turns, they are 88%, 90%, 88% and 88%. “Whole fiber” in the pictures means the stretch shown. The table uses the best shift for each of 31 stretches on 19 fibers.*

[TESTS.md](TESTS.md) gives the full comparison and the tests that failed. Run `python evidence/check_tables.py` with NumPy to check the fit scores from the stored turns.

![Lengthwise cut through PHerc0332 with relative turn numbers shown in six colors](pictures/whole-scroll.jpg)

*PHerc0332, 73 mm, numbered in one run of 5.5 hours. Colors repeat every six turns. Gray shows where no number is drawn. We could check two traced sheets spanning about a third of the height. The main fits used only 576 slices, with numbers from the 22 mm run. No fit used the whole 73 mm.*

## Try it

Python 3.12, in this folder:

    pip install -r requirements.txt

**A few minutes,** the innermost turns of 2.5 mm of PHerc0139. It reads about 0.8 GB from the web and took 2 minutes and 22 seconds on an M1 Max:

    data=https://vesuvius-challenge-open-data.s3.amazonaws.com/PHerc0139
    python turn_numbers.py \
        $data/volumes/20260102150214-2.399um-0.2m-78keV-masked.zarr \
        $data/representations/predictions/surfaces/20260102150214-surface-20260203205514-surface-recto-2um-ps192-L0-th0.5.zarr \
        --center $data/representations/umbilicus/20260102150214-umbilicus-20260826112529.json \
        --z 3072 3328 --sense ACW --coarse --within 400 --keep --out first-try

It ends with

    35307 points, 86513 links
    numbers over 55 turns; 96.3% of the points hang together, 96.0% are good enough for the 1342 strings

That was on a Mac. On Linux it found 35304 points and 86512 links, and the last line was the same.

`look.py` draws what it found:

    python look.py first-try $data/volumes/20260102150214-2.399um-0.2m-78keV-masked.zarr \
        --z 3200 --out first-try.png

![The inner turns of PHerc0139, each sheet in the color of its turn](pictures/first-try.png)

*The colored lines show the numbered sheets in the largest connected piece. Colors repeat every six turns. The count changes where a sheet crosses the ray to the right of the center.*

**A whole section:**

    data=https://vesuvius-challenge-open-data.s3.amazonaws.com/PHerc0139
    python turn_numbers.py \
        $data/volumes/20260102150214-2.399um-0.2m-78keV-masked.zarr \
        $data/representations/predictions/surfaces/20260102150214-surface-20260203205514-surface-recto-2um-ps192-L0-th0.5.zarr \
        --center $data/representations/umbilicus/20260102150214-umbilicus-20260826112529.json \
        --z 3072 3648 --sense ACW --out numbers

**This takes hours** and reads more than 60 GB if the scan is not on the computer: about 1,100 cubes at level 2 and 3,900 at level 1, 10 to 15 seconds of a processor core each. With `--coarse` added, it took 96 minutes on an M1 Max with 8 workers and other work running. A run that was stopped goes on where it was.

- `--z FROM TO` gives the slices at the chosen level, with TO excluded. Use at least 256 slices. At 9.6 µm, 576 slices are about 5.5 mm. On PHerc0332 the numbers improved when we included more above and below the section. On PHercParis4 the change was small ([details](TESTS.md#a-third-scroll)).
- `--sense`: `spiral_outward_sense` of the spiral fit. `ACW` if z runs from the top of a right-handed scan to its bottom, `CW` if one of the two is the other way around.
- `--center`: a JSON file with `control_points`, each with `x`, `y` and `z` in voxels of level 0. `--center-level` says so if they are in another level's.
- `--level`: the level whose voxels are about 9 µm wide, if it is not 2. For a scan of 9.4 µm that is 0, together with `--coarse`.
- `--surface-level`: the level of the prediction with the same voxels, if its number is another. The m7 predictions of the 2.4 µm scans, for example, start at voxels of 9.6 µm: `--surface-level 0 --coarse`.
- `--coarse`: leaves out the finer level, which is most of the work. Outer sheets come out about as well, inner ones can be clearly worse ([how much](TESTS.md#the-quick-way-and-other-predictions)).
- `--within VOXELS`: only a box around the center line that reaches so far to each side, up to the next whole blocks. For a first try.
- `--tracks`: the `.vctracks` folder of the spiral fit, on the grid of the level. Tracks tie the numbers together over longer ways. No result here used them unless it says so.
- `--workers`: cubes solved at once, by default two fewer than the processor has cores. Each needs up to 3.2 GB of memory while it follows sheets over folds, the program itself up to 8 GB. More if the store has blocks of more than 256 slices.
- `--keep` keeps blocks of the scan and prediction at the main level. Without it overlapping cubes fetch the same blocks repeatedly.

One folder belongs to one scan and one prediction, and to one run at a time. If a store changes under the same address, take a new folder.

Tests, about a minute: `python -m unittest -v test_turn_numbers test_spacing`. Runs on macOS and Linux. The command for a whole section above, with `--z 3072 3328 --coarse`, took 19 minutes on Ubuntu 24.04 with 8 virtual processors. Of the 225,080 points that hang together there, 225,053 were also found on the Mac, and all but 18 of these have the same number up to one shift.

## Use them in the spiral fit

**Make a copy of your data set first.** On PHercParis4 the team's own `relative_windings.json` holds the marks that people placed, and ours takes its place.

Put our `relative_windings.json` into the copy, next to `umbilicus.json`, and set these in a file, which goes to the fitter as `FIT_SPIRAL_CONFIG_OVERRIDES="$(cat settings.json)"`:

    {
      "dense_grad_mag_factor": 0.1705,
      "input_use_pcl_relative": true,
      "pcl_unattached_pcl_min_point_spacing": 0,
      "track_exclusion_radius": 0,
      "sample_count_unattached_pcls_per_step": 16500,
      "loss_weight_unattached_pcl_radius": 20
    }

The fitter's usual settings drop points less than 16 voxels apart and exclude nearby tracks. For these dense strings we set both distances to zero. With the fitter's height scaling, 84 samples for 9,500 slices become about five for 576 slices. A setting of 16,500 gives about 1,000 samples per step. There are about 36,000 strings in this section of PHercParis4.

These overrides show how to enable the numbers. For another scroll take the factor from [`spacing.py`](#the-spacing-of-the-fit). **To repeat a table row use its [settings file](evidence/settings)**, which also specifies the other inputs and the slices. The example above shows the string settings for the comparison with tracks. For the 96% result use the file for the default inputs with turn numbers, which has a sample setting of 33,000 and a loss weight of 40.

`z_begin` and `z_end` of the fit are the slices of the numbers. Which way the scroll winds, the fitter reads from `spiral-scroll.json` in the data set (`z_direction_is_top_to_bottom`, `left_handed_coordinates`); its `spiral_outward_sense` must be the `--sense` that the numbers were made with.

[evidence/section.py](evidence/section.py) prepares PHercParis4, PHerc0139, PHerc0332 and PHerc0211. It prints one command per supported settings file, for start 1. PHerc1667 has [scores and settings](evidence) but no automatic data set builder. The fitter uses its own Python environment (3.14, `villa/spiral-fitting`).

Tried with `villa` of November 5, 2026 (d8f2247). On a Mac, [fit-on-a-mac](fit-on-a-mac) retries a leg if PyTorch reports a command buffer error.

### Check the fit afterward

    python evidence/check_fit.py villa/spiral-fitting DATASET relative_windings.json RUN/checkpoint_fitted.ckpt

Parts of a fit can slip by a whole turn. This checks the fit against the numbers without using marks. It runs in the fitter's Python environment. Give it both kinds of strings made for the fitted slices, even if the fit used only outward strings or no strings. It samples up to 1,500 strings of each kind. The shares below count **points** within half a turn of their string's median offset. Here are three fits on PHercParis4 at 3,000 steps.

| Fit | share of outward points that agree | share of points around the scroll that agree | offsets in 16 sectors |
|---|---|---|---|
| nothing added | .10 | .11 | up to 6 |
| turn numbers, strings outward alone, random start 2 | .96 | .63 | **7 to 12 lie one turn off** |
| turn numbers | .96 | .97 | less than .1 |

It also compares the lower with the higher slices of every sector, and prints a question mark where it has no points. **What it cannot say** is which side is wrong. The numbers can be wrong too, and a fault smaller than a sector can hide in the medians.

### The spacing of the fit

    python spacing.py relative_windings.json lasagna_inputs/las_008_grad_mag.ome.zarr

This adds up the spacing field between the ends of each outward string spanning at least eight turns. At least 60% of the samples must have values. Only the distance across slices counts. It prints the factor that makes the field agree with the strings. In one PHercParis4 run with tracks at 3,000 steps, start 1, .25 and .1705 both gave .64 on marks. They gave .81 and .79 on fibers. So there our choice of the factor did not hold back the fit without strings. We have no such pair at full length.

| Section | Current `dense_grad_mag_factor` estimate | Turns the field counts at .25 per turn counted by our strings |
|---|---|---|
| PHercParis4, 15168 to 15744 | .1706 | 1.47 |
| PHerc0139, 5376 to 5952 | .1830 | 1.37 |
| PHerc0332, 2858 to 3434 | .1592 | 1.57 |
| PHerc0211, 8384 to 8960 | .0897 | 2.79 |
| PHerc1667, 5056 to 5632 | .1801 | 1.39 |

The fits in the main table used earlier estimates. In row order the factors were .1705, .1829, .1576, .0896 and .1801. The [ready-made notes](ready-made) explain the change. The calculation uses the strings and the field. It requires no marks or fit.

## How it works

1. **Count.** The program solves overlapping cubes of 256 voxels. In each, the sheets are a stack of layers. `map3d.py` finds the whole stack at once, and nine rays through the cube each count the sheets they pass (`cubes.py`).
2. **Follow.** In every eighth slice, each predicted sheet is thinned to a line and cut where sheets touch. A line goes around folds, where no cube can count (`curves.py`).
3. **Bridge.** At a sharp fold the prediction has holes. From the end of a line the program walks on along the grain of the scan. Two lines are joined if the walks from both find each other (`grain.py`).
4. **Tie.** Neighboring sheets on a ray usually differ by one turn. Corresponding points on a sheet should agree after accounting for the angle around the center. The program joins these observations in a network (`network.py`, `sheets.py`).
5. **Weigh.** Adjacent rays can all miss the same layer. The program discounts repeated observations and uses the odds of a counting error to set the cost of a disagreement (`prices.py`).
6. **Solve.** Minimum cuts find the turn numbers with the lowest total cost for these observations.

`relative_windings.json` holds points in the largest connected piece whose links mostly agree. Outward strings have up to 64 points within one of 48 sectors. Where the occupied sectors allow it, we add as many strings around the scroll. Each visits one point per occupied sector. The code avoids gaps of half a turn or more. With outward strings alone, a shift of an entire sector can preserve the differences within its strings. On PHercParis4 we saw a discrepancy across sectors 7 through 12 of 16 ([details](TESTS.md#strings-that-go-around)).

## Beside other programs

We compared the numbers alone with four other programs using [the same nearest surface rule](TESTS.md#beside-other-programs) for all five. The rule differs from the one used for our own numbers elsewhere in TESTS.md. On PHercParis4 we scored .93 on the 286 marks against .90 for the next program. One scored a little higher on fibers. On PHerc0332 [VOLUTA](https://github.com/AndreasHad04/voluta-paris4) and [scrollturns](https://github.com/NikhilGogu/scrollturns) scored .92 and .90 against .82 on the two traced sheets over their full length. The comparison concerns the numbers before fitting.

- The program counts stacks of layers at once and follows sheets around folds and across gaps using surface masks.
- The [evidence](evidence) gives the fitted turns at the marks, fibers and sheet points. It does not contain the scores of the other programs point by point.

## Limits

- The prediction must be a mask: every value above 0 counts as papyrus. A map of probabilities needs a threshold first.
- The scan and the prediction must have the same voxels at the levels that are used.
- **Scope of the fits.** Each covers 576 slices. None uses verified patches. Only PHercParis4 was tested with the team's machine traces and winding model. Both sides of each main comparison used the same spacing factor estimated from our numbers. We also tried .25 in one short control on PHercParis4.
- **Inputs differ.** On PHercParis4 and PHerc0139 the program used the scan and surface prediction down to 4.8 µm. On the other three we used `--coarse`. On PHerc0332 the numbers came from a taller run. On PHerc1667 we took the center line from the published sheet and made a prediction with a model trained in part on that scroll.
- **What has seen what.** The weights in `prices.json` were learned from the published sheets of PHerc0139, slices 3072 to 3648. The four for lines were then scaled by one factor, chosen on slices 8448 to 9024 of PHercParis4. The team's winding model was trained on both scrolls, and the surface predictions may have been.
- It depends on the place. On that other section of PHercParis4 the program has .98 of the marks and .72 of the fibers, where known, and .91 and .63 of all points. Its last 64 slices were numbered with part of the scan missing.
- Our strings give relative counts. Our check without a shift covers 48 marks on one line of PHercParis4. Agreement there does not establish the count from the center elsewhere.
- The total count from the core to the outside of PHercParis4 remains uncertain. On two sections the five programs differ by up to 13 turns. The two longest of the 34 relative strings span 50 and 41 turns. The rest span at most 11. The separate line of 48 marks spans 47 turns.
- Along damaged places almost nothing ties the two sides together. There the numbers can be off by one whole turn over a large area.
- Where the prediction shows no sheet, there is no number. Smaller pieces of the network are in `numbers.npz` only.
- `firm` warns of places where little is known. It does not find statements that are wrong together, as at a sharp fold that is joined one turn off.

## License

The code and our numbers are under the [MIT license](LICENSE). The scans, the published sheets, the marks and the traced fibers belong to the open data of the Vesuvius Challenge, which has terms of its own. `evidence/points.npz` holds places from them.
