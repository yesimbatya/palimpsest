"""Contract tests for extractor-to-comparison handoff, using synthetic issuer text."""
import unittest

from engine.compare import delta, difference
from engine.extract import extract


def amount(number, scale="millions", duration="Three", suffix="Q3"):
    source = {"id": "column-"+number, "issuer": "MELI", "period": "2020"+suffix}
    raw = f"""<html><body>MercadoLibre, Inc.
      <table>
        <tr><th>{duration} Months Ended September 30,</th></tr>
        <tr><th>2020</th><th>2019</th></tr>
        <tr><td>(USD {scale})</td></tr>
        <tr><td>Total payment volume (6)</td><td>$ {number}</td><td>$ 0</td></tr>
      </table></body></html>"""
    return next(row for row in extract(source, raw.encode()) if row["role"] == "current")


def rate(display):
    src = {"id": "rate-"+display, "issuer": "KSPI", "period": "2020Q3",
           "text": f"Payments take rate during 3Q 2020 was {display}%."}
    return extract(src)[0]


class ScaleContracts(unittest.TestCase):
    def test_A06_equivalent_amounts_keep_raw_scale_and_precision(self):
        billions, millions = amount("1.20", "billions"), amount("1,200")
        for fact in (billions, millions):
            self.assertEqual((fact["value"], fact["unit"]), ("1200", "USD m"))
        self.assertEqual((billions["raw"], millions["raw"]), ("1.20", "1,200"))
        self.assertEqual((billions["precision"], millions["precision"]), ("10", "1"))
        comparison = difference(billions, millions)
        self.assertEqual(comparison["status"], "unchanged")
        self.assertFalse(comparison["alert"])

    def assert_incompatible(self, a, b):
        comparison = difference(a, b)
        self.assertEqual(comparison["status"], "incompatible")
        self.assertIsNone(comparison["relative"])
        self.assertIsNone(comparison.get("absolute"))
        self.assertFalse(comparison["alert"])

    def test_A07_quarter_does_not_match_nine_month_period(self):
        quarter = amount("1,200")
        ytd = amount("3,700", duration="Nine", suffix="M9")
        self.assertEqual((quarter["period"], ytd["period"]), ("2020Q3", "2020M9"))
        self.assert_incompatible(quarter, ytd)

    def test_A09_unconverted_currency_and_other_period_are_rejected(self):
        original, later = amount("1,200"), amount("1,500")
        for mismatch in ({"unit": "KZT m"}, {"period": "2021Q3"}):
            with self.subTest(mismatch=mismatch):
                self.assert_incompatible(original, {**later, **mismatch})

    def test_A09_zero_base_has_no_growth_percentage(self):
        zero, amount_now = amount("0"), amount("1,200")
        comparison = difference(zero, amount_now)
        self.assertEqual(comparison["status"], "zero_base")
        self.assertIsNone(comparison["relative"])
        self.assertIsNone(delta(zero, amount_now))
        self.assertFalse(comparison["alert"])

    def test_A24_same_gap_gets_different_decisions_at_different_precisions(self):
        coarse, precise, revised = rate("1.0"), rate("1.00"), rate("1.04")
        self.assertEqual((coarse["precision"], precise["precision"]), ("10", "1"))
        rounded = difference(coarse, revised)
        changed = difference(precise, revised)
        self.assertEqual(rounded["absolute"], "4")
        self.assertEqual(rounded["absolute"], changed["absolute"])
        self.assertEqual(rounded["status"], "rounding")
        self.assertFalse(rounded["alert"])
        self.assertEqual(changed["status"], "changed")
        self.assertTrue(changed["alert"])
