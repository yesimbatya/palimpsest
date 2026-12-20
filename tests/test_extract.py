"""Changed figures and conflicting labels are deliberate. Never train on the test answers."""
import unittest

from engine.extract import extract


ORIGINAL = """
<html><body><p>Kaspi.kz</p>
<p>Marketplace take rate during 3Q 2025 was 8.20%.</p>
<script>Payments take rate during 3Q 2025 was 9.91%</script>
<p>During 3Q 2025, TPV increased 18% year-over-year to KZT11.6 trillion.</p>
<p>For 9M 2025, TPV increased 21% year-over-year to KZT32 trillion.</p>
<div>Payments take rate during <b>3Q 2025</b> was 1.09%, compared with 1.18% in 3Q 2024.</div>
</body></html>
"""

LATER = """
Kaspi.kz
During 3Q 2026, constant-currency TPV increased 14% year-over-year to KZT13.6 trillion.
Payments revenue increased. Revenue growth below TPV growth reflects
take-rate decline to 1.01% from 1.03% in 3Q 2025.
"""

TABLE = """
<html><body>MercadoLibre, Inc.
<table>
<tr><th colspan="7">Year Ended December 31,</th></tr>
<tr><th></th><th>2024</th><th></th><th>2023</th><th></th><th>2022</th></tr>
<tr><td>(in millions of USD)</td></tr>
<tr><td>Total payment volume <sup>(6)</sup></td><td>$</td>
<td>196,660</td><td>$</td><td>146,738</td><td>$</td><td>100,585</td></tr>
<tr><td>Acquiring total payment volume</td><td>95,123</td><td>81,528</td><td>71,837</td></tr>
</table>
<p>Consequently, total payment volume for the years ended December 31, 2023 and 2022,
have been recast to exclude peer-to-peer transactions.</p>
</body></html>
"""


def meta(issuer, period):
    return dict(id="fake", issuer=issuer, period=period, locator="Sample")


def amounts(rows):
    return {(r["metric"], r["period"]): r["value"] for r in rows}


