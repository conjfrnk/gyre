"""Works out the numbers behind README.md again from turns.npz, with NumPy alone, and compares them with pages/.

usage: python check_prize_scrolls.py

turns.npz holds the straight lines between the patches of seven scrolls, how many sheets apart the two ends of each
line are, where they lie, and what every fit says there. From that this program works out the score of every fit, of two
guesses that count nothing and of our numbers by themselves, what our strings add, what the rule says, and what was
looked at only after the scores. Then it compares all of this with the pages that were written when the fits were
scored, to the last digit that stands there. It knows by itself which scrolls, fits and files there have to be. It ends
with an error if anything differs, is missing or is too much, and it always says what it has not checked.
"""

import json
import pathlib
import sys

import numpy as np

HERE = pathlib.Path(__file__).resolve().parent
SCROLLS = "PHerc1447", "PHerc0800", "PHerc0358", "PHerc1203", "PHerc1218", "PHerc0813", "PHerc1545"
COUNTED = *SCROLLS, "PHerc1447-w", "PHerc0125", "PHerc0191", "PHerc0257", "PHerc0826"  # the count was tested there
WITH, WITHOUT = "with", "without"  # tracks and our strings, and tracks alone with the same spacing factor
OTHERS = WITHOUT, "default", "usual"  # all fits without our strings; the last two have the factors .25 and .17
TWICE = {"PHerc1447": "usual", "PHerc0358": "usual"}  # they have a second start: "with", and this one without strings
AGAIN = "-2"  # behind the name of a fit: its second start
SECOND = {"completed_iterations": 3000, "optimizer_random_seed": 2}  # what the save of such a fit has to say
ABOUT = "sense", "catalog", "slices", "center", "patches", "patch", "places", "number", "ends", "sheets"

SPIRAL, WHOLE = "even spiral, read like a fit", "even spiral, in whole numbers"  # what the pages call them
NUMBERS, DISTANCE = "our numbers alone", "straight distance"
GAIN, RANGE, ALIKE = "score", "95% of the draws", "with the same weight for every pair of patches"
ALL, NEAR, LONG = "all lines", "over one sheet", "over 4 sheets or more"
AS_IT_IS = "our fit as it is over the best stretched one without our strings"
BOTH = "our fit stretched over the same"
DIGITS = dict.fromkeys((RANGE, ALIKE, "by sheets apart", "pairs mostly right", "known", "turns for one sheet"), 3)
UNSEEN = "fitted on", "patch nodes on the usual turn", "saves of start 2"  # turns.npz cannot show these
COLUMNS = {WITH: "with", WITHOUT: "without", "default": ".25", "usual": ".17"}
COLUMNS |= {SPIRAL: "round", DISTANCE: "distance", NUMBERS: "numbers"}

WITHIN = 0.5  # turns
SPACINGS = np.arange(6, 60, 0.5)  # voxels from turn to turn of the round spirals that are tried
BEGINNINGS = np.arange(0, 1, 0.1)  # turns by which those in whole numbers are shifted
SMOOTH = 75  # slices: the fitter smooths every center line by a Gaussian of this width
START = 16  # voxels from turn to turn with which the fitter starts (model_initial_dr_per_winding)
FAR = 4  # sheets: lines over so many or more are also looked at alone
DIVISORS = np.arange(100, 201) / 10  # voxels, for plain distance
STRETCHES = np.arange(40, 201) / 100  # factors by which the radius of a fit is multiplied
NONE = -32768  # our number at a point that has none

DRAWS = 10_000  # of whole pairs of patches
USUAL_DRAWS = np.random.default_rng(96).integers(0, 156, 4).tolist() == [129, 113, 126, 114]
DRAWN = 0.01  # how far a range may be off if this version of NumPy draws other pairs

CLEAR = 20  # our strings help or harm on a scroll if they change one line in so many, which is .05
ENOUGH, MEAN = 4, 0.1  # they help in all if they do so on so many scrolls and on two thirds, by so much on average

