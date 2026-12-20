"""Independent contract examples for the evaluation reference."""

import importlib.util
import unittest
from copy import deepcopy
from pathlib import Path

spec = importlib.util.spec_from_file_location("reference", Path(__file__).with_name("reference.py"))
ref = importlib.util.module_from_spec(spec)
spec.loader.exec_module(ref)

def entry(year, value, *, filing_year=None, **changes):
    fy = filing_year or year
    return dict(dict(start=f"{year}-01-01", end=f"{year}-12-31",
                     form="10-K", filed=f"{fy+1}-02-10",
                     accn=f"0000200406-{fy % 100:02}-000001", val=value), **changes)


def example(a=100, b=110, c=105):
    return [entry(2018, a), entry(2018, b, filing_year=2019), entry(2019, c)]


def payload(items):
    return {"cik": 200406, "facts": {"us-gaap": {
        "NetIncomeLoss": {"units": {"USD": items}}}}}


def inspect(items):
    return ref.evaluate("JNJ", payload(items))


class ReferenceTests(unittest.TestCase):
    def test_identity(self):
        with self.assertRaises(ValueError):
            ref.evaluate("IBM", payload(example()))

    def test_consecutive_annual_facts_in_any_order(self):
        data = list(reversed(example()))
        data += [deepcopy(data[0])]
        result, counts = inspect(data)
        self.assertEqual(len(result), 1)
        record = result[0]
        self.assertEqual([record[x] for x in ("original", "prior", "current")], ["100","110","105"])
        self.assertEqual((record["changed"], record["reversal"]), (1, 1))
        self.assertEqual(counts["matched"], 1)
        self.assertEqual(counts["no_next_period"], 1)
        self.assertEqual(counts["identical_duplicates"], 1)

    def test_equal_comparison_retained_each_time(self):
        result, _ = inspect(example(2, 2, 2) + [entry(2019,2,filing_year=2020), entry(2020,2)])
        self.assertEqual([r["changed"] for r in result], [0, 0])

    def test_exact_decimal_numeric_equality(self):
        from decimal import Decimal
        self.assertEqual(inspect(example(Decimal("1E+1"), Decimal("10.0"), 15))[0][0]["changed"], 0)
        self.assertEqual(inspect(example(9007199254740992, 9007199254740993, 5))[0][0]["changed"], 1)

    def test_direction_excludes_zero_base_ties_and_losses(self):
        for values in [(0,100,5), (-1,5,3), (1,5,5), (5,1,5), (2,2,2)]:
            with self.subTest(values=values):
                self.assertEqual(inspect(example(*values))[0][0]["reversal"], 0)
        self.assertEqual(inspect(example(110,100,105))[0][0]["reversal"], 1)

    def test_wrong_reporting_interval(self):
        for i, field, value in [(1, "start", "2018-01-02"), (2, "start", "2019-01-02"),
                                (1, "end", "2018-12-30"), (1, "form", "10-K/A"),
                                (2, "filed", "2026-07-01"), (1, "filed", "2018-11-30"),
                                (1, "start", "2018-07-01")]:
            d = example()
            d[i][field] = value
            with self.subTest(field=field, value=value):
                self.assertEqual(inspect(d)[0], [])

    def test_q_and_amendment_insufficient(self):
        for f in ("10-Q", "10-K/A", "20-F", "8-K"):
            self.assertEqual(inspect([dict(x, form=f) for x in example()])[0], [])

    def test_no_prior_no_match(self):
        result, counts = inspect([entry(2018, 77), entry(2019, 10)])
        self.assertFalse(result)
        self.assertEqual(counts["missing_prior"], 1)

    def test_conflict_in_each_cell(self):
        for x in example():
            with self.subTest(row=x):
                self.assertFalse(inspect(example()+[dict(x,val=8)])[0])

    def test_two_accessions_same_end(self):
        extra = dict(example()[0], accn="0000200406-18-009999")
        self.assertFalse(inspect(example()+[extra])[0])

    def test_reject_multiple_filing_dates(self):
        wrong = example()
        wrong[-1]["filed"] = "2020-04-01"
        self.assertFalse(inspect(wrong)[0])

    def test_use_true_end_before_window_filter(self):
        data = [entry(2024,1),entry(2024,1,filing_year=2025),entry(2025,2),
                entry(2025,2,filing_year=2026,filed="2026-03-15"),
                entry(2026,4,start="2025-02-01",end="2026-01-31",filed="2026-03-15")]
        self.assertEqual(len(inspect(data)[0]),1)

    def test_strict_tag_and_unit(self):
        d = example()
        package = payload([d[0]])
        tags = package['facts']['us-gaap']
        tags['Revenues'] = {'units':{'USD': d[1:]}}
        tags['NetIncomeLoss']['units']['shares'] = d[1:]
        self.assertFalse(ref.evaluate("JNJ", package)[0])

    def test_missing_year(self):
        data = [entry(2017, 5), entry(2017, 9, filing_year=2019), entry(2019, 8)]
        self.assertFalse(inspect(data)[0])


if __name__ == "__main__":
    unittest.main()
