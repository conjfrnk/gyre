"""Tests of check_prize_scrolls.py on a made-up scroll, on this folder, and on copies of it with something wrong.

python -m unittest test_check_prize_scrolls         some ten seconds
"""

import contextlib
import io
import json
import pathlib
import shutil
import tempfile
import unittest
import unittest.mock

import check_prize_scrolls as check
import numpy as np

SPACING = 19  # voxels from turn to turn
FIRST, PATCHES, NODES = 5, 31, 10  # turn of the first patch, patches, points on each
LINE = np.array([[0, 500, 400], [1000, 560, 430]], float)  # the center line, which runs at a slant
SMALL = "PHerc0813", "PHerc1545"  # for copies of the folder: the one that was harmed, and one that the catalog let in
TWICE = "PHerc0358"  # it has a second start


def made_up(sense="CW", straight=False):
    """What turns.npz holds of a round scroll. It has a patch on each of 31 turns, one over the other where the angle
    passes zero, and lines from every patch to all others, half of them stored from the outside in. The fit with our
    strings is right everywhere. The one without them has 1.4 turns for every sheet, and the other two have all patches
    on the same turn. straight: every line leads straight away from the center."""
    chance = np.random.default_rng(1)
    patch = np.repeat(np.arange(PATCHES), NODES)
    many = NODES if straight else len(patch)
    angle, height = (np.resize(chance.uniform(*some, many), len(patch)) for some in ((-0.02, 0.02), (300, 700)))
    turn = FIRST + patch + angle
    down, across = np.sin(2 * np.pi * angle) * (1 if sense == "CW" else -1), np.cos(2 * np.pi * angle)
    center = np.stack([np.interp(height, LINE[:, 0], LINE[:, k]) for k in (1, 2)])
    one, other = np.triu_indices(PATCHES, 1)
    ends = np.stack([(k[:, None] * NODES + np.arange(NODES)).ravel() for k in (one, other)], 1)
    sheets, inward = np.repeat(other - one, NODES), np.arange(len(ends)) % 2 == 1
    ends[inward], sheets[inward] = ends[inward, ::-1], -sheets[inward]
    return {
        "sense": np.array(sense),
        "catalog": np.array(False),
        "slices": np.array([200, 776]),
        "center": LINE,
        "patches": np.arange(PATCHES).astype(str),
        "patch": patch.astype(np.uint16),
        "places": np.stack([height, *(center + turn * SPACING * np.stack([down, across]))], 1),
        "number": (FIRST + patch + (angle > 0)).astype(np.int16),
        "ends": ends.astype(np.uint32),
        "sheets": sheets.astype(np.int8),
        **{f"{fit}/angle": angle % 1 for fit in ("with", "without", "default", "usual")},
        **{"with/turn": turn, "without/turn": 1.4 * turn, "default/turn": 0 * turn, "usual/turn": 0 * turn},
    }


def scroll(stored):
    return check.Scroll("made up", stored)


class Lines(unittest.TestCase):
    def right(self, turn, angle, sheets):
        out, around = check.steps(np.array(turn), np.array(angle), np.array([[0, 1]]))
        return bool(check.right(out - around, sheets)[0])

    def test_short_way(self):
        """A sheet that passes angle zero goes on: its radius grows with the angle, though the angle begins again."""
        self.assertTrue(self.right([5.98, 6.03], [0.98, 0.03], 0))
        self.assertFalse(self.right([5.98, 5.03], [0.98, 0.03], 0))

    def test_half_a_turn(self):
        """Exactly half a turn off is wrong."""
        self.assertFalse(self.right([5, 6.5], [0, 0], 1))
        self.assertTrue(self.right([5, 6.4375], [0, 0], 1))

    def test_no_turn(self):
        self.assertFalse(self.right([5, np.nan], [0, 0], 1))


class Center(unittest.TestCase):
    def test_smoothed(self):
        """One slice whose center lies a voxel off becomes a Gaussian over 75 slices."""
        heights = np.arange(1801.0)
        line = np.stack([heights, heights == 900, 0 * heights + 7], 1)
        smooth = check.smoothed(line, 0, 1801)
        highest = 1 / (75 * np.sqrt(2 * np.pi))
        np.testing.assert_allclose(smooth[[900, 975], 1], [highest, highest * np.exp(-0.5)], rtol=1e-3)
        np.testing.assert_allclose(smooth[:, 2], 7)


