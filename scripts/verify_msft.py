"""Verify the Microsoft case from locally saved SEC originals. See docs/msft.md."""

import argparse
import hashlib
import json
import re
from datetime import UTC, datetime
from pathlib import Path

from lxml import etree

REFERENCE = Path(__file__).resolve().parents[1] / "data" / "msft.json"
CIK = "0000789019"
BASE = "https://www.sec.gov/Archives/edgar/data/789019/"
COVER = "msft-20241203.htm"
COVER_HASH = "3e47be10502cdd584821ede0a0f294b2f5af35e159387f35066de829cbb4f385"
# The SEC publication manifest is mutable. Check the specific accession records.
DOCUMENTS = (
    (
        "S1",
        "FY 2024 Form 10-K",
        "2024-07-30T20:06:22Z",
        "0000950170-24-087843",
        "msft-20240630.htm",
        "Note 19 · Segment information · p. 92",
    ),
    (
        "S2",
        "FY 2025 Form 10-K",
        "2025-07-30T20:11:40Z",
        "0000950170-25-100235",
        "msft-20250630.htm",
        "Note 18 · Segment information · p. 84 and Note 1 · Recast",
    ),
    (
        "S3",
        "FY 2024 recast · Form 8-K, Exhibit 99.1",
        "2024-12-03T21:00:37Z",
        "0000950170-24-132722",
        "msft-ex99_1.htm",
        "Note 19 · Segment information · p. 60",
    ),
)
SEGMENTS = {
    "msft:IntelligentCloudMember": "Intelligent Cloud",
    "msft:ProductivityAndBusinessProcessesMember": "Productivity and Business Processes",
    "msft:MorePersonalComputingMember": "More Personal Computing",
    None: "Total",
}
METRICS = {
    "us-gaap:OperatingIncomeLoss": "income",
    "us-gaap:RevenueFromContractWithCustomerExcludingAssessedTax": "revenue",
}
NOTE_CONCEPTS = {
    **METRICS,
    "us-gaap:CostOfGoodsAndServicesSold": "cost",
    "us-gaap:OperatingExpenses": "expenses",
}
BLOCKS = {
    "us-gaap:ReconciliationOfRevenueFromSegmentsToConsolidatedTextBlock",
    "us-gaap:ScheduleOfSegmentReportingInformationBySegmentTextBlock",
}
IX = "{http://www.xbrl.org/2013/inlineXBRL}"
XBRL = "{http://www.xbrl.org/2003/instance}"
MEMBER = "{http://xbrl.org/2006/xbrldi}explicitMember"


def require(ok, message):
    if not ok:
        raise ValueError(message)


def metadata(doc, digest):
    key, title, date, accession, filename, locator = doc
    url = BASE + accession.replace("-", "") + "/" + filename
    return {
        "id": key,
        "title": title,
        "available": date,
        "url": url,
        "locator": locator,
        "sha256": digest,
    }


def validate(case):
    """Check structural and accounting invariants without access to the originals."""
    require(set(case) == {"sources", "rows"}, "Invalid case keys")
    for doc, source in zip(DOCUMENTS, case["sources"], strict=True):
        digest = source["sha256"]
        require(re.fullmatch("[a-f0-9]{64}", digest), "Malformed source hash")
        require(source == metadata(doc, digest), f"{doc[0]} source metadata mismatch")
    rows = case["rows"]
    require([r["label"] for r in rows] == list(SEGMENTS.values()), "Segment roster mismatch")
    for row in rows:
        require(set(row) == {"label", *METRICS.values()}, "Invalid row keys")
        for metric in METRICS.values():
            series = row[metric]
            require(
                len(series) == 3 and all(type(x) is int for x in series),
                "Expected three integer USD million amounts",
            )
    for metric in METRICS.values():
        total = rows[-1][metric]
        require(total[0] == total[1], f"Recast altered consolidated {metric}")
        for i, value in enumerate(total):
            require(
                value == sum(row[metric][i] for row in rows[:-1]),
                f"{metric} column {i} fails consolidation",
            )


def verify_date(doc, recent):
    key, _, date, accession, filename, _ = doc
    i = recent["accessionNumber"].index(accession)
    stamp = datetime.fromisoformat(recent["acceptanceDateTime"][i])
    require(
        stamp.tzinfo is not None and stamp.astimezone(UTC) == datetime.fromisoformat(date),
        f"{key} SEC timestamp mismatch",
    )
    expected = ("8-K", COVER) if key == "S3" else ("10-K", filename)
    require((recent["form"][i], recent["primaryDocument"][i]) == expected, f"{key} filing mismatch")


def parse_xml(path, digest):
    data = path.read_bytes()
    require(hashlib.sha256(data).hexdigest() == digest, f"{path.name} SHA-256 mismatch")
    return etree.fromstring(data, parser=etree.XMLParser(no_network=True, resolve_entities=False))