AGREED = "All scrolls, fits and files are there. The pages agree with turns.npz to the last digit."
NOT_CHECKED = """Not checked:
- whether turns.npz holds what the fits have said, and whether the sheets along the lines are counted right
- on the pages: the share of patch nodes on the usual turn, which needs all nodes, and where, when and from which
  start a fit has run
- pages/*-count.txt and settings/: only that all of them are there and nothing else, and that a second start has the
  settings of the first but for the start
- the text and the tables of README.md"""


def steps(turn, angle, ends):
    """The way from the first end of every line to the second, in turns: (outward, around).

    turn is the radius of every point, counted in turns, and angle its place around the center, in turns that grow on
    the way out. Radius less angle is the same everywhere on one turn. So the ends lie outward less around turns apart.
    A line is short, so the way around is the short one."""
    first, second = ends.T
    return turn[second] - turn[first], (angle[second] - angle[first] + 0.5) % 1 - 0.5


def right(turns, sheets):
    """Which lines have as many turns from end to end as sheets, to within half a turn. A missing turn is wrong."""
    return np.abs(turns - sheets) < WITHIN


def seen_from(line, places, sense):
    """(radius in voxels, angle in turns) of places around a center line. Both are rows of z, y, x."""
    down, across = (places[:, k] - np.interp(places[:, 0], line[:, 0], line[:, k]) for k in (1, 2))
    return np.hypot(down, across), np.arctan2(down if sense == "CW" else -down, across) / (2 * np.pi)


def smoothed(line, low, high):
    """A center line as the fitter smooths it for the slices from low to high. Beyond them the first and the last center
    go on, and the Gaussian is cut off at four times its width."""
    reach, heights = 4 * SMOOTH, np.arange(low, high)
    weights = np.exp(-0.5 * (np.arange(-reach, reach + 1) / SMOOTH) ** 2)
    every = [np.pad(np.interp(heights, line[:, 0], line[:, k]), reach, mode="edge") for k in (1, 2)]
    return np.stack([heights, *(np.convolve(one, weights / weights.sum(), mode="valid") for one in every)], 1)


def most(tried):
    """(value, right or not) of the first value that has most lines right. tried: pairs of these two."""
    return max(tried, key=lambda one: one[1].sum())


def by_pair(hit, pair):
    """The share of right lines, every pair of patches alike."""
    return float((np.bincount(pair, hit) / np.bincount(pair)).mean())


def gain(change, pair):
    """What our strings add to the score, from the change on every line. Lines between the same two patches tend to be
    right or wrong together. So the range comes from drawing whole pairs of patches, as many as there are, 10,000
    times."""
    size, more = np.bincount(pair), np.bincount(pair, change)
    draws = np.random.default_rng(96).integers(0, len(size), (DRAWS, len(size)))
    ends = np.percentile(more[draws].sum(1) / size[draws].sum(1), (2.5, 97.5))
    return {GAIN: float(change.mean()), RANGE: ends.tolist(), ALIKE: float((more / size).mean())}


