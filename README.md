# Gyre

*Turning and turning in the widening gyre* (W. B. Yeats)

Gyre counts the turns between points on the papyrus of a scanned scroll. It writes them to `relative_windings.json` for the team's spiral fit, and nobody has to place the points by hand. Gyre can also build surfaces from them, one tifxyz folder per turn. It needs the 8-bit scan, a surface mask, the center line and the winding direction, and it runs on the CPU.

**In the spiral fit.** On one 5.5 mm section of PHercParis4 we checked the fit against 286 marks placed by hand. With the team's default inputs the fit got 71% right without our counts and **96% with them**, at the same settings. With half the samples and the fitter's own weight and point spacing, still without our counts, it got 82%. Each number is the mean of three starts at 30,000 steps. We allowed one shift for each of the 34 strings of marks. This addresses the team's [open problem](https://scrollprize.org/2026_open_problems) of automating relative winding annotations.

**On the scrolls of the Grand Prize.** On December 30 we ran the fit on one section of seven scrolls we had not fitted before, with one start each and a second one on two of them. The test lines join small patches of traced sheets that are not ours. A line is right if the fit has as many turns between its ends as there are layers. With our counts the fit got more right than the best of three fits without them on **six of the seven** scrolls and less on one. Averaged over the scrolls it is **73% against 46%**, and the straight distance alone, which counts nothing, gets 76%. Over all 453,745 lines together it is 80% with our counts, 38% without and 73% for the distance. Two scrolls have 70% of these lines. On the other five together it is 60%, 44% and 73%.