class ExtractTests(unittest.TestCase):
    def test_original_ignores_other_segments_scripts_and_ytd(self):
        obs = extract(meta("KSPI", "2025Q3"), ORIGINAL.encode())
        values = amounts(obs)
        self.assertEqual(values["rate", "2025Q3"], "109")
        self.assertEqual(values["tpv", "2025Q3"], "11600000")
        self.assertTrue(all(o["raw"] in o["quote"] for o in obs))

    def test_changed_values_are_read_from_text(self):
        for rate, expected in [("1.01", "101"), ("0.93", "93")]:
            sample = LATER.replace("1.01", rate)
            rows = extract({**meta("KSPI", "2026Q3"), "text": sample})
            self.assertEqual(amounts(rows), {
                ("rate", "2026Q3"): expected, ("rate", "2025Q3"): "103",
                ("tpv", "2026Q3"): "13600000"
            })
            self.assertEqual(next(r["precision"] for r in rows if r["metric"] == "tpv"), "100000")

    def test_period_and_direction_mismatch(self):
        for old, new in [("decline", "increase"), ("3Q 2025", "2Q 2025")]:
            with self.assertRaises(ValueError):
                extract({**meta("KSPI", "2026Q3"), "text": LATER.replace(old, new)})

    def test_meli_form_and_definition(self):
        rows = extract(meta("MELI", "2024FY"), TABLE.encode())
        self.assertEqual(amounts(rows)["tpv", "2023FY"], "146738")
        self.assertTrue(all(o["unit"] == "USD m" for o in rows))
        self.assertIn("recast to exclude peer-to-peer transactions", rows[0]["definition"])
        self.assertTrue(all(o["raw"] in o["quote"] for o in rows))

    def test_meli_does_not_guess_cause(self):
        rows = extract(meta("MELI", "2024FY"), TABLE.split("</table>")[0].encode() + b"</table>")
        self.assertTrue(rows)
        self.assertFalse(any(r.get("definition") for r in rows))

    def test_meli_missing_column_rejected(self):
        with self.assertRaises(ValueError):
            extract(meta("MELI", "2024FY"), TABLE.replace("146,738", "").encode())

    def test_durations(self):
        for duration, period in [("Three Months Ended June 30", "Q2"), ("Six Months Ended June 30", "H1"), ("Nine Months Ended September 30", "M9")]:
            text = duration + ", 2022 2021 (USD millions)\nTotal payment volume (6) | $ 1,234 | $ 1,111"
            self.assertEqual(amounts(extract({**meta("MELI", "2022"+period), "text": text})), {
                ("tpv", "2022"+period): "1234", ("tpv", "2021"+period): "1111"})

    def test_issuer_and_date_checked(self):
        for src in [meta("MELI", "2025Q3"), meta("KSPI", "2024Q3")]:
            with self.assertRaises(ValueError):
                extract(src, ORIGINAL.encode())

    def test_annual_scope(self):
        source = {**meta("KSPI", "2024FY"), "text":
            "Year ended December 31, 2023 2024 (KZT billion)\nTPV (1) 31,237 36,327\nTPV including Hepsiburada (1) 31,237 40,011"}
        rows = extract(source)
        self.assertEqual({r["scope"]: r["value"] for r in rows if r["period"] == "2024FY"},
                         {"Reported TPV": "36327000", "Including Hepsiburada": "40011000"})

    def test_chart_requires_units_review_and_unique_columns(self):
        text = "TPV (KZT)\n3Q’25 12.3T\n3Q’26 13.6T"
        src = {**meta("KSPI", "2026Q3"), "text":text, "chart_reviewed":True}
        self.assertEqual(amounts(extract(src))["tpv", "2025Q3"], "12300000")
        for replace in [dict(chart_reviewed=False),dict(text=text.replace("KZT","")),dict(text=text.replace("’25","’26"))]:
            with self.assertRaises(ValueError):
                extract({**src, **replace})

    def test_recast_cannot_be_borrowed_from_another_note(self):
        rows = extract(meta("MELI", "2024FY"), TABLE.replace("Consequently", "(9) Consequently").encode())
        self.assertFalse(any(o["definition"] for o in rows))

    def test_dual_period_table(self):
        text = ("Three Months Ended September 30, Nine Months Ended September 30,\n"
                "2024 2023 2024 2023\n(in millions except percentages)\n"
                "Total payment volume (6) $ 57,000 $ 56,000 $ 170,000 $ 159,000")
        for key, value in [("Q3", "56000"), ("M9","159000")]:
            rows = extract({**meta("MELI","2024"+key), "text":text})
            self.assertEqual(amounts(rows)["tpv","2023"+key], value)
            self.assertEqual(len(rows), 2)

    def test_annual_preserves_local_currency_only(self):
        text = ("Year ended December 31, 2023 2024 2024\n(in ₸ billion, except as indicated) (in $ billion)\n"
                "TPV (1) 31,237 36,327 71\nTPV Payments Transactions, millions (3) 4,500 6,987\n"
                "TPV including Hepsiburada (1) 31,237 40,011 80")
        obs = extract({**meta("KSPI", "2024FY"), "text":text})
        self.assertEqual(len(obs),4)
        self.assertEqual({o["unit"] for o in obs},{"KZT m"})

    def test_currency_guard(self):
        for label in ["EUR millions","USD thousands"]:
            text = "Year Ended December 31, 2024 2023 ("+label+")\nTotal payment volume (6) 1,234 1,111"
            with self.assertRaises(ValueError):
                extract({**meta("MELI", "2024FY"),"text":text})

    def test_ambiguous_comparison(self):
        with self.assertRaises(ValueError):
            extract({**meta("KSPI", "2026Q3"),"text":LATER+LATER})


class EvidenceParityTests(unittest.TestCase):
    """Set PALIMPSEST_ORIGINALS to a folder of original ID.htm / ID.pdf files."""

    def test_manifest_against_optional_originals(self):
        import hashlib
        import json
        import os
        from pathlib import Path

        root = Path(__file__).resolve().parents[1]
        if not os.getenv("PALIMPSEST_ORIGINALS"):
            self.skipTest("Originals are intentionally separate. Set PALIMPSEST_ORIGINALS to rerun.")
        corpus = Path(os.environ["PALIMPSEST_ORIGINALS"])
        columns = ("issuer","period","metric","role","value","unit","precision","definition","scope")

        def signatures(facts):
            return sorted(tuple(f[k] for k in columns) for f in facts)

        for src in json.loads((root / "data" / "sources.json").read_text(encoding="utf-8")):
            with self.subTest(source=src["id"]):
                path = corpus / (src["id"] + (".pdf" if src.get("chart_reviewed") else ".htm"))
                raw = path.read_bytes()
                self.assertEqual(hashlib.sha256(raw).hexdigest(), src["sha256"])
                observed = signatures(extract(src, raw))
                self.assertTrue(observed)
                self.assertEqual(observed, signatures(extract(src)))
