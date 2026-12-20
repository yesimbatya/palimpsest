"""Independent dated control for the Kaspi fee numerator. All tests are offline."""
from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from engine.compare import build
from engine.api import seed
from scripts.verify_kaspi import extract, read_manifest, verify


def fixture(years=(2024, 2025), duration="Three months ended"):
    headers = [
        ["Nine months ended"] * 2 + [duration] * 2,
        ["30 September"] * 4,
        [*years, *years],
    ]

    def table(lines):
        rows = headers + [[name, "1,000", "2,000", left, right] for name, left, right in lines]
        return "<table>" + "".join(
            "<tr>" + "".join(f"<td>{cell}</td>" for cell in row) + "</tr>" for row in rows
        ) + "</table>"

    body = (
        "(in millions of KZT)"
        + table([("Payments fee revenue", "10", "20")])
        + table([
            ("Payments fee revenue - Transaction Revenue", "9", "16"),
            ("Payments fee revenue - Membership Revenue", "1", "4"),
        ])
    )
    return body.encode()


class KaspiControl(unittest.TestCase):
    def test_both_sources_reconcile(self):
        a, b = read_manifest()
        self.assertLess(a["available"], "2026-11-09")
        self.assertGreater(b["available"], "2026-11-09")
        self.assertNotEqual(a["sha256"], b["sha256"])
        for s in a, b:
            self.assertEqual((s["transaction"], s["membership"], s["fees"]), (123521, 9118, 132639))
            self.assertEqual(s["transaction"] + s["membership"], s["fees"])

    def test_select_quarter_by_heading_as_column_moves(self):
        self.assertEqual(extract(fixture()), dict(fees=20, transaction=16, membership=4))
        self.assertEqual(extract(fixture((2025, 2026))), dict(fees=10, transaction=9, membership=1))

    def test_fail_closed_on_incompatible_or_ambiguous_tables(self):
        for bad in (
            fixture((2025, 2025)),
            fixture((2023, 2024)),
            fixture(duration="Nine months ended"),
            fixture().replace(b"KZT", b"USD"),
            fixture().replace(b"Membership Revenue", b"Something else"),
            fixture().replace(b"<td>20</td>", b"<td></td>"),
            fixture().replace(b"<td>20</td>", b"<td>22</td>"),
            fixture() + fixture(),
        ):
            with self.subTest(raw=bad[:100]), self.assertRaises(ValueError):
                extract(bad)

    def test_modified_bytes_stop_the_verifier(self):
        with TemporaryDirectory() as d:
            (Path(d) / "K5.htm").write_bytes(fixture())
            with self.assertRaisesRegex(ValueError, "hash"):
                verify(Path(d))

    def test_reported_line_exceeds_both_implied_ranges(self):
        reported = Decimal(read_manifest()[0]["fees"]) / 1000
        snapshot = build(seed(), "2026-11-09T19:00:00Z", issuer="KSPI")
        case = next(f for f in snapshot["findings"] if f["period"] == "2025Q3")
        self.assertEqual(len(case["bridge"]), 2)
        for row, gap in zip(case["bridge"], ("6.199", "5.949")):
            self.assertLess(Decimal(row["high"]), reported)
            self.assertEqual(reported - Decimal(row["estimate"]), Decimal(gap))
        original, revised = case["bridge"]
        fee_millions = Decimal(original["estimate"]) * 1000
        bp = fee_millions * 10000 / Decimal(revised["volume"]["value"])
        self.assertEqual(bp.quantize(Decimal("1"), rounding=ROUND_HALF_UP), Decimal(case["later"]["value"]))