class Scroll:
    """The lines of one scroll, and which of them every fit, every guess and our numbers have right."""

    def __init__(self, name, stored):
        self.name, self.by_catalog = name, bool(stored["catalog"])
        self.direction = str(stored["sense"]) + (", by the public catalog" if self.by_catalog else "")
        self.slices, self.patches = stored["slices"].tolist(), len(stored["patches"])
        self.ends, self.sheets = stored["ends"].astype(int), stored["sheets"].astype(int)
        first, second = stored["patch"][self.ends].astype(int).T
        self.pair = np.unique(first * (second.max() + 1) + second, return_inverse=True)[1]
        self.some = {ALL: self.sheets != 0, NEAR: np.abs(self.sheets) == 1, LONG: np.abs(self.sheets) >= FAR}

        fits = [what.removesuffix("/turn") for what in stored if what.endswith("/turn")]
        said = {fit: [stored[f"{fit}/{what}"].astype(float) for what in ("turn", "angle")] for fit in fits}
        self.steps = {fit: steps(*one, self.ends) for fit, one in said.items()}
        self.hits = {fit: right(out - around, self.sheets) for fit, (out, around) in self.steps.items()}
        self.best = max(OTHERS, key=lambda fit: self.hits[fit].sum())  # of the fits without our strings
        self.again = sorted((fit for fit in fits if fit.endswith(AGAIN)), key=lambda fit: fit != WITH + AGAIN)

        line, sense, places = stored["center"], str(stored["sense"]), stored["places"].astype(float)
        radius, angle = seen_from(line, places, sense)
        views = (radius, angle), seen_from(smoothed(line, *self.slices), places, sense)
        self.spacing, self.hits[SPIRAL] = most(self.round_spirals(views))
        self.whole_spacing, self.hits[WHOLE] = most(self.whole_spirals(radius, -angle % 1))
        start, stop = self.ends.T
        self.length = np.linalg.norm(places[stop] - places[start], axis=1) * np.sign(radius[stop] - radius[start])
        self.hits[DISTANCE] = right(self.length / START, self.sheets)

        # A number holds from angle 0 to angle 0, so a place lies that many turns out, and further by its angle.
        number = np.where(stored["number"] == NONE, np.nan, stored["number"])
        out, around = steps(number - (-angle % 1), angle, self.ends)
        self.hits[NUMBERS], self.known = right(out - around, self.sheets), np.isfinite(out)

    def round_spirals(self, views):
        """(spacing, right or not) of every round spiral around the centers that give these views (radius, angle)."""
        for radius, angle in views:
            out, around = steps(radius, angle, self.ends)
            yield from ((space, right(out / space - around, self.sheets)) for space in SPACINGS)

    def whole_spirals(self, radius, inward):
        """The same for round spirals that give whole numbers, as our own are. The count's own test has them."""
        start, stop = self.ends.T
        around = np.round(inward[start] - inward[stop])
        for space in SPACINGS:
            for beginning in BEGINNINGS:
                number = np.round(inward + radius / space + beginning)
                yield space, number[stop] - number[start] + around == self.sheets

    def score(self, what, some=ALL):
        """Share of right lines, of all or of some."""
        return float(self.hits[what][self.some[some]].mean())

    def gain(self, without, added=WITH):
        return gain(self.hits[added].astype(float) - self.hits[without], self.pair)

    def verdict(self, without):
        """What the rule says about this scroll."""
        change = CLEAR * (int(self.hits[WITH].sum()) - int(self.hits[without].sum()))
        if change >= len(self.sheets):
            return "help"
        return "harm" if -change >= len(self.sheets) else "make no clear difference"

    def turns_a_sheet(self, fit):
        """How many turns a fit has where there is one sheet: the middle of every pair of patches, and of these the
        middle. More than 1 is wound too tightly."""
        ratio = np.subtract(*self.steps[fit]) / self.sheets
        return float(np.median([np.median(ratio[self.pair == one]) for one in range(self.pair.max() + 1)]))

    def stretched(self, fit):
        """(factor, score) of a fit whose radius is multiplied by the one factor that suits these lines best."""
        out, around = self.steps[fit]
        factor, hit = most((factor, right(factor * out - around, self.sheets)) for factor in STRETCHES)
        return float(factor), float(hit.mean())

    def by_distance(self, some):
        """The scores of plain distance on some lines: over 16 voxels, and over what suits just these lines best."""
        length, sheets = self.length[self.some[some]], self.sheets[self.some[some]]
        divisor, hit = most((divisor, right(length / divisor, sheets)) for divisor in DIVISORS)
        return {
            "divided by 16 voxels": self.score(DISTANCE, some),
            "with the best divisor": float(hit.mean()),
            "best divisor, voxels": float(divisor),
        }

    def shares(self, what):
        """What a page says of a fit, a guess or our numbers."""
        hit, sheets = self.hits[what], np.abs(self.sheets)
        return {
            "right": int(hit.sum()),
            "score": self.score(what),
            "by sheets apart": {str(many): float(hit[sheets == many].mean()) for many in np.unique(sheets)},
            "pairs mostly right": float((np.bincount(self.pair, hit) / np.bincount(self.pair) > 0.5).mean()),
        }

    def fits_page(self):
        """What pages/SCROLL-fits.json has to say, worked out again and not yet rounded."""
        return {
            "scroll": self.name,
            "direction": self.direction,
            "slices": self.slices,
            "patches": self.patches,
            "pairs of patches": int(self.pair.max()) + 1,
            "lines": len(self.sheets),
            "fits": {fit: self.shares(fit) for fit in (WITH, *OTHERS)},
            "beside": {
                NUMBERS: self.shares(NUMBERS) | {"known": float(self.known.mean())},
                SPIRAL: self.shares(SPIRAL) | {"voxels a turn": float(self.spacing)},
                WHOLE: self.shares(WHOLE) | {"voxels a turn": float(self.whole_spacing)},
            },
            "gain of our strings over": {fit: self.gain(fit) for fit in OTHERS},
            "by rule 5 our strings": self.verdict(WITHOUT),
            f"by rule 5 against the best without them, {self.best}": self.verdict(self.best),
        }

    def later_page(self):
        """The same for pages/SCROLL-later.json, which has what was looked at after the scores."""
        long, everyone = self.some[LONG], (WITH, *OTHERS, SPIRAL, DISTANCE)
        pair = np.unique(self.pair[long], return_inverse=True)[1]
        stretched = {fit: self.stretched(fit) for fit in (WITH, *OTHERS)}
        strongest = max(stretched[fit][1] for fit in OTHERS)
        return {
            "scroll": self.name,
            DISTANCE: {some: self.by_distance(some) for some in self.some},
            "stretched": {fit: {"factor": factor, "score": score} for fit, (factor, score) in stretched.items()},
            AS_IT_IS: self.score(WITH) - strongest,
            BOTH: stretched[WITH][1] - strongest,
            "turns for one sheet": {fit: self.turns_a_sheet(fit) for fit in (WITH, *OTHERS)},
            f"lines {LONG}": {
                "lines": len(pair),
                "pairs of patches": int(pair.max()) + 1,
                "right": {what: int(self.hits[what][long].sum()) for what in everyone},
                "score": {what: self.score(what, LONG) for what in everyone},
                ALIKE: {what: by_pair(self.hits[what][long], pair) for what in everyone},
            },
        }

    def second_page(self):
        """The same for pages/SCROLL-second-start.json: the fit with our strings and the best one without them."""
        first = [fit.removesuffix(AGAIN) for fit in self.again]
        starts = {"start 1, on a rented card": first, "start 2, on a Mac": self.again}
        pages = {start: {fit: self.shares(fit) for fit in fits} for start, fits in starts.items()}
        for start, (added, without) in starts.items():
            pages[start]["gain of our strings"] = self.gain(without, added)
        return {"scroll": self.name, "lines": len(self.sheets)} | pages

    def pages(self):
        """{kind of page: what it has to say}."""
        second = {"second-start": self.second_page()} if self.again else {}
        return {"fits": self.fits_page(), "later": self.later_page()} | second

    def stand_ins(self, page):
        """What speaks against the fits of the second start being what they say: the page does not have a save with all
        steps and start 2 for each of them, another fit of this scroll has the same turns, or it is the wrong pair."""
        pair = [WITH + AGAIN, self.best + AGAIN]
        found = [] if self.again == pair else [f"the second start has {self.again}, not {pair}"]
        for fit in self.again:
            save = page.get("saves of start 2", {}).get(fit, {})
            wrong = (what for what in SECOND if save.get(what) != SECOND[what])
            found += [f"{fit}: {what} is {save.get(what)}, not {SECOND[what]}" for what in wrong]
            twins = (one for one in self.steps if one != fit and np.array_equal(self.steps[one][0], self.steps[fit][0]))
            found += [f"{fit}: the same turns as {one}" for one in twins]
        return found