class MadeUp(unittest.TestCase):
    def test_scores(self):
        """For both directions: the fit that is right, the numbers and the round spirals with the true spacing have
        every line. In whole numbers 18.5 voxels do as well as 19 and are tried first. A fit with 1.4 turns for a sheet
        is right only from one sheet to the next."""
        for sense in ("CW", "ACW"):
            one = scroll(made_up(sense))
            for what in ("with", check.NUMBERS, check.SPIRAL, check.WHOLE):
                self.assertEqual(one.score(what), 1, (sense, what))
            self.assertEqual((one.spacing, one.whole_spacing), (SPACING, SPACING - 0.5))
            self.assertEqual((one.score("without"), one.score("default")), ((np.abs(one.sheets) == 1).mean(), 0))
            self.assertEqual((one.score("with", check.LONG), one.score("without", check.LONG)), (1, 0))
            self.assertEqual(one.best, "without")
            self.assertAlmostEqual(one.turns_a_sheet("with"), 1)
            self.assertAlmostEqual(one.turns_a_sheet("without"), 1.4, places=2)

    def test_numbers(self):
        """A patch with numbers one turn off has all its lines wrong, and so has one without numbers."""
        for wrong, known in ((lambda number: number + 1, True), (lambda number: 0 * number + check.NONE, False)):
            stored = made_up()
            some = stored["patch"] == 3
            stored["number"][some] = wrong(stored["number"][some])
            one = scroll(stored)
            touched = some[one.ends].any(1)
            np.testing.assert_array_equal(one.hits[check.NUMBERS], ~touched)
            np.testing.assert_array_equal(one.known, known | ~touched)

    def test_distance(self):
        """Turns lie 19 voxels apart. So a line over one or two sheets is right by its length over 16 voxels, one over
        three is not, whichever way it is stored. The least divisor that serves 30 sheets as well is 18.7."""
        for sense in ("CW", "ACW"):
            one = scroll(made_up(sense, straight=True))
            np.testing.assert_array_equal(one.hits[check.DISTANCE], np.abs(one.sheets) <= 2)
            found = one.later_page()[check.DISTANCE]
            self.assertEqual([found[some]["divided by 16 voxels"] for some in (check.NEAR, check.LONG)], [1, 0])
            self.assertEqual(found[check.ALL]["best divisor, voxels"], 18.7)
            self.assertEqual(found[check.ALL]["with the best divisor"], 1)

    def test_stretched(self):
        """A fit that has 1.4 turns for every sheet and no other fault is right everywhere once its radius is multiplied
        by .71 or .72. The first of them is taken."""
        one = scroll(made_up())
        self.assertEqual(one.stretched("without"), (0.71, 1))
        page = one.later_page()
        self.assertEqual((page[check.AS_IT_IS], page[check.BOTH]), (0, 0))
        self.assertEqual(page["stretched"]["default"]["score"], 0)

    def test_every_pair_alike(self):
        """Three right lines of four between two patches and one wrong line between two others: .6 of all, .375 by
        pairs."""
        self.assertEqual(check.by_pair(np.array([1, 1, 0, 1, 0]), np.array([0, 0, 1, 0, 0])), 0.375)

    def test_together(self):
        """All lines of two scrolls count alike, so the one with more lines weighs more than in the mean."""
        one, other = scroll(made_up()), scroll(made_up())
        one.sheets, one.hits = np.ones(4), {"with": np.array([1, 1, 1, 0])}
        other.sheets, other.hits = np.ones(1), {"without": np.array([0])}
        self.assertEqual(check.together([one, other], ["with", "without"]), 0.6)

    def test_second_start(self):
        """Two more fits do not change the first page, and the one with our strings comes first on the second."""
        stored = made_up()
        first = scroll(stored)
        self.assertEqual((first.again, list(first.pages())), ([], ["fits", "later"]))
        for fit in ("without", "with"):
            stored |= {f"{fit}-2/{what}": stored[f"{fit}/{what}"] for what in ("turn", "angle")}
        both = scroll(stored)
        self.assertEqual(both.fits_page(), first.fits_page())
        self.assertEqual(both.again, ["with-2", "without-2"])
        page = both.second_page()
        for start in ("start 1, on a rented card", "start 2, on a Mac"):
            gains = page[start]["gain of our strings"], first.fits_page()["gain of our strings over"]["without"]
            self.assertEqual(*gains)

    def test_stand_ins(self):
        """A second start needs saves of its own on the page, with all steps and start 2, turns of its own, and the fit
        that was the best without our strings."""
        stored = made_up()
        for fit, more in (("with", 0.01), ("without", 0.02)):
            stored |= {f"{fit}-2/turn": stored[f"{fit}/turn"] * (1 + more), f"{fit}-2/angle": stored[f"{fit}/angle"]}
        saves = {"with-2": check.SECOND, "without-2": check.SECOND}
        self.assertEqual(scroll(stored).stand_ins({"saves of start 2": saves}), [])
        self.assertEqual(len(scroll(stored).stand_ins({})), 4)
        for change, why in (
            ({"optimizer_random_seed": 1}, "with-2: optimizer_random_seed is 1, not 2"),
            ({"completed_iterations": 1000}, "with-2: completed_iterations is 1000, not 3000"),
        ):
            page = {"saves of start 2": saves | {"with-2": check.SECOND | change}}
            self.assertEqual(scroll(stored).stand_ins(page), [why])
        copied = stored | {"with-2/turn": stored["with/turn"]}
        self.assertEqual(scroll(copied).stand_ins({"saves of start 2": saves}), ["with-2: the same turns as with"])
        other = {key.replace("without-2", "usual-2"): value for key, value in stored.items()}
        self.assertIn("not ['with-2', 'without-2']", scroll(other).stand_ins({"saves of start 2": saves})[0])


