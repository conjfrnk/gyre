# How it was tested

We chose test sections before numbering them. These are our notes on when we set the rules and [what changed after we saw scores](evidence/README.md#when-the-rules-were-written). On December 28 we changed how the numbers go into strings after seeing results on PHercParis4. We also changed some scoring rules and added comparisons. The tests below include failures.

**How we score a fit.** We align the fitted counts to the reference points. A point is right if its error is less than half a turn after the shift. We choose the shift that gets the most right within each group below. Missing numbers count as wrong unless the table says “where known.”

- *Published sheets of PHerc0139.* We score 37 sheets, with a shift for all 25 outer sheets (w035 to w059) and another for all 12 inner sheets (w023 to w034). We try shifts in steps of .05 turns. Every sheet counts equally within its group.
- *Marks on PHercParis4.* There are 286 marks on 34 strings in the team’s `relative_windings.json`. Consecutive marks differ by one turn, for 252 steps in all. Each string gets its own shift. The longest spans 50 turns.
- *New marks on PHercParis4.* The 48 marks in `abs_winding.json` lie on one line on slice 15694. They count turns 16 to 63 from the center. Before grading these fits, we chose one shift for the whole line. We already knew that our numbers agreed with 27 of the 29 marks with a numbered place within 12 voxels. We checked the unshifted count separately. After seeing 48 of 48 in start 1 with the default inputs and our strings at 30,000 steps, we required at least .90 without a shift in every start. Starts 2 and 3 also got 48 of 48. Tracks with both kinds of strings got 48 after a shift and none without it in all three long starts. The matched control without our strings got 19 after a shift and none without it, in each of its three starts.
- *Traced and published sheets.* PHerc0332 has two traced sheets, each with its own shift. We average their scores. PHerc0211 has one sheet here. On PHerc1667 all 887,192 graded points of the published sheet share one shift, with equal weight per point.
- *Fibers* on PHercParis4: 31 stretches of 19 fibers that people traced around the scroll (`eval_fibers`), between a quarter turn and 1.2 turns long, 8,168 points. One shift for each stretch. A round spiral with the spacing that suits the marks best has .14.

**Which fits.** The main tables use 576 slices and no verified patches. We ran 90 fits of 3,000 steps with a learning rate of .00015 and 37 of 30,000 steps using the fitter's learning rate. All 127 ran on one rented card. Only PHercParis4 has a shell file. All the card fits there use the shell loss. Where we set the winding pair counts we used 48,000 each for relative and density pairs, except for two checks at 128,000 each. The default input rows leave both counts to the fitter. With tracks and the winding model at 3,000 steps, start 1, the marks scored .65 at 48,000 and .67 at 128,000.

**What the fibers cannot see.** A fiber tests whether a fit stays on one turn along a sheet. It cannot tell how many turns lie between sheets. At 30,000 steps on PHercParis4, start 1, the fit with tracks scored .82 on fibers. Multiplying its radial counts by .6 raised the score to .96. Read the fiber scores alongside the marks.

**Which version.** This is the third version. We settled how it computes numbers before numbering this section of PHercParis4. We changed how it writes the numbers into strings once after that. The first two versions used the fit's tracks for numbering. The current runs used no tracks for numbering. The fits themselves use tracks where listed.

## In the fit on PHerc0139

These earlier fits ran on a Mac for 3,000 steps on slices 5376 to 5952. Settings were tuned on another section. Each row averages three starts that agree within .005. Both the spacing factor and the learning rate change between the first two rows.

| | outer sheets | inner sheets |
|---|---|---|
| the team's learning rate, factor .25 | .28 | .43 |
| a learning rate for short fits, factor .2206 | .37 | .41 |
| **the same and turn numbers of the first version** | **.73** | **.80** |

We ran the third version here after seeing scores on this section. Its numbers alone scored .69 outside and .80 inside, against .60 and .63 for the first version. The third version in the fit scored .70 outside and .80 inside at both lengths, with three short starts and two long ones. With the outer labels exactly as published, start 1 at 30,000 steps scored .36 with tracks and .77 with our strings. [All fits](#the-fits-one-by-one)

**We corrected the published outer labels before the test.** We took w042 to repeat w041 and w046 to repeat w045, with one missing sheet before w047. See villa issues [1547](https://github.com/ScrollPrize/villa/issues/1547), [3060](https://github.com/ScrollPrize/villa/issues/3060) and [3076](https://github.com/ScrollPrize/villa/issues/3076). We used mesh distances and layers in the surface prediction, which the program also reads. Here are the three earlier Mac results with both sets of labels.

| outer sheets | corrected | as published |
|---|---|---|
| the team's learning rate, factor .25 | .28 | .30 |
| a learning rate for short fits, factor .2206 | .37 | .38 |
| **the same and turn numbers of the first version** | **.73** | **.74** |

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
| more of the fibers are right | fibers + .10, and .10 above a round spiral | + .15 | held |
| the numbers hold around the scroll | fibers, where known, .75 | .92 | held |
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
| sheet 20240716140050, 46,661 points | .91 | .11 |
| sheet 20240618142020, 46,891 points | .54 | .11 |
| mean | **.72** | .11 |

It holds, but look at the second sheet: two fifths of its points are one turn off, all in the same direction and in the same part of each of its turns. That is what a mistake of this program looks like: a whole band of sheets is one turn too low.

**A taller piece repairs most of that here.** The same program, nothing changed, numbered slices 2282 to 4586 at once, 22 mm instead of 5.5. The share of the points that are right at the same places, mean of the two sheets:

| slices | numbered as 5.5 mm | numbered as part of 22 mm |
|---|---|---|
| 2858 to 3434 | .72 | **.87** |
| 3434 to 4010 | .75 | **.78** |

Over all 22 mm, with one shift for each whole sheet of 102,602 and 133,220 points, .85 and .86 are right.

**On PHercParis4 it did not repeat.** The section of our test, numbered with `--coarse` as part of 13.5 mm (slices 14592 to 16000), has .85 of the marks and .77 of the fibers right, by itself .84 and .76. That is less than the .03 in the mean that we had asked for beforehand. So a taller piece is worth a try where the numbers look bad, and no rule.

**The whole scroll in one run.** Slices 704 to 8320, 73 mm, took 5.5 hours on an M1 Max beside other work. With one shift for each whole sheet, .83 of 131,366 and .86 of 133,220 points are right, .844 in the mean. On the lowest 3.8 mm of the first sheet, which we had not graded before, the score is .756.
We had set minimum scores of .83 for the mean and .75 for the new part. Both held. These two sheets cover about a third of the height and about three turns each. The rest of the scroll and its total turn count remain unchecked.

**A correction on December 28.** For our numbers alone on PHerc0332, a match within 48 voxels used to count even if it came from the next turn. We now require a match on the same turn of the sheet. That lowered our scores here by .01 to .03. Both limits still hold. The [comparison with other programs](#beside-other-programs) uses its own nearest surface rule.

**In the fit.** We average the two sheets. The table averages three starts at 3,000 steps and two at 30,000. Parentheses give each start with tracks alone where they differ. [Every start](#the-fits-one-by-one) is listed below.

| PHerc0332, in the fit | the fit alone | **with these numbers** |
|---|---|---|
| 3,000 steps | .70 (.70, .69, .70) | **.84** |
| 30,000 steps | .70 | **.84** |

The numbers for this fit are cut from the taller run. With those of the section numbered by itself, .79 of the points are right after 3,000 steps, in all three starts (strings outward alone).

We left out a change to the weights for lines. On three places we had not graded before, the lighter weights gave .83 against .85.

## From the rim to the core on PHerc1667

PHerc1667 was unrolled completely in 2026. The reference sheet runs from the rim to the core. We chose the 576 slices in the lower two thirds with the most points on the published sheet, 5056 to 5632. We ran the program once with `--coarse`. We had set .60 as the minimum share right with one shift across the whole sheet in this section. A slip in the middle can put a large part of the sheet on the wrong turn.

| Right, of 887,192 points across about 30½ turns | turn numbers | round spiral |
|---|---|---|
| the whole sheet, one shift | **.92** | .12 |

Counting took 8.5 minutes on an M1 Max. **It is wrong at the rim:** on the four outermost turns that have more than a few points 0, .02, .62 and .61 of them are right. From the seventh turn on, counted from outside, every turn has .89 or more.

Three things favor us here. No surface prediction is published for this scroll, so we made one with the team's released model m7, and that model was trained on pieces of this scroll, among others. No center line is published, so we took the middle of the published sheet itself, where otherwise a person draws one. And points of the sheet that run through air, where the scan has no papyrus, do not count.

**In the fit.** We asked for a gain of at least .05 in the mean of three short starts and in the long fit, start 1. The table averages three starts at 3,000 steps and two at 30,000. Parentheses give each start with tracks alone where they differ. [Every start](#the-fits-one-by-one) is listed below.

| PHerc1667, in the fit | the fit alone | **with these numbers** |
|---|---|---|
| 3,000 steps | .25 (.26, .26, .25) | **.91** |
| 30,000 steps | .56 | **.91** |

Long turns count more here. Giving each turn equal weight, the three short fits averaged .20 with tracks and .80 with our strings. At 30,000 steps, start 1 scored .41 and .80. The four outermost turns pull ours down.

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

This is one sheet, near the center. Nobody has published another one here, so further out only the number of turns could be checked, not which turn is which: against a plain count of the bright layers in the scan, ring by ring from 200 to 2,700 voxels, it is within 6% in nine of ten rings and 13% too low in one.

## Beside other programs

In December 2026 other people published programs that number the turns of these scrolls, too. We graded the published files of four of them with the judges above, at the same points and by the same rule for all, ours included. A point takes the number of the nearest numbered surface within a reach: on PHercParis4 the better of 5 and 20 voxels of 9.6 µm, which favors every program, on PHerc0332 20.

| right, of all points | PHercParis4, marks | PHercParis4, fibers | PHerc0332, 22 mm, mean of two sheets | PHerc0332, whole scroll, the same two sheets in full |
|---|---|---|---|---|
| **these turn numbers** | **.93** | .86 | .83 | .82 |
| [VOLUTA](https://github.com/AndreasHad04/voluta-paris4) | .90 | **.87** | **.93** | **.92** |
| [scrollturns](https://github.com/NikhilGogu/scrollturns) | .88 | .84 | .91 | .90 |
| [sheetwalk](https://github.com/musicowololo-source/sheetwalk) | .88 | .82 | .84 | .84 |
| [turncount](https://github.com/YKZidan/turncount) | .86 | .72 | | |

**On the 48 new marks** sheetwalk and scrollturns have all right, VOLUTA and ours .98, turncount .83, by the rule of the table above. Until December 29 this line gave scrollturns .60 and ours .83. Both were our mistakes. These marks lie where the surfaces of scrollturns begin, and we had counted the angle the wrong way there. Of our own numbers we had looked up only a part. After fitting with tracks and our strings at 30,000 steps, all 48 agree after one shift.

The other sections of this page count ours by another rule: a point has a number only if a numbered layer lies on it. By that one they have .92 and .81 on PHercParis4, and .86 on the 22 mm and .84 on the whole of PHerc0332. It cannot be used for surfaces of others, so it is not in the table.

**Two programs did clearly better on PHerc0332, and one did slightly better on the fibers of PHercParis4.** The other programs cover whole scrolls or at least five sixths of PHercParis4. We numbered 5.5 mm of PHercParis4, 22 mm of PHerc0332 and then all of PHerc0332. VOLUTA and scrollturns use the winding surface model v3 of December 18. We tried it as a second input on slices 3434 to 4010 of PHerc0332. By the old count it gave .79 against .78, so we left it out. We settled our weights on another section. Our strings changed after we saw grades on this one.

**Others feed the spiral fit as well.** [vesuvius-wraps](https://github.com/axquiles/vesuvius-wraps) writes a `winding_inference` store and relative windings, [sheetvote](https://github.com/samvsnvsn/sheetvote) writes patches for 13 prize scrolls, and turncount and scrollturns have run the fit with their files. Each reports a gain, on other slices and by other measures than ours. We have not graded the first two. turncount found before us that the fit without help has the wrong spacing, and corrects it with the best constant for the marks. What is different here:

- The program counts whole stacks of layers at once and ties the counts together by following sheets around folds and across gaps, from the older surface predictions that nearly every scroll has.
- The fits compare these numbers with the inputs the team already has. The [evidence](evidence) includes the fitted turns at each graded point. It does not include the other programs' files or the grades of the numbers alone.

## The fits one by one

These are all 127 card fits in the [evidence](evidence). The factor is `dense_grad_mag_factor`. The 3,000 step fits used a learning rate of .00015. The 30,000 step fits used the fitter's own learning rate. “Strings outward alone” means the file before the [change of December 28](#strings-that-go-around). “Our points with the turns of the fit alone” means that the fit with tracks supplied the labels at our points. On PHercParis4, “nothing added” means tracks alone and “turn numbers” alone means tracks with both kinds of strings. The rows for the team's default inputs use the winding model and machine traces without tracks. All card fits here on PHercParis4 include the shell loss.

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
| nothing added | .1829 | 30,000 | 1 | .36 | .56 |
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
| nothing added | .1576 | 3,000 | 2 | .69 |
| nothing added | .1576 | 3,000 | 3 | .70 |
| nothing added | .1576 | 30,000 | 1 | .70 |
| nothing added | .1576 | 30,000 | 2 | .70 |
| turn numbers | .1576 | 3,000 | 1 | .84 |
| turn numbers | .1576 | 3,000 | 2 | .84 |
| turn numbers | .1576 | 3,000 | 3 | .84 |
| turn numbers of the section by itself, strings outward alone | .1576 | 3,000 | 1 | .79 |
| turn numbers of the section by itself, strings outward alone | .1576 | 3,000 | 2 | .79 |
| turn numbers of the section by itself, strings outward alone | .1576 | 3,000 | 3 | .79 |
| turn numbers, strings outward alone | .1576 | 3,000 | 1 | .84 |
| turn numbers, strings outward alone | .1576 | 3,000 | 2 | .83 |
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