def as_written(value, digits=4):
    """A page with its numbers rounded as they are in pages/."""
    if isinstance(value, dict):
        return {key: as_written(one, DIGITS.get(key, digits)) for key, one in value.items()}
    if isinstance(value, list):
        return [as_written(one, digits) for one in value]
    return round(value, digits) if isinstance(value, float) else value


def seen(page):
    """A page without what turns.npz cannot show."""
    return {key: seen(one) for key, one in page.items() if key not in UNSEEN} if isinstance(page, dict) else page


def differences(found, page, where):
    """Everything in which a page differs from what was worked out here, and what only one of the two has."""
    if isinstance(found, dict) and isinstance(page, dict):
        lines = [f"{where}, {key}: only on the page" for key in page if key not in found]
        lines += [f"{where}, {key}: not on the page" for key in found if key not in page]
        both = (differences(found[key], page[key], f"{where}, {key}") for key in found if key in page)
        return lines + [line for some in both for line in some]
    same = found == page
    if RANGE in where and not USUAL_DRAWS and np.shape(found) == np.shape(page):
        same = np.allclose(found, page, rtol=0, atol=DRAWN)
    return [] if same else [f"{where}: {found} here, {page} on the page"]


def out_of_place(there, wanted, where):
    """What is missing, and what is too much."""
    missing = [f"{name} is missing {where}" for name in sorted(wanted - there)]
    return missing + [f"{name} is too much {where}" for name in sorted(there - wanted)]


