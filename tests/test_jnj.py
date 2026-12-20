"""Reproduce the JNJ growth bridges. Set PAL_JNJ_ORIGINALS for filing checks."""
import hashlib
import json
import os
import unittest
from datetime import date, timedelta
from decimal import Decimal
from pathlib import Path

from lxml import etree

ROOT = Path(__file__).resolve().parents[1]
CIK = "0000200406"
TAG = "RevenueFromContractWithCustomerExcludingAssessedTax"
MEMBERS = {
    "total": (),
    "darzalex": ("Oncology", "DARZALEX"),
    "caplyta": ("Neuroscience", "CAPLYTA"),
    "stelara": ("Immunology", "Stelara"),
    "tremfya": ("Immunology", "Tremfya"),
}


def series_changes(series, i):
    return {key: row[i] - row[i - 1] for key, row in series.items()}


def period(source):
    return source["start"], source["end"]


def text(node):
    return " ".join(" ".join(node.itertext()).split())


class JohnsonAndJohnson(unittest.TestCase):
    def setUp(self):
        self.j = json.loads((ROOT / "data/jnj.json").read_text())
        self.q = self.j["quarter"]
        self.sources = [*self.j["sources"], self.q["source"]]

    def test_J1_same_period_and_scope_bridge(self):
        self.assertEqual((self.j["ticker"], self.j["unit"], self.j["concept"]),
                         ("JNJ", "USD millions", TAG))
        f = self.j["sales"]
        self.assertEqual(f["original"] - f["removed"], f["prior"])
        self.assertEqual(f["removed"], 14953)
        growth = [100 * (Decimal(f["current"]) / f[k] - 1) for k in ("original", "prior")]
        self.assertEqual([f"{x:.2f}" for x in growth], ["-10.31", "6.46"])
        self.assertEqual(period(self.sources[0]), ("2022-01-03", "2023-01-01"))
        self.assertEqual(self.j["years"], [2023, 2024, 2025])

        panel = json.loads((ROOT / "data/universe.json").read_text())
        company, = (issuer for issuer in panel if issuer["cik"] == CIK)
        observations = company["facts"]["us-gaap"][TAG]["units"]["USD"]
        for version, year, key in ((0, 0, "original"), (1, 0, "prior"), (1, 1, "current")):
            source = self.sources[version]
            matches = {
                Decimal(row["val"]) for row in observations
                if (row["accn"], row["filed"]) == (source["accn"], source["filed"])
                and row["form"] == "10-K" and period(row) == period(self.sources[year])
            }
            self.assertEqual(matches, {f[key] * 1_000_000})

    def test_J2_J3_reported_sales_and_falsification(self):
        for series, i, expected in [
            (self.j["medicine"], 1, (2205, 1926, 0, -497, 523, 253, 279)),
            (self.j["medicine"], 2, (3437, 2681, 700, -4283, 1485, 2854, 56)),
            (self.q["medicine"], 1, (1553, 727, 270, -969, 652, 873, 556)),
        ]:
            delta = series_changes(series, i)
            remainder = delta["total"] - sum(delta[k] for k in MEMBERS if k != "total")
            residual = delta["total"] - delta["darzalex"] - delta["caplyta"]
            self.assertEqual((*(delta[k] for k in MEMBERS), remainder, residual), expected)
            self.assertGreater(delta["total"], 0)
            self.assertLess(2 * residual, delta["total"])
            self.assertLess(residual - delta["tremfya"], 0)
        self.assertEqual(self.q["years"], [2025, 2026])
        self.assertEqual(self.j["medicine"]["caplyta"], [0, 0, 700])
        self.assertEqual(self.q["medicine"]["caplyta"], [0, 270])
        self.assertLess(self.q["priorEnd"], self.j["acquired"])
        self.assertLess(self.j["acquired"], self.q["source"]["start"])

    def test_J3_currency_sensitivity_survives_rate_rounding(self):
        for i, series in enumerate((self.j["medicine"], self.q["medicine"])):
            def change(k):
                return Decimal(series[k][-2] * self.j["opsTenths"][k][i]) / 1000

            caplyta = series["caplyta"][-1] - series["caplyta"][-2]
            residual = change("total") - change("darzalex") - caplyta
            error = Decimal(series["total"][-2] + series["darzalex"][-2]) / 2000
            self.assertEqual(residual, Decimal(("-248.308", "180.416")[i]))
            self.assertGreater(abs(residual), error)
            self.assertLess(residual + error + Decimal(series["tremfya"][-2]) / 2000,
                            change("tremfya"))

    def test_J4_provenance_and_annual_continuity(self):
        self.assertEqual([s["year"] for s in self.sources], list(range(2022, 2027)))
        for i, s in enumerate(self.sources):
            a, b = map(date.fromisoformat, period(s))
            self.assertEqual((b - a).days + 1, 91 if i == 4 else 364)
            if i:
                self.assertEqual(a, date.fromisoformat(self.sources[i - 1]["end"]) + timedelta(days=1))
            self.assertLess(s["end"], s["filed"])
            self.assertLessEqual(s["filed"], "2026-06-30")
            self.assertEqual(s["accepted"][:10], s["filed"])
            self.assertRegex(s["sha256"], r"^[0-9a-f]{64}$")
            suffix = s["accn"].replace("-", "") + "/jnj-" + s["end"].replace("-", "") + ".htm"
            self.assertEqual(s["url"], "https://www.sec.gov/Archives/edgar/data/200406/" + suffix)
        if folder := os.environ.get("PAL_JNJ_ORIGINALS"):
            self.check_originals(Path(folder))

    def check_originals(self, folder):
        """Compare exact annual and quarterly amounts, geographic scope and operating rates."""
        sub = json.loads((folder / f"CIK{CIK}.json").read_bytes())["filings"]["recent"]
        for i, s in enumerate(self.sources):
            file = s["url"].split("/")[-1]
            j = sub["accessionNumber"].index(s["accn"])
            for field, value in [
                ("filingDate", s["filed"]), ("reportDate", s["end"]), ("primaryDocument", file),
                ("form", "10-Q" if i == 4 else "10-K"),
                ("acceptanceDateTime", s["accepted"]),
            ]:
                self.assertEqual(sub[field][j], value)
            raw = (folder / file).read_bytes()
            self.assertEqual(hashlib.sha256(raw).hexdigest(), s["sha256"])
            root = etree.fromstring(raw, etree.XMLParser(no_network=True, resolve_entities=False))
            fact = self.facts(root)
            sales = self.j["sales"]
            if i < 2:
                self.assertEqual(fact(period(s)), sales["original" if i == 0 else "current"])
            if i == 0:
                self.assertEqual(fact(period(s), ("jnj:ConsumerMember",)), sales["removed"])
            if i == 1:
                self.assertEqual(fact(period(self.sources[0])), sales["prior"])
                self.assertEqual(fact(period(self.sources[0]),
                                      tag="DisposalGroupIncludingDiscontinuedOperationRevenue"),
                                 sales["removed"])
            if i == 0:
                continue
            if i == 4:
                target = [(self.q["priorStart"], self.q["priorEnd"]), period(s)]
                series = self.q["medicine"]
            else:
                target = [period(x) for x in self.sources[1:i + 1]]
                series = self.j["medicine"]
            for key, members in MEMBERS.items():
                if key == "caplyta" and i < 3:
                    continue  # this line first appears with the acquisition
                dims = ["jnj:" + m + "Member" for m in ("InnovativeMedicine", *members)]
                for col, interval in enumerate(target):
                    self.assertEqual(fact(interval, dims), series[key][col])
                    if key == "caplyta":
                        self.assertEqual(fact(interval, [*dims, "country:US"]), series[key][col])
                        self.assertEqual(fact(interval, [*dims, "us-gaap:NonUsMember"]), 0)
            if i >= 3:
                # Rows in MD&A show current, prior, total change, operational change and FX.
                rows = [text(n).replace("$", "").replace(",", "").replace("%", "").split()
                        for n in root.findall(".//{*}tr")]
                for key, name in (("total", "Total Innovative Medicine Sales"),
                                  ("darzalex", "DARZALEX"), ("tremfya", "TREMFYA")):
                    prefix = name.split() + [str(v) for v in series[key][-2:][::-1]]
                    rates = [Decimal(row[-2]) * 10 for row in rows
                             if len(row) == len(prefix) + 3 and row[:-3] == prefix]
                    self.assertEqual(rates, [self.j["opsTenths"][key][i - 3]])
                self.assertIn("Acquired with Intra-Cellular Therapies on April 2, 2025", text(root))

    def facts(self, root):
        contexts = {}
        for c in root.findall(".//{*}context"):
            if c.findtext(".//{*}identifier") == CIK and c.find(".//{*}typedMember") is None:
                contexts[c.get("id")] = (
                    (c.findtext(".//{*}startDate"), c.findtext(".//{*}endDate")),
                    frozenset(x.text for x in c.findall(".//{*}explicitMember")),
                )
        usd = {u.get("id") for u in root.findall(".//{*}unit")
               if [m.text for m in u] == ["iso4217:USD"]}
        amounts = {}
        for n in root.findall(".//{*}nonFraction"):
            if n.get("name") not in {"us-gaap:" + TAG,
                                      "us-gaap:DisposalGroupIncludingDiscontinuedOperationRevenue"}:
                continue
            key = n.get("name"), contexts.get(n.get("contextRef"))
            if n.get("unitRef") not in usd or n.get("scale") != "6" or n.get("sign"):
                continue
            value = 0 if n.get("format") == "ixt:fixed-zero" else int(text(n).replace(",", ""))
            amounts.setdefault(key, set()).add(value)

        def read(interval, members=(), tag=TAG):
            k = "us-gaap:" + tag, (interval, frozenset(members))
            self.assertIn(k, amounts)
            self.assertEqual(len(amounts[k]), 1)
            return next(iter(amounts[k]))

        return read
