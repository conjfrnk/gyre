"""What section.py looks at before it lets the team's programs make tracks, on small checkouts made up for this.

usage: python -m unittest test_section          in the Python environment of the fitter"""

import importlib.util
import pathlib
import subprocess
import sys
import tempfile
import unittest

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import section  # noqa: E402

LABELS = "import numpy as np\nfrom vc_reader.geometry import label_components\nprint(label_components(np.array([[[1, 1, 0, 1]]], np.uint8), connectivity=6)[1])"


class Tracks(unittest.TestCase):
    """The program for tracks and what it imports."""

    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.folder = pathlib.Path(folder.name)

    def checkout(self, words):
        """A checkout whose program for tracks consists of these words."""
        program = self.folder / "spiral-fitting/extract_surface_tracks.py"
        program.parent.mkdir()
        program.write_text(words)
        return self.folder

    def test_a_missing_module(self):
        """The version of November 5 stops before anything is fetched, and runs as soon as it holds what it imports."""
        villa = self.checkout("from vesuvius.data.utils import open_zarr")
        self.assertRaises(SystemExit, section.can_make_tracks, villa)
        module = villa / "vesuvius/src/vesuvius/data/utils.py"
        module.parent.mkdir(parents=True)
        module.touch()
        section.can_make_tracks(villa)

    def test_a_later_version(self):
        section.can_make_tracks(self.checkout("import zarr"))

    @unittest.skipUnless(any(map(importlib.util.find_spec, ("vc_reader", "cc3d"))), "needs the Python environment of the fitter")
    def test_the_stand_in(self):
        """The team's programs find a vc_reader that counts connected pieces, whether it is the team's or ours."""
        told = subprocess.run([sys.executable, "-c", LABELS], env=section.surroundings(self.folder), capture_output=True, text=True, check=True)
        self.assertEqual(told.stdout.strip(), "2")


if __name__ == "__main__":
    unittest.main()
