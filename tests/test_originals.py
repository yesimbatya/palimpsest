"""Unit checks for the independent source reproduction command. No network."""
import unittest
from pathlib import Path
import tempfile
import hashlib
from unittest.mock import patch
import verify_originals as verify


class OriginalChecks(unittest.TestCase):
    def test_bytes_must_match(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "K1.htm"
            p.write_bytes(b"wrong")
            source = {"id": "K1", "url": "https://www.sec.gov/Archives/edgar/data/1985487/000119312525273215/kspi-ex99_1.htm",
                      "sha256":hashlib.sha256(b"right").hexdigest()}
            with self.assertRaisesRegex(ValueError,"hash"):
                verify.read_source(source, Path(d), None, "")
            self.assertEqual(p.read_bytes(), b"wrong")

    def test_no_fetch_by_default(self):
        with tempfile.TemporaryDirectory() as d, patch("verify_originals.acquire._get") as get:
            source = {"id":"K4", "url":"https://ir.kaspi.kz/media/3Q_2026_Results.pdf#page=16"}
            with self.assertRaisesRegex(ValueError, "missing"):
                verify.read_source(source,Path(d),None,"")
            get.assert_not_called()

    def test_fetch_mock_removes_fragment_and_pins_bytes(self):
        with tempfile.TemporaryDirectory() as d, patch("verify_originals.acquire._get",return_value=b"test") as get:
            source = {"id":"K4", "url":"https://ir.kaspi.kz/media/3Q_2026_Results.pdf#page=16",
                      "sha256":hashlib.sha256(b"test").hexdigest()}
            verify.read_source(source, Path(d), object(), "Research example@example.org")
            self.assertEqual(get.call_args.args[1], source["url"].split("#")[0])
            self.assertEqual((Path(d)/"K4.pdf").read_bytes(),b"test")

    def test_changed_quote_rejected(self):
        fake = {"raw":"1.02%","quote":"1.02%","quote_sha256":hashlib.sha256(b"1.02%").hexdigest()}
        with self.assertRaisesRegex(ValueError,"quote"):
            verify.check_quote(fake,"Only 1.09% was reported.")
