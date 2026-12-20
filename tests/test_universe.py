"""Projection acceptance tests independent of the comparison algorithm."""
from datetime import date, timedelta
from hashlib import sha256
import json
import os
from pathlib import Path
import tempfile
import unittest

from scripts import universe


def row(days=365, end="2025-12-31", **changes):
    start = date.fromisoformat(end) - timedelta(days=days-1)
    return dict({
        "start": start.isoformat(), "end": end, "filed": "2026-06-30",
        "form": "10-K", "val": 100, "accn": "0000200406-26-000001"
    }, **changes)


def original(*records):
    return json.dumps({
        "cik": 200406, "entityName": "Test",
        "facts": {"us-gaap": {
            "Revenues": {"units": {"USD": list(records), "EUR": [row()]}},
            "Unselected": {"units": {"USD": [row()]}},
        }}
    }).encode()


def revenues(raw):
    return universe.project(raw, "JNJ")["facts"]["us-gaap"]["Revenues"]["units"]["USD"]


class PanelTest(unittest.TestCase):
    def test_u1_wrong_issuer_and_missing_input(self):
        with self.assertRaisesRegex(ValueError, "CIK"):
            universe.project(original(row()), "IBM")
        with tempfile.TemporaryDirectory() as directory:
            with self.assertRaisesRegex(ValueError, "CIK0000200406.json"):
                universe.build(Path(directory))

    def test_u2_inclusive_boundaries_and_exclusions(self):
        raw = original(row(349), row(350), row(380), row(381), row(form="10-K/A"),
                       row(filed="2026-07-01"), row(end="2013-12-31"), row(end="2014-01-01"))
        selection = universe.project(raw, "JNJ")["facts"]["us-gaap"]
        self.assertEqual(list(selection), ["Revenues"])
        self.assertEqual(list(selection["Revenues"]["units"]), ["USD"])
        self.assertEqual([r["start"] for r in revenues(raw)],
                         [row(350)["start"], row(380)["start"], row(end="2014-01-01")["start"]])

    def test_u2a_later_fiscal_year_can_never_shed_its_current_column(self):
        raw = json.loads(original(row(), row(accn="0000200406-26-000002")))
        raw["facts"]["us-gaap"]["NetIncomeLoss"] = {"units": {"USD": [row(end="2026-01-31")]}}
        self.assertEqual([r["accn"] for r in revenues(json.dumps(raw).encode())],
                         ["0000200406-26-000002"])

    def test_u2b_future_periods_do_not_become_current_annuals(self):
        raw = json.loads(original(row()))
        raw["facts"]["us-gaap"]["PensionContributions"] = {
            "units": {"USD": [row(end="2026-12-31")]}}
        self.assertEqual(len(revenues(json.dumps(raw).encode())), 1)
        with self.assertRaisesRegex(ValueError, "end after filing"):
            revenues(original(row(end="2026-12-31")))

    def test_u3_exact_numbers_and_duplicate_conflicting_values(self):
        raw = original(row(), row(), row(val=9007199254740993))
        raw = raw.replace(b'"val": 100', b'"val": 0.101020304050607080901')
        self.assertEqual([r["val"] for r in revenues(raw)],
                         ["0.101020304050607080901"] * 2 + ["9007199254740993"])
        with self.assertRaises(ValueError):
            revenues(original(row(val=True)))
        with self.assertRaises(ValueError):
            revenues(original(row(val=float("nan"))))

    def test_u4_packaged_evidence_and_optional_originals(self):
        path = os.getenv("PAL_PANEL_ORIGINALS")
        checked = universe.verify(Path(path) if path else None)
        self.assertEqual(len(checked["sources"]), 12)
        self.assertEqual(sum(x["observations"] for x in checked["sources"]), 3101)
        self.assertEqual(sum(x["accessions"] for x in checked["sources"]), 143)
        # Changing the evaluation panel is a revision, even if the source edit
        # was outside the annual selection. Pin the full manifest here too.
        frozen = (universe.DATA / "panel-sources.json").read_bytes()
        self.assertEqual(sha256(frozen).hexdigest(),
                         "526b5d1283b6e24304cdcb7c70e8cb8164a2331559522fff7842567aa442b47b")
        for rec in checked["sources"]:
            self.assertGreater(rec["observations"], 0)

    def test_u4_unrelated_raw_change_still_invalidates_a_pin(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp)
            (path / "CIK0000200406.json").write_bytes(original(row()))
            with self.assertRaisesRegex(ValueError, "CIK0000200406.json.*hash"):
                universe.verify(path)

    def test_u4_detect_any_change_to_packaged_projection(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp)
            for name in ("panel-sources.json", "universe.json"):
                (path / name).write_bytes((universe.DATA / name).read_bytes())
            with (path / "universe.json").open("ab") as out:
                out.write(b" ")
            with self.assertRaisesRegex(ValueError, "universe.json"):
                universe.verify(None, path)
