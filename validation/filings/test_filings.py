"""Run in this folder with python -m unittest test_filings."""
import unittest
from datetime import date
from decimal import Decimal
import verify


def fixture(attrs='', value='5,456.00', context='', extra='', unit='iso:USD'):
    return f"""<html xmlns:ga="http://fasb.org/us-gaap/2023"
      xmlns:ix="http://www.xbrl.org/2013/inlineXBRL" xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance"
      xmlns:it="http://www.xbrl.org/inlineXBRL/transformation/2020-02-12"
      xmlns:i="http://www.xbrl.org/2003/instance" xmlns:iso="http://www.xbrl.org/2003/iso4217">
      <i:context id="c"><i:entity><i:identifier scheme="http://www.sec.gov/CIK">123</i:identifier>{context}</i:entity>
      <i:period><i:startDate>2020-01-01</i:startDate><i:endDate>2020-12-31</i:endDate></i:period></i:context>
      <i:unit id="u"><i:measure>{unit}</i:measure></i:unit>
      <ix:nonFraction contextRef="c" unitRef="u" name="ga:NetIncomeLoss" format="it:num-dot-decimal" {attrs}>{value}</ix:nonFraction>
      {extra}</html>""".encode()


KEY = 'NetIncomeLoss', 'USD', date(2020, 1, 1), date(2020, 12, 31)


class TestIndependentEvidence(unittest.TestCase):
    def test_signed_scale(self):
        got = verify.read_filing([fixture('sign="-" scale="6"')], 123)
        self.assertEqual(verify.trace(got, KEY, Decimal('-5456000000'))[0], "match")
        self.assertEqual(verify.trace(got, KEY, Decimal('5456000000'))[0], "mismatch")

    def test_dimension_entity_unit(self):
        for raw, cik in [(fixture(context='<i:segment/>'), 123), (fixture(), 234),
                         (fixture(unit='i:shares'), 123), (fixture(unit='ga:USD'), 123)]:
            self.assertEqual(verify.trace(verify.read_filing([raw], cik), KEY, 5456)[0], "absent")

    def test_conflict(self):
        raw = fixture(extra='<ix:nonFraction contextRef="c" unitRef="u" name="ga:NetIncomeLoss">3</ix:nonFraction>')
        self.assertEqual(verify.trace(verify.read_filing([raw], 123), KEY, 5456)[0], "conflict")

    def test_bad_inputs(self):
        for raw in [fixture(value='5,4,56'), fixture('sign="+"'), fixture('xsi:nil="true"', '')]:
            self.assertEqual(verify.trace(verify.read_filing([raw], 123), KEY, 0)[0], "unsupported")

    def test_multipart_report(self):
        header, body = fixture().split(b'<ix:nonFraction',1)
        cover = header + b'</html>'
        exhibit = header.split(b'<i:context',1)[0] + b'<ix:nonFraction' + body
        self.assertEqual(verify.trace(verify.read_filing([cover, exhibit], 123), KEY, 5456)[0], "match")


class TestSelection(unittest.TestCase):
    def record(self, year, acc, val, form='10-K'):
        return {"start": f"{year}-01-01", "end": f"{year}-12-31",
                "accn": acc, "filed": f"{2021 if acc == 'one' else 2022}-02-17",
                "val": val, "form": form}

    def select(self, facts):
        company = {"cik": 123, "facts": {"us-gaap": {"Revenues": {"units": {"USD": facts}}}}}
        return verify.select(company)[0]

    def setUp(self):
        self.rows = [self.record(2020, 'one', 123), self.record(2020, 'two', 124),
                     self.record(2021, 'two', 130)]

    def test_three_amounts(self):
        pairs = self.select(self.rows)
        self.assertEqual(pairs[('one', 'two')][0][2], (123, 124, 130))
        for index in range(3):
            self.assertFalse(self.select(self.rows[:index]+self.rows[index+1:]))

    def test_conflicting_duplicate_and_amendment(self):
        self.assertFalse(self.select(self.rows+[self.record(2020,'one',125)]))
        self.assertTrue(self.select(self.rows+[self.record(2020,'one',125,'10-K/A')]))
        self.assertTrue(self.select(self.rows+[self.record(2020,'one',123)]))

    def test_period_gap(self):
        self.rows[-1]["start"] = "2021-01-02"
        self.assertFalse(self.select(self.rows))
