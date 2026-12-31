# Seven Grand Prize scrolls

Most of the thirteen Grand Prize scrolls have no published sheet on which one could check the turns of a fit. So we took small patches of sheets that somebody else has published and counted the sheets between them. That is our ruler. Then we numbered the turns in one section of eleven more of these scrolls and scored our numbers with it. Seven of the eleven sections have enough patches and a known direction. There we ran the team's spiral fit, with our strings and without. A string is a row of points whose turns we have counted, and the fitter reads it as a relative winding. This folder has the scores, what every fit says at the graded points, and a program that works the numbers out again. All of it is from December 30, 2026.

**Our strings helped on six of the seven scrolls and harmed on one, PHerc0813.** The loss there rests on ten pairs of patches, and its 95% range includes zero. On average over the scrolls the fits with our strings have .73 of the lines right. Those without them have .43 to .44, and .46 if one picks the best of the three on every scroll. Of all 453,745 lines together ours have .80 and that best one .38. But PHerc1447 and PHerc0800 have 70% of these lines. On the lines of the other five together ours have .60 and that best one .44.

**A second start on two of the scrolls gave nearly the same gains:** .614 after .629 on PHerc1447 and .204 after .185 on PHerc0358 ([below](#a-second-start)).

**Two guesses that count nothing do as well or better on average over the scrolls.** The straight distance between the ends of a line, divided by 16 voxels, has .76. That is the spacing with which the fitter starts. A plain round spiral has .73 if we pick its spacing on these same lines. Of all lines together the two have .73 and .69, less than our fits. On the lines of the five scrolls without PHerc1447 and PHerc0800 they have .73 and .71, more than our fits. Two thirds of the lines run over only one or two sheets, where even spacing is a good guess.

**Over four sheets or more our fits do no better than plain distance on average,** .453 against .477. The best fits without our strings have .112. Behind this average are two groups. Where our count had passed a test of its own before the fits, on three scrolls, our fits have .874 of these lines right. On the other four they have .138. We chose the limit of four sheets and the two groups [after the scores](#looked-at-after-the-scores), and the count's own test uses the same lines. So this shows where to look next and proves nothing.

| Scroll | Pairs of patches | Lines | Our count's own test | **Tracks and our strings** | Tracks alone, same spacing factor | Tracks alone, .25 | Tracks alone, .17 | Round spiral, no fit | Distance / 16, no fit | Our numbers, no fit |
|---|---|---|---|---|---|---|---|---|---|---|
| PHerc1447 | 156 | 162,066 | passed | **.896** | .262 | .267 | .267 | .595 | .649 | .775 |
| PHerc0800 | 68 | 155,836 | passed | **.870** | .437 | .443 | .430 | .777 | .802 | .703 |
| PHerc0358 | 30 | 56,457 | failed | **.554** | .361 | .367 | .369 | .668 | .612 | .369 |
| PHerc1203 | 17 | 36,211 | failed | **.643** | .421 | .359 | .357 | .762 | .834 | .503 |
| PHerc1218 | 13 | 9,559 | failed | **.783** | .565 | .564 | .543 | .777 | .818 | .697 |
| PHerc0813 | 10 | 22,216 | failed | **.433** | .505 | .441 | .425 | .657 | .767 | .406 |
| PHerc1545 | 10 | 11,400 | passed | **.915** | .562 | .613 | .616 | .857 | .817 | .736 |
| Mean | | | | **.728** | .445 | .436 | .430 | .728 | .757 | .598 |
| All lines together | 304 | 453,745 | | **.800** | .373 | .370 | .365 | .693 | .726 | .657 |

What our strings add, with how firm it is:

| Scroll | Over the fit with the same factor | 95% of the draws | With the same weight for every pair | Over the best of the three without them |
|---|---|---|---|---|
| PHerc1447 | +.634 | +.552 to +.710 | +.555 | +.629 |
| PHerc0800 | +.433 | +.314 to +.548 | +.399 | +.428 |
| PHerc0358 | +.193 | +.060 to +.344 | +.165 | +.185 |
| PHerc1203 | +.222 | +.067 to +.399 | +.190 | +.222 |
| PHerc1218 | +.218 | +.023 to +.404 | +.063 | +.218 |
| PHerc0813 | −.073 | −.238 to +.077 | −.017 | −.073 |
| PHerc1545 | +.353 | +.175 to +.565 | +.538 | +.299 |
| Mean | +.283 | | +.270 | +.273 |

With the same weight for every pair the mean gain over the best of the three is +.264.

- **The fits.** Every fit reads tracks, which are lines that the team's program follows along the sheets, and the team's public fields for the directions and the spacing of the sheets. The fits with our strings also read `relative_windings.json`, with settings of their own for how many of its points are drawn and how much they weigh. All 28 have 3,000 steps and start 1. They ran on one rented NVIDIA RTX PRO 6000 within an hour.
- **The spacing factor** (`dense_grad_mag_factor`) says how many turns a step through the public spacing field is worth. In the first pair of columns both fits have the same one, and it comes from our strings. So that fit without our strings is not wholly free of our numbers. And between the patches this factor is 1.7 to 2.8 times smaller than the one that the sheets there ask for, which could hold back a fit that has no strings to correct it. The other two are free of both: .25 is the fitter's own default, and .17 is the middle of four other scrolls whose turns are known. On average they score no better.
- **The draws.** Lines between the same two patches tend to be right or wrong together. So we draw whole pairs of patches at random, as many as there are, 10,000 times. That is not strict either. With our strings 295 of the 304 pairs have both right and wrong lines, and many pairs share a patch, so they do not vary by themselves. The true ranges may be wider.

## How a line is scored

1. **Patches.** ATLAS-15k by Samir Lerognon holds 14,678 pieces of sheets from 28 scrolls, each a few millimeters wide. We use those that lie wholly in the section.
2. **Lines.** Where two patches lie over one another, straight lines run from the points of one across the sheets to the other. We look 120 voxels far, about 1 mm, and take the nearest point of the other patch as the end. So 140 of the lines are a little longer. The longest measures about 122.4 voxels. Along every line we count the sheets in the team's public surface prediction, m7.
3. **Pairs.** On these seven scrolls 1,173 pairs of patches have at least 30 such lines, and we use 304 of them. At least 80% of the lines of a pair have to give the same count, and then all its lines get that count. On 770 pairs fewer do. On 79 we cannot count 30 lines, because too many do not lead clearly outward or have no sheet of the prediction at one of their ends. On 18 the spacing of the sheets is more than 1.4 times the usual one of that scroll, or less than the usual one divided by 1.4. And 2 contradict the count over other patches.
4. **The score.** A fit puts every point on a turn. A line is right if the turns of its two ends, corrected for the angle between them, differ by the count of its pair to within half a turn. No shift is allowed. The score is the share of all lines in the section.

Neither the patches nor the count between them knows our numbers or the fits. But all three read m7: the count along the lines, our program, and the tracks that every fit follows. For our numbers alone, a line without a number at one end is wrong.

The two guesses are scored in the same way. **Distance** is the straight way from one end of a line to the other, more than 0 if it leads away from the center line. For the **round spiral** we try 108 spacings from 6 to 59.5 voxels, around the center line as it is and around the smoothed one from which a fit starts, and show the best of these 216.

## The rule, and when it was written

The rule is from 8:38 am, before any fit on these scrolls:

- A section is in if its reference has at least 10 pairs of patches and its direction is known, whether our count passed or failed there.
- Our strings help on a scroll if they add .05 or more. They harm if they take away .05 or more, and every such scroll is named.
- They help on these scrolls as a whole if they do so on at least two thirds of those fitted, on at least four, and by .10 or more on average.

The first score of a fit came at 12:16 pm. Before it we changed three things, and nothing after it:

- 10:27 am: “at least four” means four scrolls that are helped, not four that are fitted.
- 10:53 am: where too few of our lines go all the way around to show the direction, it comes from the public catalog. Scrolls were dropping out for this reason, and the rule needs four that are helped. The change let in PHerc0358, PHerc1218 and PHerc1545. By then our count had its scores on seven of the eleven sections, and among them was PHerc1218, where it failed. It had also failed on a second section of PHerc1447, with .368 of the points of three published sheets right.
- 11:36 am: every scroll gets the two fits with .25 and .17, and the rule has to hold against the best of the three without our strings as well.

**As it stood before the first score, the rule is met both ways,** with six of seven scrolls and a mean gain of .283 and .273.

**The change at 10:53 am decided that.** Without it we would have fitted only PHerc1447, PHerc0800, PHerc1203 and PHerc0813. Our strings helped on three of these, and since 10:27 am we had asked for four. The mean gain on the four is .304 and .301.

Times are US Eastern and come from our private notes.

**Our count's own test** was scored before the fits of the same scroll, on the same lines. Our numbers alone had to have .60 of all lines right, with at most half the errors of the best round spiral where they have a number, and .60 of the patch points on the number of their patch. A count that fails can still help a fit, as it did on three of four.

## What this does not show

- **It is a local test.** Only patches that lie over another one are scored. The two ends of a line lie one to eight sheets apart. A fit that slips by a turn somewhere loses only the lines that cross that place: in made-up fits, right everywhere but for one such slip, 3 to 4% of them. The scored patches also form 4 to 19 separate groups on a scroll, and no line leads from one group to another. If a whole group is off by a turn, that costs no line at all. So a high score does not say that the count from the core to the outside is right.
- **The ruler and our numbers read the same surface prediction.** A sheet that it lacks is missing in both, and in the tracks as well.
- **Few pairs.** Four of the scrolls have 10 to 17 pairs of patches. Gains there are uncertain, and so is the loss on PHerc0813: its range includes zero. The gain on PHerc1218 falls to .063 if every pair weighs the same.
- **The guesses are not the best possible.** Around another axis the round spiral can do better still: on PHerc0813 it has .740 around a straight axis through the middle of all patches, against .657. But its spacing is picked on the graded lines, which nobody can do on a new scroll. A fit should beat such guesses. None of the 21 fits without our strings beats either of the two on its scroll.
- **One section, and for five of the scrolls one start.** The sections are 576 slices, 5.0 or 5.4 mm. We chose them, before any run, where the largest area of patches lies.

A Mac had fitted the first pair on PHerc0800 before, from the same start. It had .869 with our strings and .419 without them, and the card .870 and .437. The card's scores count, as we had settled before the first one.

## A second start

One start is thin evidence. So a Mac fitted PHerc1447 and PHerc0358 again from another random start (`optimizer_random_seed` 2), everything else the same: the fit with our strings, and of the three without them the one that had been best. On both scrolls that is the one with the factor .17. We took PHerc1447, which has most pairs of patches, and PHerc0358, which comes third. PHerc0800 comes second and had already run on both machines, from the same start. All this was settled after the scores above and before the second start began. We had also settled that we would report it whatever came out, and that it changes no verdict.

| Scroll | Fit | Start 1, on the card | Start 2, on a Mac | Change |
|---|---|---|---|---|
| PHerc1447 | Tracks and our strings | .896 | .893 | −.003 |
|  | Tracks alone, .17 | .267 | .279 | +.012 |
|  | Gain | +.629 | +.614 | −.015 |
| PHerc0358 | Tracks and our strings | .554 | .563 | +.009 |
|  | Tracks alone, .17 | .369 | .359 | −.010 |
|  | Gain | +.185 | +.204 | +.019 |

95% of the draws of the second gain lie between +.529 and +.691 on PHerc1447 and between +.061 and +.363 on PHerc0358.

So on these two scrolls our strings add far more than two starts differ by. A part of these differences can come from the machine. For the other five scrolls we have one start.

## Looked at after the scores

None of this was planned, so it tests nothing. It answers two objections and shows how the fits go wrong.

**“Distance alone does as well.”** From one sheet to the next it does: it has .91 to .99 of these lines. Over four sheets or more it does much worse, and so do our fits on four scrolls:

| Scroll | Our count's own test | Lines over 4 sheets or more | Pairs | **With our strings** | The same, every pair alike | Best fit without them | Round spiral | Distance / 16 | Distance, best divisor |
|---|---|---|---|---|---|---|---|---|---|
| PHerc1447 | passed | 62,301 | 46 | **.899** | .776 | .051 | .392 | .479 | .479 by 16.0 |
| PHerc0800 | passed | 9,045 | 11 | **.828** | .638 | .017 | .430 | .428 | .586 by 14.3 |
| PHerc1545 | passed | 295 | 2 | **.895** | .893 | .000 | .132 | .369 | .708 by 14.1 |
| PHerc0358 | failed | 21,289 | 9 | **.530** | .501 | .004 | .581 | .438 | .559 by 14.7 |
| PHerc1203 | failed | 450 | 1 | **.007** | .007 | .531 | .482 | .680 | .716 by 15.7 |
| PHerc1218 | failed | 918 | 4 | **.015** | .024 | .176 | .350 | .322 | .480 by 13.0 |
| PHerc0813 | failed | 2,139 | 1 | **.000** | .000 | .001 | .459 | .624 | .721 by 16.8 |
| Mean of all seven |  |  |  | **.453** | .406 | .112 | .404 | .477 |  |
| Mean of the three | passed |  |  | **.874** | .769 | .023 | .318 | .425 |  |
| Mean of the other four | failed |  |  | **.138** | .133 | .178 | .468 | .516 |  |

“Best” is picked on just these lines: the fit out of three, and the divisor out of all from 10 to 20 voxels in steps of .1.

- **On three scrolls our fits do worse here than the best one without our strings.** On PHerc1203 they have 3 lines right against 239, on PHerc1218 14 against 162, and on PHerc0813 none against 2. So they are ahead on four of seven, and our rule asks for two thirds.
- **There are few pairs.** PHerc1203 and PHerc0813 have one each. The 295 lines of PHerc1545, 264 of them right, come from two pairs that share a patch. If every pair weighs the same, PHerc0800 falls from .83 to .64, PHerc1447 from .90 to .78, and the mean of all seven from .45 to .41.
- **What we take from it:** on a new scroll we would test the count first. That needs patches that lie over one another, and no fit.

**“The fits without your strings only have the wrong spacing.”** Partly. The first two columns say how many turns a fit has for one sheet, which should be 1. They are the middle of all pairs, those over one sheet included. Where our count passed, the fit without our strings is wound too tightly, with about 1.4. Where it failed, three of our four fits leave out many turns, with .67 to .86. For the other columns we multiplied the radius of every fit by the one factor, .40 to 2.00 in steps of .01, that suits these lines best:

| Scroll | Turns for one sheet, without our strings, same factor | with them | Best fit without them, stretched | Ours as it is | Gain | Ours stretched | Gain |
|---|---|---|---|---|---|---|---|
| PHerc1447 | 1.39 | 1.00 | .485 by .78 | .896 | +.411 | .896 by 1.00 | +.411 |
| PHerc0800 | 1.37 | .93 | .610 by .60 | .870 | +.260 | .873 by 1.02 | +.263 |
| PHerc1545 | 1.37 | .97 | .841 by .76 | .915 | +.074 | .916 by 1.01 | +.075 |
| PHerc0358 | .69 | .86 | .760 by 1.44 | .554 | −.206 | .704 by 1.12 | −.055 |
| PHerc1203 | 1.13 | .94 | .447 by .66 | .643 | +.197 | .646 by 1.03 | +.199 |
| PHerc1218 | 1.02 | .75 | .598 by .86 | .783 | +.185 | .783 by 1.01 | +.185 |
| PHerc0813 | .81 | .67 | .693 by 1.39 | .433 | −.261 | .624 by 1.41 | −.070 |
| Mean | | | .634 | .728 | +.094 | .777 | +.144 |

Ours as they are stay ahead by .05 or more on five scrolls. They fall behind by .206 on PHerc0358 and by .261 on PHerc0813, and the mean gain of .094 is just short of the .10 that our rule asks for. On a new scroll nobody knows these factors. They come from the graded lines. Those in the table lie between .60 and 1.44, and those of all 28 fits between .58 and 1.46.

## The other six

- **PHerc0211** has a published sheet and is in the [main tables](../../README.md).
- **PHerc0125** passed the count's own test, .733 of 123,712 lines, but nothing says in which direction it winds.
- **PHerc0826, PHerc0257 and PHerc0191** have 8, 2 and 2 pairs of patches. The count failed on the first two and passed on the third.
- **PHerc0268** was not counted. Its section would take 42 GB, for four pairs of patches.

## Check it

    python check_prize_scrolls.py

It needs NumPy alone and takes some five seconds. From `turns.npz` it works out the scores of all fits, of the guesses and of our numbers alone, also by sheets apart and by pairs, what our strings add, what the rule says with and without the change at 10:53 am, and what we looked at after the scores. Then it compares this with the pages of every scroll, `-fits.json`, `-later.json` and for PHerc1447 and PHerc0358 `-second-start.json`, to the last digit there. It ends with an error if anything differs, or if a scroll, a fit or a file is missing or is too much. The means and the rule as a whole are on no page, so it only prints them.

**What it does not check:**

- whether `turns.npz` holds what the fits have said, and whether the sheets along the lines are counted right, which needs the surface prediction;
- the share of patch nodes on the usual turn, which stands on the pages and needs all nodes, and where, when and from which start a fit has run;
- `pages/SCROLL-count.txt` and `settings/`, except that all of them are there and nothing else, and that a second start has the settings of the first but for the start;
- the text and the tables of this page, which one has to hold against what it prints.

Tests: `python -m unittest test_check_prize_scrolls`.

| File | What |
|---|---|
| `turns.npz` | Per scroll, at the 297,009 points where a line begins or ends: `places` (z, y, x in voxels of the scan), `patch` and `patches` (its patch, and the names in ATLAS-15k), `FIT/turn` and `FIT/angle` (what a fit says, both in turns), `number` (our turn number, −32768 where there is none). Per line: `ends` (its two points) and `sheets` (how many sheets further out the second one lies). Per section: `center`, `slices` (the last one excluded), `sense` and `catalog` (whether the direction comes from the public catalog) |
| `pages/SCROLL-fits.json` | The scores as written after the fits. The fits are called `with`, `without`, `default` (.25) and `usual` (.17), the round spiral “even spiral, read like a fit”, and the rule above “rule 5”. The “even spiral, in whole numbers” is the one from the count's own test. On PHerc1218 it has .674 here and .677 there, because the count ran in the other direction |
| `pages/SCROLL-later.json` | What was looked at after the scores |
| `pages/SCROLL-second-start.json` | Both starts of PHerc1447 and PHerc0358. Of both saves of the second it also says how many steps and which start they have, when the fit began and when the save was written, and the SHA-256. The fits of the second start are called `with-2` and `usual-2`, in `turns.npz` and in `settings/` as well |
| `pages/SCROLL-count.txt` | The count's own test on all eleven scrolls, passed or failed. PHerc1447-w is a second section of PHerc1447, scored on three published sheets: it failed. PHerc1218 was counted once more in the direction of the catalog before its fits. Its share of right lines, .697, is the same in both. “Counted as” is the direction that we tried first. Where another one turned out to be right, the page says “last step repeated”, and its scores are from the repeated one |
| `settings/SCROLL-FIT.json` | What every fit changes in the defaults of `fit_spiral.py` at commit d8f2247. The direction goes into the fitter's description of the scroll, `spiral-scroll.json` |

| Section | Slices | Voxel, µm | Winds | Spacing factor from our strings | The one the patches ask for | Tracks | Our strings |
|---|---|---|---|---|---|---|---|
| PHerc1447 | 6208 to 6784 | 8.640 | ACW | .1231 | .2092 | 88,915 | 18,190 |
| PHerc0800 | 11712 to 12288 | 8.640 | CW | .1073 | .2030 | 226,704 | 31,092 |
| PHerc0358 | 3840 to 4416 | 9.362 | ACW | .0781 | .2194 | 193,168 | 22,052 |
| PHerc1203 | 14976 to 15552 | 9.362 | CW | .0780 | .1772 | 158,761 | 14,336 |
| PHerc1218 | 14848 to 15424 | 8.640 | CW | .0625 | .1756 | 112,681 | 12,746 |
| PHerc0813 | 11008 to 11584 | 9.362 | CW | .0702 | .1792 | 194,334 | 21,452 |
| PHerc1545 | 13824 to 14400 | 9.362 | ACW | .0553 | .1536 | 133,738 | 14,466 |

Our numbers come from `turn_numbers.py` as of December 29 (commit 34c99b4) with `--level 0 --coarse`, no other setting changed. On six of the seven we left out its last step, the marks `firm`, which takes hours and changes no number. Besides the slices and the spacing factor only the width of the flow field differs between the scrolls (`model_flow_bounds_radius`). It covers the outermost track.

## Whose work this stands on

- **ATLAS-15k** by Samir Lerognon (`Qualzz20/ATLAS-15k` on Hugging Face), MIT license. `turns.npz` holds places of its points and names of its patches.
- **Center lines** of PHerc1447, PHerc1218 and PHerc1545 by [Alexey Drobkov](https://github.com/AlexeyDrobkovStrikesBack/herculaneum-umbilici), MIT license, copyright 2026. Those of the other four, the scans, the surface prediction and the fields are from the open data of the Vesuvius Challenge, which has terms of its own.
- **The fitter and the program for the tracks** are the team's, from [villa](https://github.com/ScrollPrize/villa).
