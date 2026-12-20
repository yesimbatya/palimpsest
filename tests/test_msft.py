"""Microsoft fixture invariants and deliberately corrupted Inline XBRL."""

import json
import os
import tempfile
import unittest
from decimal import Decimal
from pathlib import Path

from lxml import etree

from scripts.verify_msft import (
    CIK,
    DOCUMENTS,
    REFERENCE,
    parse_xml,
    read_facts,
    validate,
    verify,
    verify_date,
)

# A small, local fixture with the units and dimensions separated from its facts.
SAMPLE = """<html xmlns="http://www.w3.org/1999/xhtml"
  xmlns:ix="http://www.xbrl.org/2013/inlineXBRL">
<ix:nonNumeric name="us-gaap:ScheduleOfSegmentReportingInformationBySegmentTextBlock">
  <table><tr><td>
    <ix:nonFraction name="us-gaap:OperatingIncomeLoss" unitRef="usd" scale="6"
        format="ixt:num-dot-decimal" contextRef="cloud">37,813</ix:nonFraction>
  </td></tr></table>
</ix:nonNumeric></html>"""
REFERENCES = """<xbrl xmlns="http://www.xbrl.org/2003/instance"
  xmlns:d="http://xbrl.org/2006/xbrldi">
  <unit id="usd"><measure>iso4217:USD</measure></unit>
  <context id="cloud">
    <entity><identifier>0000789019</identifier>
      <segment><d:explicitMember dimension="us-gaap:StatementBusinessSegmentsAxis"
        >msft:IntelligentCloudMember</d:explicitMember></segment>
    </entity>
    <period><startDate>2023-07-01</startDate><endDate>2024-06-30</endDate></period>
  </context>
</xbrl>"""


def parse(sample=SAMPLE, references=REFERENCES):
    return read_facts(etree.fromstring(sample), etree.fromstring(references))


class MicrosoftCase(unittest.TestCase):
    def setUp(self):
        self.case = json.loads(REFERENCE.read_bytes())
        self.cloud = self.case["rows"][0]

    def test_source_manifest_and_reconciliation(self):
        validate(self.case)
        self.assertEqual(self.case["rows"][-1]["income"], [109433, 109433, 128528])
        self.assertEqual(self.case["rows"][-1]["revenue"], [245122, 245122, 281724])
        if folder := os.environ.get("PAL_MSFT_ORIGINALS"):
            verify(Path(folder), self.case)

    def test_recast_flips_profit_growth_but_comparable_margin_declines(self):
        def growth(metric):
            old, revised, current = map(Decimal, self.cloud[metric])
            return [str(round(100 * (current / x - 1), 2)) for x in (old, revised)]

        self.assertEqual(growth("income"), ["-10.07", "17.92"])
        self.assertEqual(growth("revenue"), ["0.86", "21.50"])
        margins = [Decimal(p) / r for p, r in zip(self.cloud["income"], self.cloud["revenue"])]
        self.assertEqual(round(10000 * (margins[2] - margins[1])), -127)

    def test_false_total_even_when_column_still_sums(self):
        self.cloud["income"][1] += 1
        self.case["rows"][-1]["income"][1] += 1
        with self.assertRaisesRegex(ValueError, "altered consolidated"):
            validate(self.case)

    def test_rejects_wrong_amount_or_wrong_type(self):
        for v in (87465, 87464.0, True, "87464"):
            with self.subTest(v=v), self.assertRaises(ValueError):
                self.cloud["revenue"][1] = v
                validate(self.case)

    def test_rejects_backdated_evidence_and_mismatched_urls(self):
        for field, replacement in (
            ("available", "2024-07-30T20:06:22Z"),
            ("url", "https://invalid.example/path"),
        ):
            with self.subTest(field=field), self.assertRaises(ValueError):
                case = json.loads(REFERENCE.read_bytes())
                case["sources"][1][field] = replacement
                validate(case)

    def test_acceptance_time_uses_seconds_and_an_explicit_zone(self):
        doc = DOCUMENTS[0]
        recent = {
            "accessionNumber": [doc[3]],
            "acceptanceDateTime": [doc[2]],
            "form": ["10-K"],
            "primaryDocument": [doc[4]],
        }
        verify_date(doc, recent)
        for stamp in ("2024-07-30T20:06:22", "2024-07-30T20:06:21Z"):
            with self.subTest(stamp=stamp), self.assertRaisesRegex(ValueError, "timestamp"):
                verify_date(doc, dict(recent, acceptanceDateTime=[stamp]))

    def test_changed_bytes_fail_before_parsing(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "changed.htm"
            p.write_text("<not xml")
            with self.assertRaisesRegex(ValueError, "SHA-256"):
                parse_xml(p, self.case["sources"][0]["sha256"])

    def test_explicit_annual_dimension_and_hidden_negative_sign(self):
        key = (2024, "Intelligent Cloud", "income")
        self.assertEqual(parse(), {key: 37813})
        self.assertEqual(parse(SAMPLE.replace('scale="6"', 'scale="6" sign="-"')), {key: -37813})

    def test_conflicting_duplicate_context_is_not_accepted(self):
        dup = SAMPLE[SAMPLE.index("<tr>") : SAMPLE.index("</tr>") + 5].replace("37,813", "49,584")
        with self.assertRaisesRegex(ValueError, "Duplicate fact"):
            parse(SAMPLE.replace("</table>", dup + "</table>"))

    def test_wrong_year_scale_issuer_currency_or_axis_is_not_comparable(self):
        for previous, changed in (
            ("2023-07-01", "2024-04-01"),
            ('scale="6"', 'scale="3"'),
            (CIK, "0000000001"),
            ("iso4217:USD", "iso4217:EUR"),
            ("StatementBusinessSegmentsAxis", "GeographicalAxis"),
        ):
            with self.subTest(changed=changed), self.assertRaises(ValueError):
                parse(SAMPLE.replace(previous, changed), REFERENCES.replace(previous, changed))
