"""Runs the spiral fit of `villa` on the graphics processor of a Mac, and throws away what macOS has
spoiled. See README.md.

usage: python fit_on_a_mac.py FITTER --dataset DIR --cache DIR --out DIR
                           [--settings FILE] [--leg 250]
"""

import argparse
import json
import os
import subprocess
import sys
import time
from pathlib import Path

DEFAULT_STEPS = 30_000  # of the fit, if the settings do not name any
CUT_OFF = "command buffer exited with error"  # what PyTorch prints when macOS has ended its work
SAVE = "checkpoint_fitted.ckpt"  # the fitter writes it at every save and at its end
# Shares of the memory that Metal recommends: from the first on, PyTorch gives freed memory back,
# and it never takes more than the second. Without them a fit grew to 50 GB.
MEMORY = {
    "PYTORCH_MPS_LOW_WATERMARK_RATIO": "0.3",
    "PYTORCH_MPS_HIGH_WATERMARK_RATIO": "0.6",
}
# The fitter has no setting for how often it saves, so this changes the number before it starts.
START = """
import runpy, sys
sys.path.insert(0, "")
import fit_session
fit_session.AUTOSAVE_INTERVAL_ITERATIONS = int(sys.argv.pop(1))
sys.argv[0] = "fit_spiral.py"
runpy.run_path("fit_spiral.py", run_name="__main__")
"""


class Fit:
    """One fit in a folder of its own, which holds its settings, log, saves and finished steps."""

    def __init__(self, fitter, dataset, cache, out, settings, leg):
        """Take up the folder of a stopped fit, or make a new one."""
        self.steps = settings.get("optimizer_num_training_steps", DEFAULT_STEPS)
        if any(type(count) is not int or count < 1 for count in (leg, self.steps)):
            raise SystemExit("--leg and optimizer_num_training_steps must be positive integers")
        paths = [Path(path).resolve() for path in (fitter, dataset, cache)]
        self.fitter, self.dataset, self.cache = paths
        self.out = Path(out).resolve()
        self.leg = leg
        self.log, self.save = self.out / "log.txt", self.out / SAVE
        self.sound, self.finished = self.out / "sound.ckpt", self.out / "steps.txt"
        self.out.mkdir(parents=True, exist_ok=True)
        inputs = dict(zip(("fitter", "dataset", "cache"), map(str, paths)))
        for name, value in (("settings", settings), ("inputs", inputs)):
            kept = self.out / f"{name}.json"
            if not kept.exists() and not self.finished.exists():
                kept.write_text(json.dumps(value, indent=1))
            elif not kept.exists() or json.loads(kept.read_text()) != value:
                raise SystemExit(f"{self.out} belongs to a fit with other {name}")
        self.settings = settings

    def checkpoint(self, step):
        """The file that must go with a committed step count."""
        return self.save if step == self.steps else self.out / f"sound-{step}.ckpt"

    def done(self):
        """Steps up to the last sound save."""
        if not self.finished.exists():
            return 0
        step = int(self.finished.read_text().split()[-1])
        if not self.checkpoint(step).is_file():
            raise SystemExit(f"Missing checkpoint for step {step} in {self.out}")
        return step

    def start(self):
        """Start the fitter where the last sound save ended."""
        surroundings = os.environ | MEMORY | {
            "FIT_SPIRAL_DEVICE": "mps",
            "FIT_SPIRAL_RUN_DIR": str(self.out),
            "FIT_SPIRAL_CONFIG_OVERRIDES": json.dumps(self.settings),
        }
        surroundings.setdefault("WANDB_MODE", "disabled")
        surroundings.pop("FIT_SPIRAL_RESUME_PATH", None)
        if done := self.done():
            surroundings["FIT_SPIRAL_RESUME_PATH"] = str(self.checkpoint(done))
        words = [str(self.leg), "--dataset", str(self.dataset), "--cache", str(self.cache)]
        with self.log.open("a") as log:
            return subprocess.Popen(
                [sys.executable, "-c", START, *words],
                cwd=self.fitter,
                env=surroundings,
                stdout=log,
                stderr=subprocess.STDOUT,
            )

    def saved(self):
        """Time of the newest save, None before the first one."""
        return self.save.stat().st_mtime_ns if self.save.exists() else None

    def cut_off(self, start):
        """Look for a Metal error since the start of this leg."""
        with self.log.open(errors="ignore") as log:
            log.seek(start)
            return CUT_OFF in log.read()

    def run_leg(self, last):
        """Run until the fitter saves, in the last leg to its end. False if the leg is spoiled."""
        before, start = self.saved(), self.log.stat().st_size if self.log.exists() else 0
        fitter = self.start()
        try:
            while fitter.poll() is None and not self.cut_off(start):
                if self.saved() != before and not last:
                    break
                time.sleep(1)
            ended = fitter.poll() is not None
        finally:
            fitter.terminate()
            fitter.wait()
        if self.cut_off(start):
            return False
        if self.saved() == before or (ended and fitter.returncode):
            raise SystemExit(f"the fitter ended with {fitter.returncode}, see {self.log}")
        return True

    def commit(self, done, after):
        """Publish progress only when its checkpoint is ready, keeping the old one until then."""
        if after < self.steps:
            self.sound.unlink(missing_ok=True)
            os.link(self.save, self.sound)
            self.sound.replace(self.checkpoint(after))
        history = self.finished.read_text() if done else ""
        pending = self.finished.with_suffix(".tmp")
        pending.write_text(f"{history}{after}\n")
        pending.replace(self.finished)
        if done:
            self.checkpoint(done).unlink()

    def run(self):
        """Run all legs. A spoiled one is done again from the last sound save."""
        while (done := self.done()) < self.steps:
            after = min((done // self.leg + 1) * self.leg, self.steps)
            begin = time.time()
            if not self.run_leg(after == self.steps):
                print(f"steps {done} to {after}: cut off by macOS, once more", flush=True)
                continue
            self.commit(done, after)
            print(f"steps {done} to {after}: {time.time() - begin:.0f} s", flush=True)
        print(self.save)


def main():
    """Read the words of the command and run the fit."""
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("fitter", help="the folder spiral-fitting of villa")
    parser.add_argument("--dataset", required=True, help="as for fit_spiral.py")
    parser.add_argument("--cache", required=True, help="as for fit_spiral.py")
    parser.add_argument("--out", required=True, help="folder in which to run or resume this fit")
    parser.add_argument("--settings", type=Path, help="JSON file of settings that differ")
    parser.add_argument("--leg", type=int, default=250, help="steps between two fresh starts")
    words = parser.parse_args()
    settings = json.loads(words.settings.read_text()) if words.settings else {}
    Fit(words.fitter, words.dataset, words.cache, words.out, settings, words.leg).run()


if __name__ == "__main__":
    main()