def read_facts(document, references, locator=None):
    """Read the segment note by XBRL dimensions rather than assuming a column order."""
    tables = [
        table
        for table in document.iter("{http://www.w3.org/1999/xhtml}table")
        if any(a.get("name") in BLOCKS for a in table.iterancestors(IX + "nonNumeric"))
    ]
    require(len(tables) == 1, "Expected exactly one segment note table")
    if locator:
        note = tables[0].xpath(
            'normalize-space(preceding::*[local-name()="p" and starts-with(normalize-space(), "NOTE ")][1])'
        )
        page = tables[0].xpath(
            'normalize-space(following::*[local-name()="p" and not(ancestor::*[local-name()="table"])'
            " and number(normalize-space())=number(normalize-space())][1])"
        )
        expected = re.match(r"Note (\d+) · Segment information · p\. (\d+)", locator)
        require(
            expected
            and note == f"NOTE {expected[1]} — SEGMENT INFORMATION AND GEOGRAPHIC DATA"
            and page == expected[2],
            "Printed note or page changed",
        )
    contexts = {x.get("id"): x for x in references.iter(XBRL + "context")}
    units = {
        u.get("id")
        for u in references.iter(XBRL + "unit")
        if len(u) == 1 and u.findtext(XBRL + "measure") == "iso4217:USD"
    }
    facts = {}
    for cell in tables[0].iter(IX + "nonFraction"):
        metric = NOTE_CONCEPTS.get(cell.get("name"))
        if not metric:
            continue
        require(
            cell.get("unitRef") in units
            and cell.get("scale") == "6"
            and cell.get("format") == "ixt:num-dot-decimal",
            "Expected USD millions",
        )
        raw = "".join(cell.itertext()).strip()
        require(
            re.fullmatch(r"\d{1,3}(,\d{3})*", raw) and cell.get("sign") in (None, "-"),
            "Unsupported amount",
        )
        c = contexts[cell.get("contextRef")]
        require(c.findtext(".//" + XBRL + "identifier") == CIK, "Wrong issuer")
        members = list(c.iter(MEMBER))
        require(
            not members
            or (
                len(members) == 1
                and members[0].get("dimension") == "us-gaap:StatementBusinessSegmentsAxis"
            ),
            "Unexpected segment dimensions",
        )
        label = SEGMENTS[members[0].text if members else None]
        end = c.findtext(".//" + XBRL + "endDate", "")
        year = int(end[:4])
        require(
            end == f"{year}-06-30" and c.findtext(".//" + XBRL + "startDate") == f"{year - 1}-07-01",
            "Wrong period",
        )
        key = (year, label, metric)
        require(key not in facts, f"Duplicate fact {key}")
        facts[key] = int((cell.get("sign") or "") + raw.replace(",", ""))
    return facts


def verify(folder, case):
    validate(case)
    record = json.loads((folder / f"CIK{CIK}.json").read_bytes())
    require(str(record["cik"]).zfill(10) == CIK, "Wrong submission history")
    for doc, source in zip(DOCUMENTS, case["sources"], strict=True):
        key, _, _, _, filename, _ = doc
        verify_date(doc, record["filings"]["recent"])
        document = parse_xml(folder / filename, source["sha256"])
        # The 8-K contains the XBRL contexts for the separately filed exhibit.
        refs = parse_xml(folder / COVER, COVER_HASH) if key == "S3" else document
        if key == "S3":
            require(
                any(a.get("href") == filename for a in refs.iter("{*}a")),
                "8-K does not link the exhibit",
            )
        if key == "S2":
            body = " ".join(" ".join(document.itertext()).split())
            require(
                "Prior period segment information has been recast" in body
                and "commercial components of Microsoft 365" in body,
                "Missing segment recast explanation",
            )
        facts = read_facts(document, refs, source["locator"])
        if key == "S2":
            # Check the cost bridge in docs/msft.md separately from the app's 24 values.
            for year, cost, expenses in ((2024, 29611, 20040), (2025, 40171, 21505)):
                cloud = (year, "Intelligent Cloud")
                require(
                    facts[*cloud, "cost"] == cost and facts[*cloud, "expenses"] == expenses,
                    f"Intelligent Cloud costs changed in {year}",
                )
                require(
                    facts[*cloud, "revenue"] - cost - expenses == facts[*cloud, "income"],
                    f"Intelligent Cloud income fails reconciliation in {year}",
                )
        columns = {"S1": [(2024, 0)], "S2": [(2024, 1), (2025, 2)], "S3": [(2024, 1)]}
        for year, i in columns[key]:
            for row in case["rows"]:
                for metric in METRICS.values():
                    ident = (year, row["label"], metric)
                    require(facts[ident] == row[metric][i], f"{key} mismatch at {ident}")


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("folder", type=Path, help="Local SEC originals directory")
    args = cli.parse_args()
    try:
        verify(args.folder, json.loads(REFERENCE.read_bytes()))
    except (OSError, ValueError, KeyError, IndexError, TypeError, etree.XMLSyntaxError) as exc:
        cli.exit(1, f"Microsoft verification failed: {exc}\n")
    print(
        "Microsoft verified. 24 values and 8 cross-checks from 3 segment notes. "
        "Both consolidated totals reconcile. All SEC timestamps and HTML hashes matched."
    )


if __name__ == "__main__":
    main()