class Pages(unittest.TestCase):
    def test_to_the_last_digit(self):
        """A page agrees with itself. One that is off in its last digit, that lacks something or that has too much does
        not, and every such thing is told."""
        found = check.as_written(scroll(made_up()).fits_page())
        page = json.loads(json.dumps(found))
        self.assertEqual(check.differences(found, page, "made up"), [])
        page["fits"]["with"]["right"] -= 1
        page["gain of our strings over"]["without"]["score"] += 0.0001
        page["more"] = "nothing"
        del page["beside"]
        told = check.differences(found, page, "made up")
        self.assertEqual(told[:2], ["made up, more: only on the page", "made up, beside: not on the page"])
        self.assertEqual(len(told), 4, told)

    def test_rounding(self):
        value = 0.123456
        page = {"score": value, "by sheets apart": {"1": value}, check.RANGE: [value], "right": 7, "known": value}
        wanted = {"score": 0.1235, "by sheets apart": {"1": 0.123}, check.RANGE: [0.123], "right": 7, "known": 0.123}
        self.assertEqual(check.as_written(page), wanted)

    def test_other_draws(self):
        """With a NumPy that draws other pairs a range may be off by .01, and nothing else."""
        found = {check.RANGE: [0.1, 0.2], "score": 0.1}
        near, far = ({check.RANGE: [0.1, 0.2 + more], "score": 0.1} for more in (0.009, 0.011))
        with unittest.mock.patch.object(check, "USUAL_DRAWS", False):
            self.assertEqual(check.differences(found, near, ""), [])
            self.assertEqual(len(check.differences(found, far, "")), 1)
            self.assertEqual(len(check.differences(found, near | {"score": 0.101}, "")), 1)
        self.assertEqual(len(check.differences(found, near, "")), 1)


class Rule(unittest.TestCase):
    def test_scroll(self):
        """Of 100 lines five more are a help, four more are not clear, and five fewer are harm."""
        one = scroll(made_up())
        one.sheets = np.zeros(100)
        for without, said in ((45, "help"), (46, "make no clear difference"), (55, "harm")):
            one.hits = {"with": np.arange(100) < 50, "without": np.arange(100) < without}
            self.assertEqual(one.verdict("without"), said)

    def test_all(self):
        """At least four scrolls, two thirds of all, and .10 on average."""
        self.assertTrue(check.ruled([0.1] * 6, 4))
        self.assertFalse(check.ruled([0.1] * 7, 4))
        self.assertFalse(check.ruled([0.1] * 3, 3))
        self.assertFalse(check.ruled([0.09] * 6, 6))

    def test_gain(self):
        """Ten lines of one pair become right and ninety of another stay as they are."""
        found = check.gain(np.repeat([1.0, 0.0], [10, 90]), np.repeat([0, 1], [10, 90]))
        self.assertAlmostEqual(found[check.GAIN], 0.1)
        self.assertAlmostEqual(found[check.ALIKE], 0.5)
        self.assertEqual(found[check.RANGE], [0, 1])  # both pairs are drawn from the same one half of the time