def strangers(names):
    """What is missing among the arrays of turns.npz, in pages/ and in settings/, or is too much there."""
    fits = {scroll: [WITH, *OTHERS] for scroll in SCROLLS}
    pages = {scroll: ["fits", "later"] for scroll in SCROLLS}
    for scroll in set(SCROLLS) & set(TWICE):
        fits[scroll] += [WITH + AGAIN, TWICE[scroll] + AGAIN]
        pages[scroll] += ["second-start"]
    arrays = {f"{scroll}/{what}" for scroll in SCROLLS for what in ABOUT}
    arrays |= {f"{scroll}/{fit}/{what}" for scroll in SCROLLS for fit in fits[scroll] for what in ("turn", "angle")}
    files = {f"pages/{scroll}-{kind}.json" for scroll in SCROLLS for kind in pages[scroll]}
    files |= {f"pages/{scroll}-count.txt" for scroll in COUNTED}
    files |= {f"settings/{scroll}-{fit}.json" for scroll in SCROLLS for fit in fits[scroll]}
    there = [file for part in ("pages", "settings") for file in (HERE / part).rglob("[!.]*") if file.is_file()]
    there = {file.relative_to(HERE).as_posix() for file in there}
    return out_of_place(set(names), arrays, "in turns.npz") + out_of_place(there, files, "beside it")


def other_settings(one):
    """In what the settings of a second start differ from those of the first, besides the start itself."""
    found = []
    for fit in one.again:
        files = (HERE / f"settings/{one.name}-{what}.json" for what in (fit.removesuffix(AGAIN), fit))
        first, second = (json.loads(file.read_text()) for file in files)
        first["optimizer_random_seed"] = SECOND["optimizer_random_seed"]
        other = (what for what in sorted(first | second) if first.get(what) != second.get(what))
        found += [f"settings of {fit}: {what} is {second.get(what)}, not {first.get(what)}" for what in other]
    return found


def compared(scrolls):
    """Everything in which the pages differ from what was worked out here."""
    found = []
    for one in scrolls:
        for kind, page in one.pages().items():
            stored = json.loads((HERE / f"pages/{one.name}-{kind}.json").read_text())
            found += differences(as_written(page), seen(stored), f"{one.name}, {kind}")
            if kind == "second-start":
                found += [f"{one.name}, {kind}: {line}" for line in one.stand_ins(stored) + other_settings(one)]
    return found


