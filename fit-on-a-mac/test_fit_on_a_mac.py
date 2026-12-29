"""Run python -m unittest test_fit_on_a_mac. A stand-in takes the place of the fitter."""

import contextlib
import io
import os
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import fit_on_a_mac

# Adds 1 to a number at every step, saves like the fitter, and once reports a cut-off and goes on
# with a spoiled number.
FITTER = """
import os, pathlib, time
import fit_session
folder = pathlib.Path(os.environ["FIT_SPIRAL_RUN_DIR"])
before = os.environ.get("FIT_SPIRAL_RESUME_PATH")
step = value = int(pathlib.Path(before).read_text()) if before else 0
spoiled = folder / "spoiled"
while step < STEPS:
    step, value = step + 1, value + 1
    if step == CUT and not spoiled.exists():
        spoiled.touch()
        print("Error: command buffer exited with error status.", flush=True)
        value += 1000
    if step == BREAK:
        raise RuntimeError("broken")
    if step % fit_session.AUTOSAVE_INTERVAL_ITERATIONS == 0 or step == STEPS:
        (folder / "new").write_text(str(value))
        os.replace(folder / "new", folder / "checkpoint_fitted.ckpt")
        time.sleep(0 if step == STEPS else 5)
"""


class Legs(unittest.TestCase):
    """Legs must add up to one fit, whatever macOS or the fitter does on the way."""

    def setUp(self):
        """Make an empty folder for the stand-in and the fit."""
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.folder = Path(folder.name)
        (self.folder / "fit_session.py").write_text("AUTOSAVE_INTERVAL_ITERATIONS = 1000\n")

    def fit(self, cut=-1, broken=-1, **settings):
        """Prepare a fit of 70 steps in legs of 30."""
        text = FITTER.replace("STEPS", "70").replace("CUT", str(cut)).replace("BREAK", str(broken))
        (self.folder / "fit_spiral.py").write_text(text)
        settings["optimizer_num_training_steps"] = 70
        place = self.folder
        return fit_on_a_mac.Fit(place, place / "data", place / "cache", place / "out", settings, 30)

    def run_quietly(self, fit):
        """Run a fit and return what it says."""
        said = io.StringIO()
        with contextlib.redirect_stdout(said):
            fit.run()
        return said.getvalue()

    def test_positive_counts(self):
        """A fit and each leg need a positive whole number of steps."""
        folder = self.folder
        for leg, steps in ((0, 70), (30, 0), (-1, 70), (30, 1.5), (True, 70)):
            with self.assertRaisesRegex(SystemExit, "positive integers"):
                fit_on_a_mac.Fit(folder, folder, folder, folder,
                                 {"optimizer_num_training_steps": steps}, leg)

    def test_fit_identity(self):
        """A completed fit needs both the same inputs and its checkpoint."""
        fit = self.fit()
        fit.save.write_text("70")
        fit.finished.write_text("70\n")
        for name in ("dataset", "cache", "fitter"):
            paths = dict(fitter=fit.fitter, dataset=fit.dataset, cache=fit.cache)
            paths[name] = self.folder / "other"
            with self.assertRaisesRegex(SystemExit, "inputs"):
                fit_on_a_mac.Fit(**paths, out=fit.out, settings=fit.settings, leg=30)
        fit.save.unlink()
        with self.assertRaisesRegex(SystemExit, "checkpoint"):
            self.run_quietly(fit)

    def test_inherited_resume(self):
        """A fresh fit cannot resume another process's checkpoint."""
        fit = self.fit()
        with mock.patch.dict(os.environ, FIT_SPIRAL_RESUME_PATH="wrong"):
            with mock.patch.object(fit_on_a_mac.subprocess, "Popen") as start:
                fit.start()
                self.assertNotIn("FIT_SPIRAL_RESUME_PATH", start.call_args.kwargs["env"])

    def test_late_error(self):
        """The last line written while the fitter exits still spoils the leg."""
        fit = self.fit()
        fit.log.touch()

        def end():
            """Finish with a new checkpoint before the error line reaches the log."""
            fit.save.write_text("70")
            return 0

        child = mock.Mock(returncode=0)
        child.poll.side_effect = end
        child.wait.side_effect = lambda: fit.log.write_text(fit_on_a_mac.CUT_OFF)
        with mock.patch.object(fit, "start", return_value=child):
            self.assertFalse(fit.run_leg(True))

    def test_interrupted_commit(self):
        """A stop between a save and its progress record leaves the old pair usable."""
        fit = self.fit()
        fit.save.write_text("30")
        fit.commit(0, 30)
        newer = fit.out / "new"
        newer.write_text("60")
        newer.replace(fit.save)
        with mock.patch.object(Path, "write_text", side_effect=KeyboardInterrupt):
            with self.assertRaises(KeyboardInterrupt):
                fit.commit(30, 60)
        self.assertEqual(fit.done(), 30)
        self.assertEqual(fit.checkpoint(30).read_text(), "30")
        fit.commit(30, 60)
        self.assertEqual(fit.checkpoint(fit.done()).read_text(), "60")

    def test_spoiled_leg(self):
        """A leg that was cut off is done again, and nothing of it is left in the result."""
        fit = self.fit(cut=45)
        said = self.run_quietly(fit)
        self.assertTrue((fit.out / "spoiled").exists())
        self.assertIn("steps 30 to 60: cut off by macOS, once more", said)
        self.assertEqual(fit.save.read_text(), "70")
        self.assertEqual(fit.finished.read_text().split(), ["30", "60", "70"])
        self.assertFalse(fit.sound.exists())

    def test_cut_off_in_the_last_leg(self):
        """The end of the last leg is no proof that it is sound."""
        fit = self.fit(cut=65)
        self.run_quietly(fit)
        self.assertEqual(fit.save.read_text(), "70")

    def test_broken_fitter(self):
        """An error of the fitter stops everything, and the next run goes on from the last save."""
        with self.assertRaisesRegex(SystemExit, "ended with 1"):
            self.run_quietly(self.fit(broken=40))
        fit = self.fit()
        self.assertEqual(fit.done(), 30)
        self.assertNotIn("steps 0", self.run_quietly(fit))
        self.assertEqual(fit.save.read_text(), "70")

    def test_other_settings(self):
        """A folder belongs to one fit."""
        self.fit()
        with self.assertRaisesRegex(SystemExit, "other settings"):
            self.fit(optimizer_random_seed=2)


if __name__ == "__main__":
    unittest.main()
