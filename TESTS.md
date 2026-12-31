# How it was tested

We chose test sections before numbering them. These are our notes on when we set the rules and [what changed after we saw scores](evidence/README.md#when-the-rules-were-written). On December 28 we changed how the numbers go into strings after seeing results on PHercParis4. We also changed some scoring rules and added comparisons. The tests below include failures.

**How we score a fit** on the first five scrolls. We align the fitted counts to the reference points. A point is right if its error is less than half a turn after the shift. We choose the shift that gets the most right within each group below. Missing numbers count as wrong unless the table says “where known.”

- *Published sheets of PHerc0139.* We score 37 sheets, with a shift for all 25 outer sheets (w035 to w059) and another for all 12 inner sheets (w023 to w034). We try shifts in steps of .05 turns. Every sheet counts equally within its group.
- *Marks on PHercParis4.* There are 286 marks on 34 strings in the team’s `relative_windings.json`. Consecutive marks differ by one turn, for 252 steps in all. Each string gets its own shift. The longest spans 50 turns.
- *New marks on PHercParis4.* The 48 marks in `abs_winding.json` lie on one line on slice 15694. They count turns 16 to 63 from the center. Before grading these fits, we chose one shift for the whole line. We already knew that our numbers agreed with 27 of the 29 marks with a numbered place within 12 voxels. We checked the unshifted count separately. After seeing 48 of 48 in start 1 with the default inputs and our strings at 30,000 steps, we required at least .90 without a shift in every start. Starts 2 and 3 also got 48 of 48. Tracks with both kinds of strings got 48 after a shift and none without it in all three long starts. The matched control without our strings got 19 after a shift and none without it, in each of its three starts.
- *Traced and published sheets.* PHerc0332 has two traced sheets, each with its own shift. We average their scores. PHerc0211 has one sheet here. On PHerc1667 all 887,192 graded points of the published sheet share one shift, with equal weight per point.
- *Fibers* on PHercParis4: 31 stretches of 19 fibers that people traced around the scroll (`eval_fibers`), between a quarter turn and 1.2 turns long, 8,168 points. One shift for each stretch. A round spiral with the spacing that suits the marks best has .14.

**Which fits.** This is about the first five scrolls. [Seven more](#seven-more-scrolls-of-the-grand-prize-in-the-fit) have their own section. The main tables use 576 slices and no verified patches. We ran 90 fits of 3,000 steps with a learning rate of .00015 and 37 of 30,000 steps using the fitter's learning rate. All 127 ran on one rented card. Only PHercParis4 has a shell file. All the card fits there use the shell loss. Where we set the winding pair counts we used 48,000 each for relative and density pairs, except for two checks at 128,000 each. The default input rows leave both counts to the fitter. With tracks and the winding model at 3,000 steps, start 1, the marks scored .65 at 48,000 and .67 at 128,000.

**What the fibers cannot see.** A fiber tests whether a fit stays on one turn along a sheet. It cannot tell how many turns lie between sheets. At 30,000 steps on PHercParis4, start 1, the fit with tracks scored .82 on fibers. Multiplying its radial counts by .6 raised the score to .96. Read the fiber scores alongside the marks.

**Which version.** This is the third version. We settled how it computes numbers before numbering this section of PHercParis4. We changed how it writes the numbers into strings once after that. The first two versions used the fit's tracks for numbering. The current runs used no tracks for numbering. The fits themselves use tracks where listed.

## The surfaces of PHerc1667

**What we asked for.** Before the first grade we wrote down three things for slices 5056 to 5632 and 3648 to 4224. By area, at least 80% of the papyrus of the published sheet has our surface within 4 voxels on the right turn. At least 15% of the windows of 2 mm are nearly whole. One connected piece of 1 cm² has no crossing, and VC3D's converter reads the files. The grader also asks for 80% without any fault, which means no fold, no crossing, no doubled layer and no stretched cell there, and for the same side on every turn that it can judge. It could not judge the 6 or 7 innermost turns of each section.

A window counts as nearly whole if no more than a tenth of its papyrus fails. A place fails if our surface is missing, is met twice, lies more than 2 voxels away, leans by more than 20 degrees, jumps, or is stretched or squeezed by more than 15%.

**What we changed after seeing early grades.** A turn that is missing altogether is listed now and no longer fails the files. The old rule would have failed one of our earlier long runs. We also changed how the grader checks the grid and the side that a file shows. The shares of papyrus and the windows are measured as before.

**The held-out section.** Slices 7040 to 7616 stayed closed. We froze the program and the grader on December 29 at 12:01 pm. Then we made all surfaces in one run and graded this section once. **It failed both 80% marks.**

| | 7040 to 7616, held out | 5056 to 5632 | 3648 to 4224 |
|---|---|---|---|
| within 1 voxel, right turn | .373 | .488 | .567 |
| within 2 voxels | .563 | .717 | .809 |
| **within 4 voxels, asked .80** | **.687** | **.835** | **.902** |
| within 8 voxels | .742 | .868 | .922 |
| **within 4 voxels without any fault, asked .80** | **.680** | **.829** | **.897** |
| **windows of 2 mm nearly whole, asked .15** | **.216** | **.310** | **.453** |
| windows of 2 mm whole | .037 | .047 | .092 |
| largest piece that is right everywhere | 2.2 cm² | 2.8 cm² | 2.9 cm² |
| largest piece without any fault, asked 1 cm² | 3.2 cm² | 3.4 cm² | 3.1 cm² |
| crossings found | 0 | 0 | 0 |
| our area in these slices | 69.6 cm² | 69.6 cm² | 56.5 cm² |
| of it on another turn | 2.4 cm² | 0.7 cm² | 0.3 cm² |
| of it with no published papyrus within 16 voxels | 0.9 cm² | 0.5 cm² | 0.4 cm² |
| of it further in than the published sheet goes | 5.6 cm² | 6.0 cm² | 5.8 cm² |
| right, of our area that can be checked | .853 | .933 | .958 |
| all that was asked | **not passed** | passed | passed |

We measure along the direction across the published sheet, on its papyrus only. 28%, 31% and 41% of the published sheet runs through air in these sections, in the order of the table, and is not graded. A hole of ours on papyrus counts as missed.

**Check it yourself.** Download the surfaces and run this with NumPy, SciPy and Pillow. It takes ten seconds and needs no scan:

    python evidence/check_surfaces.py PHerc1667

It has 100,000 random places on the published papyrus of each section and gives .686, .835 and .903, in the order of the table. It is for PHerc1667 at level 2 only and does not notice another scroll. It trusts the turn numbers in the files. Faults, crossings and windows are not in this short program.

- **Two graders.** Another AI model wrote a second grader from the rule alone, without seeing the first one. On earlier files, which the same program made of the two open sections alone, it gave .829 and .899. Ours gave .824 and .894.
- **Planted faults.** In one of those earlier files we copied one turn over the next, moved one halfway to its neighbor and numbered all turns from the 18th outward one too high. The grader failed all three. When every number of a section is one too high it sees nothing, because one shift is free.
- **Where two turns lie closer than 8 voxels,** the middle between them is within 4 voxels of both. This grader cannot tell them apart there.
- **Coverage alone is easy to reach with bad surfaces.** Our older sheets of the two open sections, pulled onto the papyrus but not cut, had 88% and 92% within 4 voxels. They crossed themselves in 241 and 144 places.
- **It fell short on the held-out section.** We had written down a forecast, .80 give or take .07. For 23% of the papyrus there we have no surface on the right turn within 16 voxels.
- **Where the held-out section loses its papyrus.** We looked after the grade. On 14% of the published papyrus the predicted papyrus is missing or its middle lies more than 4 voxels away. 3.5% has no numbered line there. 8% has the number of another turn, nearly all of it on the outer turns. On 6% the number is right, but our surface is missing or too far away. If all of the 8% were won back and nothing else changed, the share would be .77.
- **Our count drifts on the way outward.** Where the published papyrus has a number of ours, it is right on 98 to 100% of the 17 inner turns in all three sections, on 86 to 97% of the next seven and on 65 to 84% of the three after them. Beyond that it is right on 33 and 40% in two sections, and the third does not reach that far. From turn 25 on, 90 to 99% of the wrong ones are too low, most of them by one turn.
- **A fault we know of.** In each section `surfaces.py` cuts 12 to 33% out of one inner turn, because two layers carry the same number there. That is as much as a strip .5 to 1.2 cm wide over the whole height, and most of it hangs together. We found it after the freeze and left the program as it was graded.
- **How good is the prediction?** After the grades we took the predicted papyrus next to the published sheet at every place. A surface through its middle would have .844 on the held-out section, and .907 and .937 on the two others.

### A second scroll

We ran the frozen program once over slices 704 to 8320 of PHerc0332, 73 mm. We tuned nothing there, but we had graded our turn numbers on this scroll before. It made 1,058 cm² in 55 turns, 937 cm² of it connected. We committed the rule a few minutes after the run had begun, before any file was written or graded. It asks the same of each of the two sheets that people traced in this scroll. **Both failed.**

| Asked | sheet 20240618142020 | sheet 20240716140050 |
|---|---|---|
| 80% within 4 voxels on the right turn | .622 | .623 |
| 80% of it without any fault | .622 | .623 |
| 15% of the windows nearly whole | .000 | .000 |
| a piece of 1 cm² without any fault | 9.9 cm² | 9.8 cm² |
| VC3D's converter reads the files, and no turn that could be checked shows the wrong side | yes | yes |
| within 2 voxels | .420 | .432 |
| within 8 voxels | .723 | .709 |
| our area on another turn | 1.2 cm² | .7 cm² |
| crossings found | 0 | 0 |

- **Mostly it is missing.** On .139 and .125 of the traced sheets our surface of the right turn is 4 to 16 voxels away. On .030 and .018 another turn lies within 4 voxels. .209 and .233 have neither.
- **What was lost where.** On .172 and .143 of the sheets the predicted papyrus is missing or its middle lies more than 4 voxels away. .078 and .064 have a wrong number. On .103 and .144 the number is right and `surfaces.py` cut the sheet, mostly where two layers carry the same number.
- **How good is the prediction?** A surface through the middle of the predicted papyrus next to the traced sheets would have .813 and .846, and no window nearly whole. We measured that after the grade. The sheets were traced in an older scan and moved into this one, so a part of the distance may be theirs.
- **Most of our surface was not graded.** The two sheets cover a third of the height and go around the scroll about three times each. Each has a shift of its own, so nobody would notice a wrong count between them.

### Ink on the surfaces

We took the places of PHerc1667 where the published ink map shows ink on 5 to 30% of a square of 5 mm, outside of the three sections above. We cut them into twelve groups along the sheet and drew one square from each by lot. The rule and a forecast of .72 were written down before. The public model `ink_canonical_2um` read the published sheet and our surface in the 2.4 µm scan. Published ink here means what this model finds on the published sheet. Measured against the published map itself, our surface has .72. Ink over a hole of ours counts as lost. We read squares of 5 mm and left out the outer .3 mm.

| | Share | 90% range, from drawing the places again |
|---|---|---|
| **Published ink that our surface has, too** | **.70** | .58 to .80 |
| Ink on our surface that the published sheet has, too | .79 | .73 to .85 |
| The published sheet read twice, both ways | .86, .84 | .82 to .91, .79 to .89 |
| Our surface, moved by 1 mm | .25 | |

- **Where the rest is.** .10 of the ink lies where we have no sheet, and .02 where our sheet is too far away. At .18 our sheet is there and the model says less. Reading the published sheet twice loses .14 already.
- **Bad places stay in the number.** Places 5, 11 and 12 have .02, .39 and .32. At place 11 our own reading of the published sheet agrees less with the published map than we had asked for (.790 for .80). Without it the shares are .74 and .81.
- **What it does not show.** Twelve places are few. They lie on six of the 19 published files, and only place 11 lies beyond the held-out section, at slices 7,751 to 8,327. The model made the published map and may know these places. So this tests our surface, not the reading of a new scroll.

The twelve places are [on the main page](README.md#is-the-ink-still-there).

### The page of PHerc0211

In November 2026 a page of PHerc0211 was published that people have read in part. Its author unrolled it with a spiral fit and refined it by hand. Slices 8384 to 8960 cut a strip out of it, 56 mm long, 5.4 mm high, 3.1 cm². It holds 43% of the ink in the published map of this page (above 128 of 255): most of one line and the upper part of the next. We ran Gyre on this section and asked how well our sheet carries the published ink.

**How the sheet was made.** Two commands with the public files, nothing else. The scan is 9.362 µm. The center line is the one that the team published.

    data=https://vesuvius-challenge-open-data.s3.amazonaws.com/PHerc0211
    name=20250821151803
    python turn_numbers.py $data/volumes/$name-9.362um-1.2m-113keV-masked.zarr \
        $data/representations/predictions/surfaces/$name-surface-20260413222639-surface-m7-L0-th0.2.zarr \
        --center umbilicus.json --z 8384 8960 --level 0 --coarse --sense ACW --no-firm --out numbers
    python surfaces.py numbers PREDICTION.zarr \
        --center umbilicus.json --z 8384 8960 --sense ACW --um 9.362 --level 0 --out surfaces

`umbilicus.json` is `representations/umbilicus/20250821151803-umbilicus-20260808112626.json`, and `PREDICTION.zarr` a copy of the prediction on your computer. With the scan and the prediction on the disk, the counts take about half an hour on an M1 Max. They are the ones in [ready-made](ready-made). The surfaces took under four minutes. They have 67 turns and 148 cm². For our run we took the solved cubes and the followed lines of December 28, in a sandbox that could not open the published page. Made again on December 31, the lines gave the same counts, byte for byte, and 70 cubes drawn by lot came out the same.

**This is the last of five sheets of ours.** We had set the test for a spiral fit with our counts, pulled onto the predicted papyrus. It has .94 of the points within 4 voxels and a correlation of .83 on the whole strip. The same fit before the pull has .79 and .66, a fit without our counts .71 and .73, and an older version of this program .90 and .80. When we knew these four, we ran the public programs as they are, once. We show that sheet because anyone can make it. Its correlation is the highest of the five, but on a strip this small .01 or .02 more says nothing.

**The grade.** We cut the scan along the published sheet and along ours, and the public model [reader-v3](https://huggingface.co/domenicor046/reader-v3) read both. The published map comes from the same model. So this compares sheets, not readings. The list of what reader-v3 was trained on does not name this scroll. Where a sheet does not pass, we count the middle value of its own map, which is blank papyrus. On ours that is 5.8% of the strip.

| Slices 8384 to 8960 | The published sheet, read again | **Gyre's sheet** |
|---|---|---|
| Our surface within 4 voxels (37 µm) on the right turn | | **.90** |
| Correlation with the published ink map, on the whole strip | .88 | **.84** |
| The same where the sheet is there | .88 | **.87** |
| The same with the layers of the scan in the wrong order | .03 | .06 |
| Published ink that stands above blank papyrus | .97 | .91 |
| Published ink above one half, the same limit for both | .69 | .63 |

`python evidence/page-of-PHerc0211/check_page.py` works these numbers out again from the stored values, with NumPy alone. The programs that cut the scan along a sheet, run the model and lay the readings onto the page are not in this repository. “Above blank papyrus” means above the level that 5% of the blank papyrus passes. That is a mild test: 24% of the papyrus that the published map does not count as ink passes it on our sheet, too, and 27% on the published one. So the last row stands beside it.

- **What we took from the page.** The section, because the page lies there, and the winding direction, which the flags in the public catalog give as well. After the sheet was made, the published points gave us the one shift by whole turns that fits best, the same for the whole strip, and its two ends, where we kept up to 128 voxels more. We compared the readings along lines across the published sheet.
- **Holes.** We bridged them by straight lines before the model read the picture, so a bridge can change what it says close by. Only our own surface can match. In both rows on the share of the ink, ink over a hole of ours counts as lost.
- **What the counts add here is not shown.** The fit without our counts is one turn off across most of 12 mm of the strip. That is one slip on one strip. It also had another spacing factor than our fit and was pulled onto the papyrus in another way.
- **What it does not show.** The strip is one and a half turns near the center, where counting is easiest. Further out no page is published, only a few small traced patches near this one, and we have not graded against them. On the held-out section of PHerc1667 and on PHerc0332 our surfaces failed, and at the twelve places above 70% of the ink was there. We read no new text.

## Other inputs on PHercParis4

**Counting from the center.** The 48 marks lie on one line on slice 15694 of PHercParis4, from turn 16 to 63. At 30,000 steps, tracks alone got 16 right after one shift and 2 without it in each start. Tracks with our strings got 48 and 0. With the default inputs and our strings, all three fits got all 48 right without a shift. With the same inputs and settings but without our strings, each of the three got 19 after one shift and none without it. In separate runs of 3,000 steps with the default inputs and our strings the median count was about three turns low.

**Two strings of marks account for most of the difference.** They hold 93 of the 286 marks. Over the three starts at 30,000 steps, the default inputs with our strings got 212 more marks right than the same fits without them. Of those, 158 came from these two strings. For tracks in start 1, the counts without and with our strings were 28 and 89 of 93 on these strings and 151 and 177 of 193 on the other 32.

**Do extra points alone help the fit with tracks?** At 3,000 steps on PHercParis4, start 1, tracks alone scored .64. With our points and strings, the fit scored .62 when tracks supplied the labels and .95 when our program supplied them.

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

**Why two kinds of strings?** Strings that go outward tell the fit how far apart the layers are. Strings around the scroll tie one side to the other. We added them after seeing a slip here. With tracks at 30,000 steps, start 1, the fit scored .66 on fiber points with outward strings alone and .86 with both kinds. The marks stayed at .93. [What changed](#strings-that-go-around)

**Does a stronger weight for the spacing do the same?** [turncount](https://github.com/YKZidan/turncount) proposes to raise the fitter's `loss_weight_dense_spacing` from 12, and [PatchTies](https://github.com/mikulrai/PatchTies) reports that 150 puts more than 92% of 1,244 marked pairs right on slices 8500 to 9000 of this scroll, without links. We had not tried it. On December 31 we wrote down what each outcome would change here, then ran two fits of 3,000 steps with 150 and without our strings, both from start 1. The default inputs at 16,500 have .79 of the marks and .58 of the fibers. With 12 the same start has .85 and .59. The default inputs as they are have .72 and .33, and .69 and .27 with 12. So the stronger weight helped at the default samples and hurt at 16,500, and both stay below the .82 above. Each is one short fit, and we scored single marks on other slices than theirs, so this does not test their result. These two fits are not in the evidence folder.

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

![Cross sections and fitted surfaces along the longest graded stretch of a fiber](pictures/along-a-fiber.jpg)

*PHercParis4, start 1 at 30,000 steps. From left to right the fits use tracks alone, tracks with the winding model and machine traces, default inputs at 16,500, and tracks with our strings. The longest continuous stretch by angle spans 1.2 turns. Each fit draws a surface through the middle of the stretch. Blue dots are within half a turn of the reference surface. The percentages can be reproduced using the median fitted turn at the middle five points as the reference. From left to right, the shares are 55%, 60%, 91% and 98%. On the [next longest stretch](pictures/along-the-second-fiber.jpg), 0.8 turns, they are 88%, 90%, 88% and 88%. “Whole fiber” in the pictures means the stretch shown. The table uses the best shift for each of 31 stretches on 19 fibers.*

## In the fit on PHerc0139

These earlier fits ran on a Mac for 3,000 steps on slices 5376 to 5952. Settings were tuned on another section. Each row averages three starts that agree within .005. Both the spacing factor and the learning rate change between the first two rows.

| | outer sheets | inner sheets |
|---|---|---|
| the team's learning rate, factor .25 | .28 | .43 |
| a learning rate for short fits, factor .2206 | .37 | .41 |
| **the same and turn numbers of the first version** | **.72** | **.80** |

We ran the third version here after seeing scores on this section. Its numbers alone scored .69 outside and .80 inside, against .60 and .63 for the first version. The third version in the fit scored .70 outside and .80 inside at both lengths, with three short starts and two long ones. With the outer labels exactly as published, start 1 at 30,000 steps scored .36 with tracks and .77 with our strings. [All fits](#the-fits-one-by-one)

**We corrected the published outer labels before the test.** We took w042 to repeat w041 and w046 to repeat w045, with one missing sheet before w047. See villa issues [1547](https://github.com/ScrollPrize/villa/issues/1547), [3060](https://github.com/ScrollPrize/villa/issues/3060) and [3076](https://github.com/ScrollPrize/villa/issues/3076). We used mesh distances and layers in the surface prediction, which the program also reads. Here are the three earlier Mac results with both sets of labels.

| outer sheets | corrected | as published |
|---|---|---|
| the team's learning rate, factor .25 | .28 | .30 |
| a learning rate for short fits, factor .2206 | .37 | .38 |
| **the same and turn numbers of the first version** | **.72** | **.74** |

## Strings that go around

Until December 28 the program wrote only strings within narrow sectors, running from the center outward. On PHercParis4, one of three short fits with those strings got .68 of the fiber points right and the other two got .86. With tracks and outward strings alone, start 1 at 30,000 steps scored .66 on fiber points. We saw a discrepancy of about one turn between a group of sectors and the rest. An outward string can preserve its internal count when its whole sector shifts.

We now add as many strings around the scroll where the sectors permit. They draw on the same points and turn numbers. Removing the collections named `turn numbers around …` restores the outward strings. We set this rule before fitting with the new strings. In three short starts on PHercParis4 the mean fiber score had to rise by at least .03, no start could score below .80, and the marks could lose at most .01. On the other scrolls no mean could fall by more than .02. The table shows means over three starts at 3,000 steps. The fiber row also gives each start in parentheses.

| | nothing added | strings outward alone | **outward and around** |
|---|---|---|---|
| PHercParis4, 286 marks | .64 | .93 | **.94** |
| PHercParis4, 48 new marks | .35 | .97 | **.99** |
| PHercParis4, fibers | .80 (.79, .81, .81) | .80 (.86, .68, .86) | **.86** (.86, .86, .86) |
| PHerc0139, outer and inner sheets | .38 and .41 | .70 and .80 | .70 and .80 |
| PHerc0332, two sheets | .70 | .84 | .84 |
| PHerc0211, one sheet | .55 | .96 | .96 |
| PHerc1667, the whole sheet | .25 | .91 | .91 |

**At 30,000 steps on PHercParis4 we compared start 1 with tracks.** With outward strings alone the fit scored .93 on the marks, .98 on the new marks and .66 on fiber points. With both kinds it scored .93, 1.00 and .86.

**We made this change after seeing grades on PHercParis4.** The other four scrolls check whether the change hurt their scores. They did not show the same clear slip. [`check_fit.py`](README.md#check-the-fit-afterward) compares a fit with the numbers without using marks. In the two poor fits on PHercParis4 only .59 to .63 of sampled points on strings around the scroll agreed with their string. In the better fits .96 or more agreed. The check cannot say which side is wrong.

## Without a fit

The numbers themselves, on the section of PHercParis4 above:

| | right, of all | right, where known |
|---|---|---|
| marks | .92 | .93 |
| fibers | .81 | .92 |

Three claims were fixed beforehand, against the version before this one:

| Claim | Asked for | Came out | |
|---|---|---|---|
| more of the fibers are right | fibers + .10 | + .15 | held |
| the numbers hold around the scroll | fibers, where known, .75, and .10 above a round spiral | .92 | held |
| knows more and is as reliable | marks + .15, and .95 where known | + .10, and .93 | **failed** |

## The quick way, and other predictions

Only PHerc0139 and PHercParis4 have the surface prediction at 2.4 µm that this was made with ("recto-2um"). Most scrolls have one computed at about 9 µm ("m7"). All of these are without a fit:

| section | prediction | levels | marks, or outer sheets | fibers, or inner sheets |
|---|---|---|---|---|
| PHercParis4, 15168 to 15744 | recto-2um | both | .92 | .81 |
| | recto-2um | `--coarse` | .84 | .76 |
| | m7 | `--coarse` | .84 | .68 |
| PHerc0139, 3072 to 3648 | recto-2um | both | .76 | .89 |
| | recto-2um | `--coarse` | .75 | .62 |
| | m7, on the 9.4 µm scan 20250728140407, the same place | `--coarse` | .75 | .59 |

The program's weights were learned on the section of PHerc0139, so its rows only compare the inputs with each other.

## A third scroll

PHerc0332 was never used while the program was made. It has the m7 prediction only, and two sheets that people traced in an older scan, each a little over three turns long. The team's registration puts them into the scan used here. One run with `--coarse` on slices 2858 to 3434, one grade, the program unchanged. Fixed beforehand: it holds there if the mean is .60 or more and each sheet has at least twice what the best round spiral has.

| right, of all points | turn numbers | round spiral |
|---|---|---|
| sheet 20240716140050, 46,661 points | .92 | .11 |
| sheet 20240618142020, 46,891 points | .54 | .11 |
| mean | **.73** | .11 |

It holds, but look at the second sheet: two fifths of its points are one turn off, all in the same direction and in the same part of each of its turns. That is what a mistake of this program looks like: a whole band of sheets is one turn too low.

**A taller piece repairs most of that here.** The same program, nothing changed, numbered slices 2282 to 4586 at once, 22 mm instead of 5.5. The share of the points that are right at the same places, mean of the two sheets:

| slices | numbered as 5.5 mm | numbered as part of 22 mm |
|---|---|---|
| 2858 to 3434 | .73 | **.87** |
| 3434 to 4010 | .75 | **.81** |

Over all 22 mm, with one shift for each whole sheet of 102,602 and 133,220 points, .85 and .88 are right.

**On PHercParis4 it did not repeat.** The section of our test, numbered with `--coarse` as part of 13.5 mm (slices 14592 to 16000), has .85 of the marks and .77 of the fibers right, by itself .84 and .76. That is less than the .03 in the mean that we had asked for beforehand. So a taller piece is worth a try where the numbers look bad, and no rule.

**The whole scroll in one run.** Slices 704 to 8320, 73 mm, took 5.5 hours on an M1 Max beside other work. With one shift for each whole sheet, .84 of 131,366 and .88 of 133,220 points are right, .862 in the mean. On the lowest 3.8 mm of the first sheet, which we had not graded before, the score is .812.
We had set minimum scores of .83 for the mean and .75 for the new part. Both held. These two sheets cover about a third of the height and about three turns each. The rest of the scroll and its total turn count remain unchecked.

**A correction on December 28.** For our numbers alone on PHerc0332, a match within 48 voxels used to count even if it came from the next turn. We now require a match on the same turn of the sheet. That lowered our scores here by .01 to .03. Both limits still hold. The [comparison with other programs](#beside-other-programs) uses its own nearest surface rule.

**A correction on December 29.** We had counted the turns along the two traced sheets row by row. In their first and last rows both sheets have a gap longer than half a turn. The count took the shorter way across it, and the part behind it came out one or two turns off. That was 2% of the points over the full sheets and .3% in the section of the fits. We now count from point to point over the whole sheet, and we worked out every score on these sheets again, ours and those of the other programs. The scores of the fits rose by less than .003, those over 22 mm and over the whole height by .01 to .02, and that of the lowest 3.8 mm by .06. The mean of the three places below rose by .09, nearly all of it at one place that rose by .24. No order changed, and every limit we had set still holds.

**In the fit.** We average the two sheets. The table averages three starts at 3,000 steps and two at 30,000. [Every start](#the-fits-one-by-one) is listed below.

| PHerc0332, in the fit | the fit alone | **with these numbers** |
|---|---|---|
| 3,000 steps | .70 | **.84** |
| 30,000 steps | .70 | **.84** |

The numbers for this fit are cut from the taller run. With those of the section numbered by itself, .79 of the points are right after 3,000 steps (.80, .79, .79, strings outward alone).

**The whole-scroll file in this section.** A fit over a few slices drops most points of a file for a whole scroll, unless [`part.py`](part.py) cuts the file first. We ran one fit of each kind, 3,000 steps, start 1, with the settings of the fits above. Before the fits we had asked for .82 with the cut file.

| counts of the whole scroll | sheet 20240716140050 | sheet 20240618142020 | mean |
|---|---|---|---|
| as they are | .840 | .783 | .812 |
| cut with `part.py` | .873 | .815 | **.844** |

The file made for the section got .842, .842 and .843 in its three starts, and tracks alone .701, .695 and .702. Those ran on the rented card and the two new fits on an M1 Max. Where we have the same fit from both, on PHercParis4, they differ by up to .014. The results of the two new fits are not in the evidence folder.

We left out a change to the weights for lines. On three places we had not graded before, the lighter weights gave .90 against .91.

## The published sheet of PHerc1667

PHerc1667 was unrolled completely in 2026. The reference sheet runs from the rim almost to the core. We chose the 576 slices in the lower two thirds with the most points on the published sheet, 5056 to 5632. We ran the program once with `--coarse`. We had set .60 as the minimum share right with one shift across the whole sheet in this section. A slip in the middle can put a large part of the sheet on the wrong turn.

| Right, of 887,192 points across about 30½ turns | turn numbers | round spiral |
|---|---|---|
| the whole sheet, one shift | **.92** | .12 |

Counting took 8.5 minutes on an M1 Max. **It is wrong at the rim:** on the four outermost turns that have more than a few points 0, .02, .62 and .61 of them are right. From the seventh turn on, counted from outside, every turn has at least .87.

Three things favor us here, or may. No surface prediction is published for this scroll, so we made one with the team's released model m7. Its public page names no training scrolls, so read the grades as if it had seen this one. No center line is published, so we took the middle of the published sheet itself, where otherwise a person draws one. And points of the sheet that run through air, where the scan has no papyrus, do not count.

**In the fit.** We asked for a gain of at least .05 in the mean of three short starts and in the long fit, start 1. The table averages three starts at 3,000 steps and two at 30,000. Parentheses give each start with tracks alone where they differ. [Every start](#the-fits-one-by-one) is listed below.

| PHerc1667, in the fit | the fit alone | **with these numbers** |
|---|---|---|
| 3,000 steps | .25 (.26, .26, .25) | **.91** |
| 30,000 steps | .56 | **.91** |

Long turns count more here. Giving each turn equal weight, the three short fits averaged .20 with tracks and .80 with our strings. At 30,000 steps, start 1 scored .41 and .80. The four outermost turns pull ours down.

**The counts of 82 mm in this section.** The [releases](https://github.com/conjfrnk/gyre/releases) have counts of 82 mm of this scroll. We ran one fit with them as they are and one with the file cut first by [`part.py`](part.py), 3,000 steps, start 1, on an M1 Max. Before the fits we had asked for .89 with the cut file.

| counts of 82 mm, in the fit | right, of 887,192 points |
|---|---|
| as they are | .62 |
| cut with `part.py` | **.91** |

The counts made for this section got .91 in all three starts, on a rented card. The fitter dropped 40,037 of the 50,438 strings of the uncut file and none of the cut one. We had guessed about .85 for the uncut file, so the loss is much larger than we thought. Both fits had the center line that the counts of 82 mm were made with. The earlier fits had the one from the published sheet. The results of these two fits are not in the evidence folder.

## A scroll of the Grand Prize

PHerc0211 is eligible for the 2027 Grand Prize. It has the m7 prediction only and a scan of 9.4 µm, so the program ran with `--level 0 --coarse`, unchanged. The judge is the one sheet that is published in the section: one and a half turns, 318 to 971 voxels from the center line, where papyrus reaches to about 3,160. Fixed beforehand: it holds if .60 or more of its points are right and at least twice what the best round spiral has. One run, one grade:

| right, of all 35,093 points | turn numbers | round spiral |
|---|---|---|
| the published sheet | **.98** | .16 |

**In the fit.** We asked for a gain of at least .05. The table averages three starts at 3,000 steps and two at 30,000. Parentheses give each start with tracks alone where they differ. [Every start](#the-fits-one-by-one) is listed below.

| PHerc0211, in the fit | the fit alone | **with these numbers** |
|---|---|---|
| 3,000 steps | .55 (.59, .59, .47) | **.96** |
| 30,000 steps | .47 (.44, .49) | **.96** |

![The published sheet of PHerc0211 in two fits](pictures/prize-sheet.jpg)

*PHerc0211 near the middle of the section. At the upper right the sheet passes twice, one turn apart. The fit with tracks counts about three turns there. The percentages are for the whole sheet in the section. The picture shows start 1 at 30,000 steps. The table averages two starts.*

**With other spacing factors.** Both sides of this table used the factor from our strings, .0896. On December 30 we ran the fit alone again with two others, start 1, 3,000 steps, on a Mac. The fitter's own .25 gave .55 and .17 gave .56. With ours the card had given .59, .59 and .47 in its three starts. One start for each factor cannot show small differences.

This is one sheet, near the center. Apart from a few small traced patches nobody has published another one here, so further out only the number of turns could be checked, not which turn is which: against a plain count of the bright layers in the scan, ring by ring from 200 to 2,700 voxels, it is within 6% in nine of ten rings and 13% too low in one.

## Seven more scrolls of the Grand Prize, in the fit

On December 30 we ran the team's fitter on one section of 576 slices on seven Grand Prize scrolls that we had not fitted before that day. **With our strings the fit got more lines right than the best of three fits without them on six scrolls, by .185 to .629. On PHerc0813 it got fewer, by .073.** On average 73% of the test lines are right with our strings and 46% with the best fit without them. The straight distance alone gets 76%. Over all 453,745 lines together it is 80% with our strings, 38% with the best fit without them and 73% by the distance. PHerc1447 and PHerc0800 have 70% of these lines. On the other five scrolls together it is 60%, 44% and 73%.

![Share of the lines that are right on seven scrolls](pictures/prize-fits.png)

| scroll | pairs | lines | even spiral tuned on these lines, no fit | no strings, factor .25 | no strings, .17 | no strings, our factor | **our strings** | gain over the best without | 95% of the draws | our counts alone |
|---|---|---|---|---|---|---|---|---|---|---|
| PHerc1447 | 156 | 162,066 | .595 | .267 | .267 | .262 | **.896** | +.629 | +.545 to +.704 | hold |
| PHerc0800 | 68 | 155,836 | .777 | .443 | .430 | .437 | **.870** | +.428 | +.305 to +.544 | hold |
| PHerc0358 | 30 | 56,457 | .668 | .367 | .369 | .361 | **.554** | +.185 | +.048 to +.339 | fail |
| PHerc1203 | 17 | 36,211 | .762 | .359 | .357 | .421 | **.643** | +.222 | +.067 to +.399 | fail |
| PHerc1218 | 13 | 9,559 | .777 | .564 | .543 | .565 | **.783** | +.218 | +.023 to +.404 | fail |
| PHerc1545 | 10 | 11,400 | .857 | .613 | .616 | .562 | **.915** | +.299 | +.127 to +.506 | hold |
| PHerc0813 | 10 | 22,216 | .657 | .441 | .425 | .505 | **.433** | -.073 | -.238 to +.077 | fail |

**Across four layers or more** the fit with our strings beats the best one without them on four scrolls of seven. That would be too few by the rule we had set for all lines:

| scroll | our counts alone | pairs | lines | best fit without our strings | straight distance | the same, divisor tuned on these lines | **our strings** | our strings, every pair with the same weight |
|---|---|---|---|---|---|---|---|---|
| PHerc1447 | held | 46 | 62,301 | .051 | .479 | .479 | **.899** | .776 |
| PHerc0800 | held | 11 | 9,045 | .017 | .428 | .586 | **.828** | .638 |
| PHerc1545 | held | 2 | 295 | .000 | .369 | .708 | **.895** | .893 |
| PHerc0358 | failed | 9 | 21,289 | .004 | .438 | .559 | **.530** | .501 |
| PHerc1203 | failed | 1 | 450 | .531 | .680 | .716 | **.007** | .007 |
| PHerc1218 | failed | 4 | 918 | .176 | .322 | .480 | **.015** | .024 |
| PHerc0813 | failed | 1 | 2,139 | .001 | .624 | .721 | **.000** | .000 |
| **mean, all seven** | | | | .112 | .477 | .607 | **.453** | .406 |
| **mean, the three that held** | | | | .023 | .425 | .591 | **.874** | .769 |
| **mean, the four that failed** | | | | .178 | .516 | .619 | **.138** | .133 |

- **We chose this split after the scores,** both the four layers and the two groups of scrolls. The test of our counts alone was scored before the fits, but it uses the same lines.
- **Averaged over the scrolls the straight distance is a little ahead of us here, too.** It is the length of a line divided by 16 voxels, the spacing the fitter starts with. From one layer to the next it gets .91 to .99. With a divisor tuned on these long lines it is behind our fits on the three scrolls that held and ahead on the four that failed.
- **On PHerc1203, PHerc1218 and PHerc0813 our strings make the long lines worse** than the best fit without them, with 3 lines right against 239, 14 against 162 and 0 against 2.
- **Some rows rest on very little.** PHerc1203 and PHerc0813 have one pair each. The two pairs of PHerc1545 share a patch.

**The test lines.** ATLAS-15k is a public set of small patches of traced sheets, made by somebody else. We draw straight lines from one patch to another that lies over it and count the layers in between. We count them in the m7 prediction, which our program and the tracks read too. A pair of patches is used if at least 30 lines can be counted, 80% of them give the same count and neither the spacing nor the other pairs contradict it. That leaves 304 of 1,173 pairs on these scrolls. Every line of a pair then has to show the count of the pair. A line is right if the fitted turns of its two ends, corrected for the angle between them, differ by that count to within half a turn. No shift is allowed.

**Four fits for each scroll,** one start each in the tables, 3,000 steps, no verified patches. Three have tracks and no strings of ours. Their spacing factors are the fitter's own .25, .17 as on the scrolls we knew, and the one from our strings. The fourth fit has our strings and that last factor. We compare it with the best of the other three. Against the fit with the same factor the mean gain is .283, against the best of the three it is .273. PHerc0800 was also fitted on a Mac with our factor. It got .869 with our strings and .419 without.

**A second start on two scrolls.** The same evening we repeated two of the fits on PHerc1447 and PHerc0358 with another random seed, on a Mac and not on the rented card: the one with our strings and the best one without them. PHerc1447 got .893 with our strings and .279 without, after .896 and .267 in the first start. PHerc0358 got .563 and .359, after .554 and .369. We chose the two scrolls after the first scores. All tables here show the first start, and the other five scrolls have only that one.

**The rules, and one change that mattered.** We wrote the rules that morning, before any of these fits. By then the counts of three of these scrolls already had scores. A scroll was fitted if its winding direction was known and it had ten pairs of patches or more, whether its count had passed or failed. Our strings help on a scroll if they add .05 or more. They help overall if they do so on two thirds of the scrolls and on at least four, with a mean gain of .10 or more. At 10:53 am we changed one rule. By then the counts of seven of the eleven scrolls had scores, and a second section of PHerc1447 had failed. Too few scrolls showed their direction in our own lines, so we also took it from the public catalog. That let in PHerc0358, PHerc1218 and PHerc1545, and our strings helped on all three. **Without that change we would have fitted four scrolls and helped on three, one short of the four we asked for.** The rule of 8:38 am could also be read as four fitted, not four helped. We settled that at 10:27 am, before any fit was graded. The mean gain on those four is .301. At 11:36 am we added the two fits with other factors and gave up more starts for them. The first fit was graded at 12:16 pm.

**What these lines cannot show:**

- **Most are short and lie where the layers are regular.** Over all lines the straight distance gets 76% right on average without counting anything, more than our fits. The best even spiral, with 108 spacings around two center lines tried on these same lines, gets 73%. Around another center one can do better still. Neither gives turns that follow the papyrus. So the test shows that our strings help the fit. It does not show that the fit is good everywhere.
- **They read the same prediction as our counts.** A layer missing there is missing in both. They say nothing about damaged places or about the count from the center to the outside.

**What else to keep in mind:**

- **Part of the gain is the spacing as a whole.** We stretched every fit without our strings by the one factor that suits these lines best. The best of them then gets 63% on average. Our fits, not stretched, stay ahead by .05 or more on five scrolls, and the mean gain is .094. That is less than the .10 our rule asks for. On PHerc0358 and PHerc0813 the stretched fits without our strings are ahead, by .206 and .261.
- **It depends on our counts.** Over all lines, on the three scrolls where they [held by themselves](#the-other-scrolls-of-the-grand-prize), the fit gets 89% on average and the tuned even spiral 74%. On the four where they failed it is 60% and 72%. We split the scrolls this way after the grades.
- **On PHerc0358, PHerc1203, PHerc1218 and PHerc0813 the fit is not good yet,** with or without our strings.
- **PHerc0813 has ten pairs and one start.** If we draw whole pairs again and again, the middle 95% of the draws run from -.238 to +.077. We cannot tell harm from chance there.
- **With the same weight for every pair of patches** the mean gain over the best fit without them is .264 and over the one with the same factor .270, and the same six scrolls gain .05 or more. PHerc1218 then gains only .063.
- **The spacing factors from our strings are small here,** .055 to .123. The lines between the patches ask for more, .154 to .219. We do not know which side is off. With .25 or .17 in place of ours the fits without our strings move by .081 at most.

Left out by the rules: PHerc0125, whose direction neither our lines nor the catalog give; PHerc0826, with 8 pairs; PHerc0191, with 2 pairs; PHerc0257, with 2 pairs; the second section of PHerc1447, whose published sheets change from layer to layer; PHerc0268, which has no count.

## The other scrolls of the Grand Prize

On December 30 we ran the program on one section of 576 slices on eleven of the other twelve Grand Prize scrolls, with `--level 0 --coarse`, the public m7 prediction and public center lines. For PHerc0125, PHerc0358, PHerc0800, PHerc0813, PHerc0826 and PHerc1203 these are the team's. For PHerc0191, PHerc0257, PHerc1218, PHerc1447 and PHerc1545 they are [Alexey Drobkov's](https://github.com/AlexeyDrobkovStrikesBack/herculaneum-umbilici) (MIT). The way it counts was not changed. On most of them we left out the marks `firm`, which no score here reads. We chose each section where the ATLAS-15k patches that lie wholly in it have the largest area, before any run. We wrote the rules that night. After a review we repaired the judges three times before the first count was scored at 3:11 am. **Five of eleven scrolls hold and six fail.** Each section has one score, and all of them are in the table.

**The judge** uses the same lines between the patches of [ATLAS-15k](https://huggingface.co/datasets/Qualzz20/ATLAS-15k) (MIT, Samir Lerognon) as [above](#seven-more-scrolls-of-the-grand-prize-in-the-fit). Our numbers at both ends of a line have to differ by just the count of its pair of patches, corrected where the line crosses angle zero. A line without a number of ours counts as wrong. The control is the best of many evenly wound spirals, tuned on these lines. It has a number everywhere.

**A section holds** if .60 or more of all lines are right and, where we have a number, we make at most half the errors of that spiral. Also .60 or more of the points on the patches must have their patch's usual number.

| section | direction | pairs | lines | ours, all | even spiral, all | ours, where there is a number | even spiral, there | patch nodes | result |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| PHerc1447 | ACW | 156 | 162,066 | .775 | .534 | .945 | .529 | .785 | **holds** |
| PHerc0800 | CW | 68 | 155,836 | .703 | .657 | .900 | .660 | .802 | **holds** |
| PHerc0125 | unknown, scored as ACW | 56 | 123,712 | .733 | .628 | .890 | .630 | .790 | **holds** |
| PHerc1545 | ACW by the catalog | 10 | 11,400 | .736 | .764 | .906 | .758 | .716 | **holds** |
| PHerc0191 | CW by the catalog | 2 | 5,882 | .743 | .792 | .940 | .790 | .758 | **holds** |
| PHerc0358 | ACW by the catalog | 30 | 56,457 | .369 | .589 | .474 | .594 | .803 | fails |
| PHerc1203 | CW | 17 | 36,211 | .503 | .640 | .666 | .645 | .638 | fails |
| PHerc1218 | unknown, scored as ACW | 13 | 9,559 | .697 | .677 | .819 | .683 | .788 | fails |
| PHerc0813 | CW | 10 | 22,216 | .406 | .586 | .557 | .595 | .696 | fails |
| PHerc0826 | unknown, scored as ACW | 8 | 3,386 | .067 | .547 | .091 | .561 | .800 | fails |
| PHerc0257 | CW by the catalog | 2 | 2,808 | .208 | .675 | .279 | .685 | .683 | fails |

- **On the points of the patches a single number for the whole scroll scores higher than ours,** because most of the patch area belongs to patches narrower than a turn. That test only catches numbers that slip along a sheet. The lines are the real test.
- **Not every pass is a strong one.** On PHerc1545 and PHerc0191 the even spiral gets more of all lines right, because it has a number everywhere. PHerc0191, PHerc0826 and PHerc0257 have fewer than ten pairs, so their scores say little either way.
- **What the lines cannot show.** The count between patches comes from the same prediction that our program reads. A sheet missing there is missing in both. Most lines are one to three sheets long, in places where the prediction is clean. They say nothing about damaged places, about the count from the center to the outside, or about groups of patches that no line joins.
- **The direction** of the winding comes from lines that go all the way around. We asked for five of them at three heights and 80% agreement. At 10:53 am seven of these scrolls and the second section of PHerc1447 had scores. Then we decided to take the direction from the public catalog where these votes fall short. Scores that were there stayed. PHerc0125, PHerc0826 and PHerc1218 had been scored as `ACW`, with the direction unknown. The catalog says `CW` for PHerc1218. We numbered it once more that way for the fits, and the share of right lines stayed .697. The scores hardly depend on the direction, but a fit does.
- **PHerc0268 has no score.** Its section takes 42 GB, more than our disk had free. It has only four pairs of patches. We stopped before there was a number.
- PHerc1447 has a second section because three sheets of a full turn are published there. That section fails. Of 330,291 points .368 are right after one shift, and .643 where we have a number. The best even spiral gets .080. Calling each sheet by one number gets .637.

[The pages of the judges](evidence/prize-scrolls) hold every number of this table.

## Beside other programs

In December 2026 other people published programs that number the turns of these scrolls, too. We graded the published files of four of them with the judges above, at the same points and by the same rule for all, ours included. For ours we looked up the numbered points and the followed lines between them, as a run writes them. The ready-made files hold the points alone, which are too sparse for this rule. With them the last column would say .62. A point takes the number of the nearest numbered surface within a reach: on PHercParis4 the better of 5 and 20 voxels of 9.6 µm, which favors every program, on PHerc0332 20.

| right, of all points | PHercParis4, marks | PHercParis4, fibers | PHerc0332, 22 mm, mean of two sheets | PHerc0332, whole scroll, the same two sheets in full |
|---|---|---|---|---|
| **these turn numbers** | **.93** | .86 | .84 | .83 |
| [VOLUTA](https://github.com/AndreasHad04/voluta-paris4) | .90 | **.87** | **.94** | **.94** |
| [scrollturns](https://github.com/NikhilGogu/scrollturns) | .88 | .84 | .92 | .92 |
| [sheetwalk](https://github.com/musicowololo-source/sheetwalk) | .88 | .82 | .85 | .86 |
| [turncount](https://github.com/YKZidan/turncount) | .86 | .72 | | |

**On the 48 new marks** sheetwalk and scrollturns have all right, VOLUTA and ours .98, turncount .83, by the rule of the table above. Until December 29 this line gave scrollturns .60 and ours .83. Both were our mistakes. These marks lie where the surfaces of scrollturns begin, and we had counted the angle the wrong way there. Of our own numbers we had looked up only a part. After fitting with tracks and our strings at 30,000 steps, all 48 agree after one shift.

The other sections of this page count ours by another rule: a point has a number only if a numbered layer lies on it. By that one they have .92 and .81 on PHercParis4, and .87 on the 22 mm and .86 on the whole of PHerc0332. It cannot be used for surfaces of others, so it is not in the table.

**All three others did better on PHerc0332, two of them clearly, and one did slightly better on the fibers of PHercParis4.** The other programs cover whole scrolls or at least five sixths of PHercParis4. We numbered 5.5 mm of PHercParis4, 22 mm of PHerc0332 and then all of PHerc0332. VOLUTA and scrollturns use the winding surface model v3 of December 18. We tried it as a second input on slices 3434 to 4010 of PHerc0332. It gave .76 against .75 where we had asked for .10 more, so we left it out. We settled our weights on another section. Our strings changed after we saw grades on this one.

**Others feed the spiral fit as well.** [vesuvius-wraps](https://github.com/axquiles/vesuvius-wraps) writes a `winding_inference` store and relative windings, [sheetvote](https://github.com/samvsnvsn/sheetvote) writes patches for 13 prize scrolls, and turncount and scrollturns have run the fit with their files. Each reports a gain, on other slices and by other measures than ours. We have not graded the first two. turncount found before us that the fit without help has the wrong spacing, and corrects it with the best constant for the marks. What is different here:

- The program counts whole stacks of layers at once and ties the counts together by following sheets around folds and across gaps, from the older surface predictions that nearly every scroll has.
- The fits compare these numbers with the inputs the team already has. The [evidence](evidence) includes the fitted turns at each graded point. It does not include the other programs' files. It has the scores of our numbers alone for the eleven scrolls of December 30 only.

## The fits one by one

These are the 127 card fits on the first five scrolls in the [evidence](evidence). The 28 of December 30 have [their own table](#seven-more-scrolls-of-the-grand-prize-in-the-fit). The factor is `dense_grad_mag_factor`. The 3,000 step fits used a learning rate of .00015. The 30,000 step fits used the fitter's own learning rate. “Strings outward alone” means the file before the [change of December 28](#strings-that-go-around). “Our points with the turns of the fit alone” means that the fit with tracks supplied the labels at our points. On PHercParis4, “nothing added” means tracks alone and “turn numbers” alone means tracks with both kinds of strings. The rows for the team's default inputs use the winding model and machine traces without tracks. All card fits here on PHercParis4 include the shell loss.

**How to read the sample settings.** The default inputs labeled “more fiber samples” use 16,500 and the fitter's own loss weight. The default inputs with both kinds of strings use 33,000 and weight 40. The matched control labeled “at twice the weight” uses 33,000 and 40 without our strings. “Twice” compares with weight 20 for tracks and our strings. The short control with tracks, winding model and traced fibers labeled “more fiber samples” also uses 33,000 and 40. All these runs at 33,000 set minimum point spacing and track exclusion to zero. See the [settings files](evidence/settings).

| PHercParis4, given | factor | steps | start | marks | new marks | fibers | every fiber alike |
|---|---|---|---|---|---|---|---|
| nothing added | .1705 | 3,000 | 1 | .64 | .35 | .79 | .78 |
| nothing added | .1705 | 3,000 | 2 | .64 | .35 | .81 | .80 |
| nothing added | .1705 | 3,000 | 3 | .64 | .35 | .81 | .80 |
| nothing added, the fitter's own spacing factor | .2500 | 3,000 | 1 | .64 | .33 | .81 | .79 |
| nothing added | .1705 | 30,000 | 1 | .63 | .33 | .82 | .81 |
| nothing added | .1705 | 30,000 | 2 | .63 | .33 | .81 | .81 |
| nothing added | .1705 | 30,000 | 3 | .62 | .33 | .81 | .81 |
| our points with the turns of the fit alone | .1705 | 3,000 | 1 | .62 | .33 | .78 | .76 |
| our points with the turns of the fit alone, strings outward alone | .1705 | 3,000 | 1 | .62 | .33 | .77 | .76 |
| the team's default inputs and our points with the turns of the fit alone, strings outward alone | .1705 | 3,000 | 1 | .62 | .33 | .81 | .79 |
| the team's default inputs and turn numbers | .1705 | 3,000 | 1 | .94 | 1.00 | .88 | .84 |
| the team's default inputs and turn numbers | .1705 | 3,000 | 2 | .94 | .98 | .88 | .84 |
| the team's default inputs and turn numbers | .1705 | 3,000 | 3 | .95 | 1.00 | .89 | .86 |
| the team's default inputs and turn numbers, strings outward alone | .1705 | 3,000 | 1 | .94 | 1.00 | .84 | .82 |
| the team's default inputs and turn numbers, strings outward alone | .1705 | 3,000 | 2 | .95 | .96 | .81 | .81 |
| the team's default inputs and turn numbers, strings outward alone | .1705 | 3,000 | 3 | .93 | 1.00 | .88 | .85 |
| the team's default inputs and turn numbers | .1705 | 30,000 | 1 | .95 | 1.00 | .91 | .89 |
| the team's default inputs and turn numbers | .1705 | 30,000 | 2 | .95 | 1.00 | .91 | .88 |
| the team's default inputs and turn numbers | .1705 | 30,000 | 3 | .96 | 1.00 | .91 | .88 |
| the team's default inputs | .1705 | 3,000 | 1 | .69 | .60 | .27 | .25 |
| the team's default inputs | .1705 | 3,000 | 2 | .62 | .38 | .29 | .26 |
| the team's default inputs | .1705 | 3,000 | 3 | .62 | .48 | .31 | .29 |
| the team's default inputs, more fiber samples at twice the weight | .1705 | 3,000 | 1 | .70 | .40 | .89 | .87 |
| the team's default inputs, more fiber samples at twice the weight | .1705 | 30,000 | 1 | .71 | .40 | .92 | .91 |
| the team's default inputs, more fiber samples at twice the weight | .1705 | 30,000 | 2 | .71 | .40 | .92 | .90 |
| the team's default inputs, more fiber samples at twice the weight | .1705 | 30,000 | 3 | .70 | .40 | .92 | .90 |
| the team's default inputs, more fiber samples | .1705 | 3,000 | 1 | .85 | .73 | .59 | .55 |
| the team's default inputs, more fiber samples | .1705 | 3,000 | 2 | .86 | .77 | .62 | .58 |
| the team's default inputs, more fiber samples | .1705 | 3,000 | 3 | .86 | .90 | .63 | .56 |
| the team's default inputs, more fiber samples | .1705 | 30,000 | 1 | .80 | .67 | .90 | .89 |
| the team's default inputs, more fiber samples | .1705 | 30,000 | 2 | .80 | .65 | .91 | .89 |
| the team's default inputs, more fiber samples | .1705 | 30,000 | 3 | .84 | .75 | .90 | .87 |
| the team's default inputs | .1705 | 30,000 | 1 | .79 | .71 | .68 | .66 |
| the team's traced fibers at the weight of our strings | .1705 | 3,000 | 1 | .64 | .33 | .88 | .88 |
| the team's traced fibers | .1705 | 3,000 | 1 | .64 | .35 | .85 | .84 |
| the team's traced fibers | .1705 | 3,000 | 2 | .63 | .33 | .84 | .83 |
| the team's traced fibers | .1705 | 3,000 | 3 | .64 | .33 | .83 | .82 |
| the team's traced fibers | .1705 | 30,000 | 1 | .64 | .31 | .87 | .87 |
| the team's winding model, its own spacing, 128,000 pairs | .1705 | 3,000 | 1 | .67 | .35 | .80 | .79 |
| the team's winding model, its own spacing | .1705 | 3,000 | 1 | .65 | .35 | .80 | .80 |
| the team's winding model, its own spacing | .1705 | 3,000 | 2 | .64 | .33 | .82 | .82 |
| the team's winding model, its own spacing | .1705 | 3,000 | 3 | .65 | .33 | .81 | .80 |
| the team's winding model, its own spacing | .1705 | 30,000 | 1 | .63 | .33 | .83 | .82 |
| tracks, winding model and traced fibers, 128,000 pairs | .1705 | 3,000 | 1 | .66 | .35 | .85 | .85 |
| tracks, winding model and traced fibers | .1705 | 3,000 | 1 | .65 | .33 | .83 | .83 |
| tracks, winding model and traced fibers | .1705 | 3,000 | 2 | .65 | .35 | .84 | .83 |
| tracks, winding model and traced fibers | .1705 | 3,000 | 3 | .65 | .33 | .86 | .85 |
| tracks, winding model and traced fibers, more fiber samples | .1705 | 3,000 | 1 | .65 | .31 | .88 | .87 |
| tracks, winding model and traced fibers | .1705 | 30,000 | 1 | .63 | .31 | .85 | .84 |
| tracks, winding model, traced fibers and our points with the turns of the fit alone, strings outward alone | .1705 | 3,000 | 1 | .62 | .33 | .80 | .79 |
| tracks, winding model, traced fibers and turn numbers | .1705 | 3,000 | 1 | .94 | 1.00 | .89 | .85 |
| tracks, winding model, traced fibers and turn numbers | .1705 | 3,000 | 2 | .93 | 1.00 | .89 | .85 |
| tracks, winding model, traced fibers and turn numbers | .1705 | 3,000 | 3 | .94 | 1.00 | .89 | .86 |
| tracks, winding model, traced fibers and turn numbers, strings outward alone | .1705 | 3,000 | 1 | .95 | 1.00 | .88 | .85 |
| tracks, winding model, traced fibers and turn numbers, strings outward alone | .1705 | 3,000 | 2 | .95 | 1.00 | .88 | .85 |
| tracks, winding model, traced fibers and turn numbers, strings outward alone | .1705 | 3,000 | 3 | .94 | 1.00 | .88 | .85 |
| tracks, winding model, traced fibers and turn numbers | .1705 | 30,000 | 1 | .94 | 1.00 | .88 | .85 |
| turn numbers at the fitter's own weight, strings outward alone | .1705 | 3,000 | 1 | .90 | .98 | .83 | .80 |
| turn numbers | .1705 | 3,000 | 1 | .95 | 1.00 | .86 | .82 |
| turn numbers | .1705 | 3,000 | 2 | .93 | .98 | .86 | .82 |
| turn numbers | .1705 | 3,000 | 3 | .95 | 1.00 | .86 | .83 |
| turn numbers, strings outward alone | .1705 | 3,000 | 1 | .94 | 1.00 | .86 | .83 |
| turn numbers, strings outward alone | .1705 | 3,000 | 2 | .93 | .90 | .68 | .67 |
| turn numbers, strings outward alone | .1705 | 3,000 | 3 | .93 | 1.00 | .86 | .82 |
| turn numbers, strings outward alone | .1705 | 30,000 | 1 | .93 | .98 | .66 | .65 |
| turn numbers | .1705 | 30,000 | 1 | .93 | 1.00 | .86 | .82 |
| turn numbers | .1705 | 30,000 | 2 | .94 | 1.00 | .86 | .82 |
| turn numbers | .1705 | 30,000 | 3 | .94 | 1.00 | .86 | .82 |

| PHerc0139, given | factor | steps | start | outer sheets | inner sheets |
|---|---|---|---|---|---|
| nothing added | .1829 | 3,000 | 1 | .38 | .39 |
| nothing added | .1829 | 3,000 | 2 | .36 | .43 |
| nothing added | .1829 | 3,000 | 3 | .39 | .40 |
| nothing added | .1829 | 30,000 | 1 | .35 | .56 |
| nothing added | .1829 | 30,000 | 2 | .36 | .56 |
| turn numbers | .1829 | 3,000 | 1 | .70 | .80 |
| turn numbers | .1829 | 3,000 | 2 | .70 | .80 |
| turn numbers | .1829 | 3,000 | 3 | .70 | .80 |
| turn numbers, strings outward alone | .1829 | 3,000 | 1 | .70 | .80 |
| turn numbers, strings outward alone | .1829 | 3,000 | 2 | .70 | .80 |
| turn numbers, strings outward alone | .1829 | 3,000 | 3 | .70 | .80 |
| turn numbers | .1829 | 30,000 | 1 | .70 | .80 |
| turn numbers | .1829 | 30,000 | 2 | .70 | .80 |

| PHerc0332, given | factor | steps | start | mean of the two sheets |
|---|---|---|---|---|
| nothing added | .1576 | 3,000 | 1 | .70 |
| nothing added | .1576 | 3,000 | 2 | .70 |
| nothing added | .1576 | 3,000 | 3 | .70 |
| nothing added | .1576 | 30,000 | 1 | .70 |
| nothing added | .1576 | 30,000 | 2 | .70 |
| turn numbers | .1576 | 3,000 | 1 | .84 |
| turn numbers | .1576 | 3,000 | 2 | .84 |
| turn numbers | .1576 | 3,000 | 3 | .84 |
| turn numbers of the section by itself, strings outward alone | .1576 | 3,000 | 1 | .80 |
| turn numbers of the section by itself, strings outward alone | .1576 | 3,000 | 2 | .79 |
| turn numbers of the section by itself, strings outward alone | .1576 | 3,000 | 3 | .79 |
| turn numbers, strings outward alone | .1576 | 3,000 | 1 | .84 |
| turn numbers, strings outward alone | .1576 | 3,000 | 2 | .84 |
| turn numbers, strings outward alone | .1576 | 3,000 | 3 | .84 |
| turn numbers | .1576 | 30,000 | 1 | .84 |
| turn numbers | .1576 | 30,000 | 2 | .84 |

| PHerc0211, given | factor | steps | start | the sheet |
|---|---|---|---|---|
| nothing added | .0896 | 3,000 | 1 | .59 |
| nothing added | .0896 | 3,000 | 2 | .59 |
| nothing added | .0896 | 3,000 | 3 | .47 |
| nothing added | .0896 | 30,000 | 1 | .44 |
| nothing added | .0896 | 30,000 | 2 | .49 |
| nothing added, tracks made on Linux | .0896 | 3,000 | 1 | .59 |
| nothing added, without the spacing loss | .0896 | 3,000 | 1 | .60 |
| turn numbers | .0896 | 3,000 | 1 | .96 |
| turn numbers | .0896 | 3,000 | 2 | .96 |
| turn numbers | .0896 | 3,000 | 3 | .96 |
| turn numbers, strings outward alone | .0896 | 3,000 | 1 | .96 |
| turn numbers, strings outward alone | .0896 | 3,000 | 2 | .96 |
| turn numbers, strings outward alone | .0896 | 3,000 | 3 | .96 |
| turn numbers, strings outward alone, tracks made on Linux | .0896 | 3,000 | 1 | .96 |
| turn numbers, strings outward alone, without the spacing loss | .0896 | 3,000 | 1 | .96 |
| turn numbers | .0896 | 30,000 | 1 | .96 |
| turn numbers | .0896 | 30,000 | 2 | .96 |

| PHerc1667, given | factor | steps | start | the whole sheet |
|---|---|---|---|---|
| nothing added | .1801 | 3,000 | 1 | .26 |
| nothing added | .1801 | 3,000 | 2 | .26 |
| nothing added | .1801 | 3,000 | 3 | .25 |
| nothing added | .1801 | 30,000 | 1 | .56 |
| nothing added | .1801 | 30,000 | 2 | .56 |
| turn numbers | .1801 | 3,000 | 1 | .91 |
| turn numbers | .1801 | 3,000 | 2 | .91 |
| turn numbers | .1801 | 3,000 | 3 | .91 |
| turn numbers, strings outward alone | .1801 | 3,000 | 1 | .91 |
| turn numbers, strings outward alone | .1801 | 3,000 | 2 | .91 |
| turn numbers, strings outward alone | .1801 | 3,000 | 3 | .91 |
| turn numbers | .1801 | 30,000 | 1 | .91 |
| turn numbers | .1801 | 30,000 | 2 | .91 |
