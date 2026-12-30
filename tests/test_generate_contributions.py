import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

import generate_blast as blast
import generate_contributions as classic


class ContributionOutputTests(unittest.TestCase):
    def test_classic_generation_does_not_overwrite_profile_animation(self):
        day = classic.Day("2026-12-24", 0, 4, 1, 1)
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            with (
                patch.object(blast, "OUTPUT", root / blast.OUTPUT.name),
                patch.object(classic, "OUTPUT", root / classic.OUTPUT.name),
                patch.object(classic, "fetch_days", return_value=[day]),
                patch.object(blast, "render", return_value="profile animation"),
                patch.object(classic, "render", return_value="classic animation"),
            ):
                blast.main()
                classic.main()
                self.assertEqual((root / "contributions.svg").read_text(), "profile animation")
                self.assertEqual((root / "contributions-classic.svg").read_text(), "classic animation")


if __name__ == "__main__":
    unittest.main()