def row(values, form="9.3f"):
    return "".join(f"{value:{form}}" for value in values)


def together(scrolls, names):
    """The share of right lines of all scrolls as one. names: the fit or guess that is asked for on each."""
    right = sum(int(one.hits[name].sum()) for one, name in zip(scrolls, names))
    return right / sum(len(one.sheets) for one in scrolls)


def show(scrolls):
    """The table: a row for every scroll, one for the means and one for all lines together. Our gain stands there over
    the fit with the same factor and over the best without our strings."""
    print(f"{'':28}{row(COLUMNS.values(), '>9')}     gain  95% of the draws  pairs alike  over best  pairs alike")
    scores, gains = [], []
    for one in scrolls:
        over, best = one.gain(WITHOUT), one.gain(one.best)
        low, high = over[RANGE]
        scores.append([*map(one.score, COLUMNS)])
        gains.append([over[GAIN], over[ALIKE], best[GAIN], best[ALIKE]])
        first = f"{one.name:10}{one.pair.max() + 1:4} pairs {len(one.sheets):7}"
        print(first + row(scores[-1]) + gained(*gains[-1], f"{low:+.3f} to {high:+.3f}"))
    print(f"{'mean':28}{row(np.mean(scores, axis=0))}{gained(*np.mean(gains, axis=0))}")
    print(f"{'all lines together':28}{row(together(scrolls, [what] * len(scrolls)) for what in COLUMNS)}")
    best = together(scrolls, [one.best for one in scrolls])
    mean = np.mean([one.score(one.best) for one in scrolls])
    print(f"The best of the three without our strings has {mean:.3f} on average and {best:.3f} of all lines together.")


def gained(over, alike, best, best_alike, draws=""):
    return f"{over:+9.3f}{draws:>18}{alike:+13.3f}{best:+11.3f}{best_alike:+13.3f}"


def ruled(gains, helped):
    """Whether our strings help on the prize scrolls as a whole, from the gain on every scroll and on how many they
    help. A mean gain just on the limit is enough, whatever its last bit."""
    return bool(helped >= ENOUGH and 3 * helped >= 2 * len(gains) and np.mean(gains) > MEAN - 1e-9)


def tell(scrolls):
    """What the rule says, against the fit with the same spacing factor and against the best without our strings."""
    for against, best in (("the fit with the same factor", False), ("the best of the three without them", True)):
        fits = {one: one.best if best else WITHOUT for one in scrolls}
        verdicts = {one.name: one.verdict(fit) for one, fit in fits.items()}
        gains = [one.gain(fit)[GAIN] for one, fit in fits.items()]
        helped, harmed = ([name for name in verdicts if verdicts[name] == said] for said in ("help", "harm"))
        print(
            f"Against {against} our strings help on {len(helped)} of {len(fits)} scrolls and harm on "
            f"{', '.join(harmed) or 'none'}. The mean gain is {np.mean(gains):+.3f}. "
            f"The rule is {'met' if ruled(gains, len(helped)) else 'NOT met'}."
        )