Across four or more layers our fits average 45%, the best fits without our counts 11% and the distance 48%. After the scores we split the scrolls by an earlier test of our counts alone on the same lines. On the three that passed it, our fits average 87% of the long lines, on the other four 14%. [Every scroll and the rules](TESTS.md#seven-more-scrolls-of-the-grand-prize-in-the-fit)

**As surfaces, a first step.** One run over 82 mm of PHerc1667 made 884 cm² in 38 turns, 837 cm² of it connected. We held out one section until the program was frozen. There 68.7% of the published papyrus had our surface in the right place. On a second scroll, PHerc0332, it was 62% of each of two traced sheets. We had asked for 80%, so both tests failed. At twelve places of PHerc1667 drawn by lot, a public ink model finds 70% of the published ink on our surface. [Pictures and grades](#surfaces-from-the-counts)

**On a page that people have read.** PHerc0211 is a scroll of the Grand Prize, and one page of it was published in November. We ran Gyre on a section through that page, 5.4 mm high, without a spiral fit and without correcting anything by hand. At 90% of the points of the published sheet there, our surface lies within 4 voxels (37 µm) on the right turn, after one shift by whole turns. The ink on it looks like this:

![The ink of a strip of PHerc0211 as published, read again on the published sheet, and read on Gyre's sheet](pictures/page.jpg)

*56 by 5.4 mm. The public ink model reader-v3 made all three maps. The author of the page refined the middle sheet by hand. Nobody corrected the lower one. Both are laid onto the published page. Dark blue means no reading: the sheet does not pass within 8 voxels on the right turn, or its picture ends there. On the whole strip the middle map correlates .88 with the published one and the lower map .84. We picked this strip because people had already read part of the page, and we read nothing new. We graded five sheets of ours there and made this one last, because anyone can make it. The one that decided our test correlates .83 and has 94% of the points within 4 voxels. [How it was made and graded](TESTS.md#the-page-of-pherc0211)*

**Start here:** [Try the ready-made counts](ready-made) · [Run it yourself](#try-it) · [Use the counts in a fit](#use-them-in-the-spiral-fit) · [Download the surfaces](https://github.com/conjfrnk/gyre/releases) · [All tests, with the ones that failed](TESTS.md)

The [ready-made counts](ready-made) cover five sections and all 73 mm of PHerc0332. Those of the [seven Grand Prize sections](https://github.com/conjfrnk/gyre/releases/tag/prize-scrolls) are a download. `python evidence/check_tables.py` checks our fit scores with NumPy alone, without a scan, and so does `check_prize_scrolls.py` in [evidence/prize-scrolls](evidence/prize-scrolls). The counts for 82 mm of PHerc1667 are with the [surfaces](https://github.com/conjfrnk/gyre/releases).

## What the counts do for the spiral fit

![Turns that four fits count along two strings of marks](pictures/long-strings.png)

*PHercParis4, start 1 at 30,000 steps. Gray shows the counts people made on the two longest strings of marks. They counted 50 and 41 turns. “Nothing added” means tracks alone, which gave 57 and 46. “Turn numbers” means tracks with our strings, which gave 50 and 41. “More fibers” means the default inputs with more samples from the same machine traces. The [other inputs table](TESTS.md#other-inputs-on-phercparis4) includes the default inputs with our strings.*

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
| PHerc0211, a scroll of the 2027 Grand Prize | one published sheet near the center | .55 | **.96** | .47 | **.96** |
| PHerc1667 | 887,192 points across about 30½ turns of one sheet | .25 | **.91** | .56 | **.91** |

This table averages three starts at 3,000 steps. At 30,000 steps it averages three on PHercParis4 and two on the other scrolls. [Every start](TESTS.md#the-fits-one-by-one) is listed. On PHerc0332 we took the numbers from a 22 mm run. On PHerc1667 the center line came from the published sheet itself. The public page of the surface model m7 names no training scrolls, so read these scores as if it had seen this one.

### On seven more scrolls of the Grand Prize

![Share of the lines that are right on seven scrolls](pictures/prize-fits.png)

*One section of 576 slices each, 3,000 steps, start 1. A line runs between two traced patches of [ATLAS-15k](https://huggingface.co/datasets/Qualzz20/ATLAS-15k). We counted the layers between them in the same surface prediction that our program reads. All lines of a pair of patches get the count that at least 80% of them show. A line is right if the fit has that number of turns to within half a turn.*

Every scroll we fitted is here. Before the first of these fits was graded we added to the rules three times. One of these changes let in three of the six scrolls that gained. [The table, the changes and what the lines cannot show](TESTS.md#seven-more-scrolls-of-the-grand-prize-in-the-fit)

### What it looks like on the papyrus

![The published sheet of PHerc0211 in two fits](pictures/prize-sheet.jpg)

*PHerc0211 near the middle of the section. At the upper right the published sheet passes twice, one turn apart. The fit with tracks counts about three turns there. The percentages cover all 35,093 points on this sheet in the section. The picture shows start 1 at 30,000 steps. The table averages two starts.*

![All 37 published sheets of PHerc0139 in two fits, in the color of how far each is counted wrong](pictures/all-sheets.jpg)

*PHerc0139, sheets w023 to w059, start 1 at 30,000 steps. Above is a view near slice 5664. Below are the median error and middle half of the errors on each sheet over the full section. The inner and outer groups are aligned separately. We corrected the [published numbering](TESTS.md#in-the-fit-on-pherc0139) before scoring.*

[TESTS.md](TESTS.md) gives the full comparison and the tests that failed. Run `python evidence/check_tables.py` with NumPy to check the fit scores from the stored turns.

![Lengthwise cut through PHerc0332 with relative turn numbers shown in six colors](pictures/whole-scroll.jpg)

*PHerc0332, 73 mm, numbered in one run of 5.5 hours. Colors repeat every six turns. Gray shows where no number is drawn. We could check two traced sheets spanning about a third of the height. The main fits used only 576 slices, with numbers from the 22 mm run. No fit used the whole 73 mm.*

## Surfaces from the counts

![PHerc1667 as Gyre lays it flat](pictures/unrolled.jpg)

*PHerc1667, slices 512 to 9088 at 9.6 µm, 82 mm of the scroll in one run. The strip is about 1.7 m long and cut into five rows, with the outermost turn at the upper left. It shows one layer of the scan on our surface. Dark blue is where we have no sheet. Either the scroll has no papyrus left there, or we missed it or cut it.*

`surfaces.py` builds one surface per turn from the counts. VC3D's converter reads the files. Nobody corrects a sheet by hand.

**How close is it to the published sheet?** Before the first grade we asked for this: at least 80% of the published papyrus has our surface within 4 voxels (38 µm, about half a sheet's thickness) on the right turn. We built the program on two sections. We held out the third until the program was frozen, and graded it once. **There it did not pass.**

| Slices of PHerc1667, 5.5 mm each | Published papyrus with our surface within 4 voxels, right turn | The same without any fault | 2 mm windows nearly whole | Our area that is right, where it can be checked | Crossings found |
|---|---|---|---|---|---|
| **7040 to 7616, held out, graded once** | **.687** | .680 | .216 | .853 | 0 |
| 5056 to 5632, used to build it | .835 | .829 | .310 | .933 | 0 |
| 3648 to 4224, used to build it | .902 | .897 | .453 | .958 | 0 |

- **The first row is the one to trust.** We chose our settings on the other two. The largest piece in the held-out section that is right everywhere measures 2.2 cm².
- **The inner turns hold up, the outer ones do not.** In the held-out section the 17 inner turns of the published sheet have 91% of their papyrus covered. The turns outside of them have 48%, and the last three almost nothing. We split it this way after the grade.
- **A second scroll failed, too.** We ran the frozen program once over 73 mm of PHerc0332 and asked the same of it on each of two sheets that people traced there. It had 62% of both, and no window was nearly whole. Most of the rest is missing, and little of it is on a wrong turn ([details](TESTS.md#a-second-scroll)).
- **What the grades cannot see.** We allow one shift by whole turns per section, and one per traced sheet on PHerc0332, so nobody has tested the absolute turn numbers. The shift came out the same in all three sections of PHerc1667, which span 38 mm. 8 to 10% of our area in these sections lies further in than the published sheet goes, and nobody can check it.
- **What it was given.** The public page of the surface model m7 names no training scrolls, so read the grades as if it had seen PHerc1667. An AI model read the center line off plain slices at 33 heights, none of them in the held-out section.

[What is cut, what the files hold and what can go wrong](SURFACES.md) · [How it was graded, and how to check it](TESTS.md#the-surfaces-of-pherc1667)

### Is the ink still there?

![Ink at twelve places drawn by lot, on the published sheet and on our surface](pictures/ink.jpg)

*Twelve places on PHerc1667, drawn by lot where the published map shows ink, outside of the three sections above. Each panel is 4.4 mm wide. Left the published sheet, right our surface. The same public ink model read both. Dark blue is a hole. At place 11 the model did not repeat the published map well enough. We left the place in.*

Of the ink that the model finds on the published sheet, it finds **70% on our surface**. Single places have 2 to 92%. Drawing twelve of these places at random, with repeats, gives 58 to 80% nine times out of ten. The published sheet itself, read twice, gives 86%. This scroll has been read before and the model may know these places. So this tests our surface, not the reading of a new scroll ([details](TESTS.md#ink-on-the-surfaces)).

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
    All of it is written. The marks firm come last, in hours at worst; to stop here loses only them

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
- `--workers`: cubes solved at once, by default two fewer than the processor has cores. Plan about 3 GB of memory for each and 8 GB for the program itself, and more if the store has blocks of more than 256 slices.
- `--no-firm` ends when the numbers are written, without the marks `firm` ([what they are](#limits)). On one section of 2,100 cubes the numbers took 5 minutes after the cubes, and the marks were not done after 3 hours.
- `--keep` keeps blocks of the scan and prediction at the main level. Without it overlapping cubes fetch the same blocks repeatedly.

One folder belongs to one scan and one prediction, and to one run at a time. If a store changes under the same address, take a new folder.

Tests, about two minutes: `python -m unittest -v test_turn_numbers test_spacing test_part test_surfaces`. Runs on macOS and Linux. The command for a whole section above, with `--z 3072 3328 --coarse`, took 19 minutes on Ubuntu 24.04 with 8 virtual processors. Of the 225,080 points that hang together there, 225,053 were also found on the Mac, and all but 18 of these have the same number up to one shift.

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

Tried with `villa` of November 5, 2026 (d8f2247), the tracks with that of December 21 (adbc99a). On a Mac, [fit-on-a-mac](fit-on-a-mac) retries a leg if PyTorch reports a command buffer error.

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

This adds up the spacing field between the ends of each outward string spanning at least eight turns. At least 60% of the samples must have values. Only the distance across slices counts. It prints the factor that makes the field agree with the strings. In one PHercParis4 run with tracks at 3,000 steps, start 1, .25 and .1705 both gave .64 on marks. They gave .81 and .79 on fibers. So there our choice of the factor did not hold back the fit without strings. On PHerc0211 a Mac gave .55 with .25 and .56 with .17, once each. The card had given .59, .59 and .47 with our factor. We have no such pair at full length.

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

We compared the numbers alone with four other programs using [the same nearest surface rule](TESTS.md#beside-other-programs) for all five. For ours it looks up all that a run writes, the followed lines too. The rule differs from the one used for our own numbers elsewhere in TESTS.md. On PHercParis4 we scored .93 on the 286 marks against .90 for the next program. One scored a little higher on fibers. On PHerc0332 [VOLUTA](https://github.com/AndreasHad04/voluta-paris4) and [scrollturns](https://github.com/NikhilGogu/scrollturns) scored .94 and .92 on the two traced sheets over their full length, [sheetwalk](https://github.com/musicowololo-source/sheetwalk) .86 and ours .83. The comparison concerns the numbers before fitting.

- The program counts stacks of layers at once and follows sheets around folds and across gaps using surface masks.
- The [evidence](evidence) gives the fitted turns at the marks, fibers and sheet points. It does not contain the scores of the other programs point by point.

## Limits

- The prediction must be a mask: every value above 0 counts as papyrus. A map of probabilities needs a threshold first.
- The scan and the prediction must have the same voxels at the levels that are used.
- **Scope of the fits.** Each covers 576 slices. None uses verified patches. Only PHercParis4 was tested with the team's machine traces and winding model. In the table of five scrolls both sides used the same spacing factor, estimated from our numbers. Without our strings we also tried the fitter's own .25 on PHercParis4 and .25 and .17 on PHerc0211, once each in short fits. They came no closer to the fits with our strings. On the seven scrolls of December 30 every scroll had all three factors.
- **The scrolls of December 30** had one start for each fit and 3,000 steps. On PHerc1447 and PHerc0358 we repeated two fits with a second start, and the scores moved by .012 at most. The test lines are short, and the straight distance alone gets more of them right on average than our fits. On four of the seven the fit is not good yet, with or without our strings. By themselves our counts failed our test on six of eleven Grand Prize scrolls ([table](TESTS.md#the-other-scrolls-of-the-grand-prize)).
- **Inputs differ** in the table of five scrolls. On PHercParis4 and PHerc0139 the program used the scan and surface prediction down to 4.8 µm. On the other three we used `--coarse`. On PHerc0332 the numbers came from a taller run. For the fit on PHerc1667 we took the center line from the published sheet and made the prediction ourselves with m7, which may have seen that scroll.
- **What has seen what.** The weights in `prices.json` were learned from the published sheets of PHerc0139, slices 3072 to 3648. The four for lines were then scaled by one factor, chosen on slices 8448 to 9024 of PHercParis4. The team's winding model was trained on both scrolls. We do not know whether the model behind the surface predictions was.
- It depends on the place. On that other section of PHercParis4 the program has .98 of the marks and .72 of the fibers, where known, and .91 and .63 of all points. Its last 64 slices were numbered with part of the scan missing.
- Our strings give relative counts. Our check without a shift covers 48 marks on one line of PHercParis4. Agreement there does not establish the count from the center elsewhere.
- The total count from the core to the outside of PHercParis4 remains uncertain. On two sections the five programs differ by up to 14 turns. The two longest of the 34 relative strings span 50 and 41 turns. The rest span at most 11. The separate line of 48 marks spans 47 turns.
- Along damaged places almost nothing ties the two sides together. There the numbers can be off by one whole turn over a large area.
- On the outer turns of PHerc1667 our count drifts. Most wrong numbers there are one turn too low, and some are two or three too low ([how much](TESTS.md#the-surfaces-of-pherc1667)).
- Where the prediction shows no sheet, there is no number. Smaller pieces of the network are in `numbers.npz` only.
- `firm` warns of places where little is known. It does not find statements that are wrong together, as at a sharp fold that is joined one turn off. It is worked out last and can take hours on a large section. The numbers are written before it, so you can stop there, or leave it out with `--no-firm`.

## License

The code and our numbers are under the [MIT license](LICENSE). The scans, the published sheets, the marks and the traced fibers belong to the open data of the Vesuvius Challenge, which has terms of its own. `evidence/points.npz` holds places from them.
