import unittest, tempfile, os
from pathlib import Path
from engine.api import Store
from manage import load_files


class ImportTests(unittest.TestCase):
    def test_missing_manifest(self):
        with tempfile.TemporaryDirectory() as temp:
            with self.assertRaises(ValueError):
                load_files(Store(":memory:"), Path(temp), Path(temp))

    @unittest.skipUnless(os.getenv("PALIMPSEST_ORIGINALS"), "local original files not provided")
    def test_full_import(self):
        with tempfile.TemporaryDirectory() as temp:
            db = Store(":memory:")
            results = load_files(db, Path(os.environ["PALIMPSEST_ORIGINALS"]), Path(temp))
            self.assertEqual(results["observations"], 32)
            self.assertEqual(results["errors"], [])
            load_files(db, Path(os.environ["PALIMPSEST_ORIGINALS"]), Path(temp))
            self.assertEqual(len(db.all("sources")), 10)