def look_later(scrolls):
    """What was looked at after the scores. It has no say. "best" is the best fit without our strings on these lines."""
    print("\nLOOKED AT AFTER THE SCORES")
    print(f"{'':10}turns for one sheet   over 1 sheet   over {FAR} sheets or more{'':17}pairs alike")
    print(f"{'':10}{row(('with', 'without'), '>9')}{'distance':>15}{'':21}", end="")
    print(f"{row(('with', 'with', 'best', 'round', 'distance'), '>9')}   the best divisor")
    pages, rows = {one.name: one.later_page() for one in scrolls}, []
    for name, page in pages.items():
        long, far = page[f"lines {LONG}"], page[DISTANCE][LONG]
        score = long["score"]
        best = max(score[fit] for fit in OTHERS)
        rows.append([score[WITH], long[ALIKE][WITH], best, score[SPIRAL], score[DISTANCE]])
        print(
            f"{name:10}{row((page['turns for one sheet'][fit] for fit in (WITH, WITHOUT)), '9.2f')}"
            f"{page[DISTANCE][NEAR]['divided by 16 voxels']:15.3f}"
            f"{long['pairs of patches']:8} pairs {long['lines']:6}{row(rows[-1])}"
            f"{far['with the best divisor']:9.3f} by {far['best divisor, voxels']:.1f}"
        )
    print(f"{'mean':64}{row(np.mean(rows, axis=0))}")
    print("\nEvery fit stretched by the one factor that suits these lines best")
    print(f"{'':10}without our strings   with them   gain of ours as it is   gain of ours stretched")
    rows = []
    for name, page in pages.items():
        stretched = page["stretched"]
        best = max(OTHERS, key=lambda fit: stretched[fit]["score"])
        rows.append([stretched[best]["score"], stretched[WITH]["score"], page[AS_IT_IS], page[BOTH]])
        names = (f"{stretched[fit]['score']:.3f} by {stretched[fit]['factor']:.2f}" for fit in (best, WITH))
        print(f"{name:10}{row(names, '>16')}{page[AS_IT_IS]:+20.3f}{page[BOTH]:+25.3f}")
    without, ours, *gains = np.mean(rows, axis=0)
    print(f"{'mean':10}{without:8.3f}{ours:16.3f}{gains[0]:+28.3f}{gains[1]:+25.3f}")
    print("Ours is ahead by .05 or more on {} and {} of them.".format(*(np.sum(np.array(rows)[:, 2:] >= 0.05, axis=0))))


def show_again(scrolls):
    """Both starts of the scrolls that have a second one, side by side. It has no say."""
    again = [one for one in scrolls if one.again]
    if again:
        print(f"\nA SECOND START, which changes no verdict\n{'':20}start 1  start 2   change")
    for one in again:
        first = [fit.removesuffix(AGAIN) for fit in one.again]
        starts = [[one.score(added), one.score(without)] for added, without in (first, one.again)]
        starts = [[*scores, scores[0] - scores[1]] for scores in starts]
        for name, form, *both in zip((*map(COLUMNS.get, first), "gain"), ("9.3f", "9.3f", "+9.3f"), *starts):
            print(f"{one.name:10}{name:8}{row(both, form)}{both[1] - both[0]:+9.3f}")
        low, high = one.gain(*one.again[::-1])[RANGE]
        print(f"{'':10}95% of the draws of the second gain: {low:+.3f} to {high:+.3f}")


def scrolls_in(stored):
    """The seven scrolls, each with its part of turns.npz. The arrays there are called SCROLL/WHAT."""
    parts = {name: {} for name in SCROLLS}
    for key, array in stored.items():
        name, what = key.split("/", 1)
        parts[name][what] = array
    return [Scroll(name, part) for name, part in parts.items()]


def main():
    with np.load(HERE / "turns.npz") as arrays:
        stored = dict(arrays)
    wrong = strangers(stored)
    if not wrong:
        scrolls = scrolls_in(stored)
        show(scrolls)
        print("\nTHE RULE as it stood before the first score")
        tell(scrolls)
        print(
            "\nTHE RULE without the change at 10:53 am, so with no scroll whose direction only the public catalog gives"
        )
        tell([one for one in scrolls if not one.by_catalog])
        look_later(scrolls)
        show_again(scrolls)
        wrong = compared(scrolls)
    print("\n" + ("\n".join(wrong) or AGREED), end="\n\n")
    if not USUAL_DRAWS:
        print(f"This version of NumPy draws other pairs. So the 95% ranges were compared only to within {DRAWN}.")
    print(NOT_CHECKED)
    sys.exit(bool(wrong))


if __name__ == "__main__":
    main()