class Copied(unittest.TestCase):
    """What the tests of the whole program need: a copy of this folder with some of its scrolls."""

    scrolls = SMALL

    @classmethod
    def setUpClass(cls):
        with np.load(check.HERE / "turns.npz") as arrays:
            cls.stored = {name: arrays[name] for name in arrays.files if name.startswith(cls.scrolls)}

    def setUp(self):
        place = tempfile.TemporaryDirectory()
        self.addCleanup(place.cleanup)
        self.folder = pathlib.Path(place.name)
        for part in ("pages", "settings"):
            (self.folder / part).mkdir()
            for name in self.scrolls:
                for file in (check.HERE / part).glob(f"{name}-*"):
                    shutil.copy(file, self.folder / part)
        self.pack(self.stored)

    def pack(self, stored):
        np.savez(self.folder / "turns.npz", **stored)

    def change(self, name, *keys, to):
        """Puts another value into a file, or takes one away if it is to be None."""
        file = self.folder / f"{name}.json"
        page = one = json.loads(file.read_text())
        *way, last = keys
        for key in way:
            one = one[key]
        one[last] = to
        if to is None:
            del one[last]
        file.write_text(json.dumps(page))

    def stored_page(self, name):
        return json.loads((self.folder / f"{name}.json").read_text())

    def told(self):
        """(exit code, what the program says after its tables)."""
        said, here = io.StringIO(), {"HERE": self.folder, "SCROLLS": self.scrolls, "COUNTED": self.scrolls}
        with unittest.mock.patch.multiple(check, **here), contextlib.redirect_stdout(said):
            with self.assertRaises(SystemExit) as end:
                check.main()
        before = said.getvalue().partition(check.NOT_CHECKED)[0]
        self.assertNotEqual(before, said.getvalue(), "it does not say what it has not checked")
        return int(end.exception.code), before.strip().split("\n\n")[-1]

    def refused(self, *words, lines=1):
        code, said = self.told()
        self.assertEqual((code, len(said.splitlines())), (1, lines), said)
        for word in words:
            self.assertIn(word, said)


