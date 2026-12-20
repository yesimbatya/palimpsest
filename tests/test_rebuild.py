"""The offline collection must be reproducible, even when a recording is absent."""
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import bundle


class Reproducibility(unittest.TestCase):
    def test_identical_disclosures_make_identical_portable_data(self):
        with tempfile.TemporaryDirectory() as tmp, patch.object(bundle, "ROOT", Path(tmp)):
            Path(tmp, "web").mkdir()
            with patch("builtins.print"):
                bundle.bundle()
                path = Path(tmp, "web/cases.json")
                first = path.read_bytes()
                bundle.bundle()
            self.assertTrue(first == path.read_bytes(), "Offline build inserted a wall-clock value")
            cases = bundle.json.loads(first)
            self.assertIn("generated_at", cases["latest"]["findings"][0]["analysis"])
            for f in cases["latest"]["findings"]:
                if f["analysis"]["status"] == "unavailable":
                    self.assertNotIn("generated_at", f["analysis"])
            for when, snap in cases.items():
                if when != "latest":
                    self.assertTrue(all("analysis" not in f for f in snap["findings"]))