class Folder(Copied):
    """A review has fooled an earlier version of the program with changes like these."""

    def test_as_it_is(self):
        code, said = self.told()
        self.assertEqual((code, said), (0, check.AGREED))

    def test_scroll_dropped(self):
        """The scroll that was harmed is gone, from turns.npz alone and then everywhere."""
        self.pack({name: one for name, one in self.stored.items() if not name.startswith(SMALL[0])})
        self.refused(f"{SMALL[0]}/with/turn is missing in turns.npz", lines=18)
        for file in self.folder.glob(f"*/{SMALL[0]}*"):
            file.unlink()
        self.refused(f"pages/{SMALL[0]}-fits.json is missing beside it", lines=25)

    def test_what_a_section_is(self):
        """The direction is no longer said to come from the catalog, it is another one, or the slices are others."""
        name = SMALL[1]
        self.pack(self.stored | {f"{name}/catalog": np.array(False)})
        self.refused(f"{name}, fits, direction: ACW here, ACW, by the public catalog on the page")
        for what, other in (("sense", np.array("CW")), ("slices", self.stored[f"{name}/slices"] + 64)):
            self.pack(self.stored | {f"{name}/{what}": other})
            code, said = self.told()
            self.assertEqual(code, 1)
            self.assertIn(f"{name}, fits, {'direction' if what == 'sense' else what}: ", said)

    def test_numbers_on_a_page(self):
        """No line right for the spiral, a score for one number of sheets, the last digits of a score, and a bound."""
        page = json.loads((self.folder / f"pages/{SMALL[0]}-fits.json").read_text())
        score, bounds = page["fits"]["with"]["score"], page["gain of our strings over"]["without"][check.RANGE]
        farthest = max(page["fits"]["without"]["by sheets apart"], key=int)
        for keys, to in (
            (("beside", check.SPIRAL, "right"), 0),
            (("fits", "without", "by sheets apart", farthest), 1.0),
            (("fits", "with", "score"), round(score + 0.0005, 4)),
            (("gain of our strings over", "without", check.RANGE), [round(bounds[0] + 0.009, 3), bounds[1]]),
            (("by rule 5 our strings",), "help"),
        ):
            with self.subTest(keys):
                self.change(f"pages/{SMALL[0]}-fits", *keys, to=to)
                self.refused(", ".join(keys))
                (self.folder / f"pages/{SMALL[0]}-fits.json").write_text(json.dumps(page))

    def test_missing_on_a_page_or_too_much(self):
        self.change(f"pages/{SMALL[0]}-later", "stretched", "usual", to=None)
        self.change(f"pages/{SMALL[1]}-fits", "fits", "with-3", to={"score": 1.0})
        self.refused("later, stretched, usual: not on the page", "fits, fits, with-3: only on the page", lines=2)

    def test_files(self):
        """A second start on a page that turns.npz knows nothing of, a file too much, and one too few."""
        page = self.folder / f"pages/{SMALL[0]}-second-start.json"
        page.write_text("{}")
        self.refused(f"pages/{page.name} is too much beside it")
        page.unlink()
        (self.folder / "settings/more.json").write_text("{}")
        (self.folder / f"pages/{SMALL[1]}-count.txt").unlink()
        self.refused("settings/more.json is too much", f"pages/{SMALL[1]}-count.txt is missing", lines=2)

    def test_one_start_too_much(self):
        """A scroll that has only one start gets a fit of another one."""
        more = {f"{SMALL[0]}/with-2/{what}": self.stored[f"{SMALL[0]}/with/{what}"] for what in ("turn", "angle")}
        self.pack(self.stored | more)
        self.refused(f"{SMALL[0]}/with-2/turn is too much in turns.npz", lines=2)

    def test_this_folder(self):
        """All seven scrolls are there, and turns.npz agrees with all their pages."""
        with np.load(check.HERE / "turns.npz") as arrays:
            stored = dict(arrays)
        self.assertEqual(check.strangers(stored), [])
        self.assertEqual(check.compared(check.scrolls_in(stored)), [])


class SecondStart(Copied):
    """Nothing gets through as a second start that is not one."""

    scrolls = TWICE, SMALL[0]

    def test_as_it_is(self):
        self.assertEqual(self.told(), (0, check.AGREED))

    def test_dropped(self):
        """The second start is gone, from turns.npz alone and then everywhere."""
        self.pack({name: one for name, one in self.stored.items() if "-2/" not in name})
        self.refused(f"{TWICE}/usual-2/turn is missing in turns.npz", lines=4)
        for file in (*self.folder.glob("pages/*-second-start.json"), *self.folder.glob("settings/*-2.json")):
            file.unlink()
        self.refused(f"pages/{TWICE}-second-start.json is missing beside it", lines=7)

    def test_first_start_again(self):
        """The turns are those of the first start."""
        again = {f"{TWICE}/with-2/{what}": self.stored[f"{TWICE}/with/{what}"] for what in ("turn", "angle")}
        self.pack(self.stored | again)
        code, said = self.told()
        self.assertEqual(code, 1)
        self.assertIn("with-2: the same turns as with", said)

    def test_other_marks(self):
        """The page has another start for a save, a score is off in its last digit, or a setting is another one."""
        page = f"pages/{TWICE}-second-start"
        self.change(page, "saves of start 2", "with-2", "optimizer_random_seed", to=1)
        self.refused("with-2: optimizer_random_seed is 1, not 2")
        self.change(page, "saves of start 2", "with-2", "optimizer_random_seed", to=2)
        score = self.stored_page(page)["start 2, on a Mac"]["with-2"]["score"]
        self.change(page, "start 2, on a Mac", "with-2", "score", to=round(score + 0.0001, 4))
        self.refused("start 2, on a Mac, with-2, score")
        self.change(page, "start 2, on a Mac", "with-2", "score", to=score)
        self.change(f"settings/{TWICE}-with-2", "optimizer_num_training_steps", to=6000)
        self.refused("settings of with-2: optimizer_num_training_steps is 6000, not 3000")


if __name__ == "__main__":
    unittest.main()
