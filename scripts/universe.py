"""Pin and verify a fixed annual panel. All operations are local and read-only by default."""
import argparse
from datetime import date
from decimal import Decimal
from hashlib import sha256
import json
from pathlib import Path
import re

DATA = Path(__file__).resolve().parents[1] / "data"
PANEL = {
    "JNJ": "0000200406", "IBM": "0000051143", "GE": "0000040545",
    "PFE": "0000078003", "T": "0000732717", "MMM": "0000066740",
    "AAPL": "0000320193", "TSLA": "0001318605", "AMZN": "0001018724",
    "MSFT": "0000789019", "GOOGL": "0001652044", "NVDA": "0001045810",
}
CONCEPTS = (
    "Revenues", "RevenueFromContractWithCustomerExcludingAssessedTax", "SalesRevenueNet",
    "NetIncomeLoss", "OperatingIncomeLoss",
    "IncomeLossFromContinuingOperationsBeforeIncomeTaxesExtraordinaryItemsNoncontrollingInterest",
    "GrossProfit", "EarningsPerShareDiluted", "EarningsPerShareBasic",
    "WeightedAverageNumberOfDilutedSharesOutstanding", "ResearchAndDevelopmentExpense", "CostOfRevenue",
)
UNITS = ("USD", "USD/shares", "shares")
FROM = "2014-01-01"
TO = "2025-12-31"
CUTOFF = "2026-06-30"
BASE = "https://data.sec.gov/api/xbrl/companyfacts/"
FIELDS = ("start", "end", "accn", "filed", "form")


def encode(obj, *, pretty=False):
    options = {"indent": 2} if pretty else {"separators": (",", ":")}
    return (json.dumps(obj, ensure_ascii=False, **options) + "\n").encode("utf-8")


def number(value):
    if type(value) not in (int, Decimal) or not Decimal(value).is_finite():
        raise ValueError("Expected finite Companyfacts number")
    x = Decimal(value)
    if abs(x.as_tuple().exponent) > 100 or len(x.as_tuple().digits) > 100:
        raise ValueError("Out-of-range numeric precision")
    return format(x, "f")


def as_day(value):
    d = date.fromisoformat(value)
    if d.isoformat() != value:
        raise ValueError(f"Noncanonical date {value}")
    return d


def project(raw, ticker):
    obj = json.loads(raw, parse_float=Decimal, parse_int=Decimal)
    cik = PANEL[ticker]
    if obj.get("cik") != int(cik) or not obj.get("entityName"):
        raise ValueError(f"{ticker} missing identity or wrong CIK")
    facts = obj["facts"]["us-gaap"]
    qualified = []
    latest = {}
    for concept in CONCEPTS:
        available = facts.get(concept, {}).get("units", {})
        for unit in UNITS:
            for row in available.get(unit, []):
                if row.get("form") != "10-K" or "start" not in row:
                    continue
                filed = as_day(row["filed"])
                if row["filed"] > CUTOFF:
                    continue
                end = as_day(row["end"])
                days = (end - as_day(row["start"])).days + 1
                if not 350 <= days <= 380:
                    continue
                accn = row["accn"]
                if not re.fullmatch(r"[0-9]{10}-[0-9]{2}-[0-9]{6}", accn) or end > filed:
                    raise ValueError(f"Invalid accession or end after filing in {ticker}")
                latest[accn] = max(latest.get(accn, ""), row["end"])
                qualified.append((concept, unit, row))

    # Keep the whole accession outside the panel if its latest eligible end
    # is outside the window. Filtering row dates alone leaks comparative rows.
    result = {}
    for concept, unit, row in qualified:
        if FROM <= row["end"] <= latest[row["accn"]] <= TO:
            record = {k: row[k] for k in FIELDS}
            record["val"] = number(row["val"])
            units = result.setdefault(concept, {"units": {}})["units"]
            units.setdefault(unit, []).append(record)
    if not result:
        raise ValueError(f"No qualifying 10-K records in {ticker}")
    return {"ticker": ticker, "cik": cik, "entityName": obj["entityName"], "facts": {"us-gaap": result}}


def metadata(data):
    return {"sha256": sha256(data).hexdigest(), "bytes": len(data)}


def source_record(issuer, digest):
    rows = [r for concept in issuer["facts"]["us-gaap"].values()
            for series in concept["units"].values() for r in series]
    return {
        "ticker": issuer["ticker"], "cik": issuer["cik"],
        "url": BASE + "CIK" + issuer["cik"] + ".json",
        **digest, "observations": len(rows), "accessions": len({r["accn"] for r in rows}),
        "projectionSha256": sha256(encode(issuer)).hexdigest(),
    }


def manifest(panel, sources):
    blob = encode(panel)
    return blob, {**metadata(blob), "filingCutoff": CUTOFF, "endFrom": FROM,
                  "endThrough": TO, "sources": sources}


def build(originals, pins=None):
    panel, sources = [], []
    for index, (ticker, cik) in enumerate(PANEL.items()):
        path = originals / f"CIK{cik}.json"
        if path.is_symlink() or not path.is_file() or path.stat().st_size > 50_000_000:
            raise ValueError(f"{path.name} missing, linked or oversized")
        raw = path.read_bytes()
        digest = metadata(raw)
        if pins and digest["sha256"] != pins[index]["sha256"]:
            raise ValueError(f"{path.name} hash mismatch")
        issuer = project(raw, ticker)
        panel.append(issuer)
        sources.append(source_record(issuer, digest))
    return manifest(panel, sources)


def verify(originals=None, directory=DATA):
    blob = (directory / "universe.json").read_bytes()
    pinned = (directory / "panel-sources.json").read_bytes()
    pins = json.loads(pinned)
    if metadata(blob) != {k: pins[k] for k in ("sha256", "bytes")}:
        raise ValueError("universe.json changed")
    panel = json.loads(blob)
    if [(x["ticker"], x["cik"]) for x in panel] != list(PANEL.items()):
        raise ValueError("universe.json issuer identities or order changed")
    sources = []
    for issuer, src in zip(panel, pins["sources"], strict=True):
        if not re.fullmatch("[a-f0-9]{64}", src["sha256"]) or src["bytes"] <= 0:
            raise ValueError(f"Invalid source digest for {issuer['ticker']}")
        sources.append(source_record(issuer, {k: src[k] for k in ("sha256", "bytes")}))
    if originals is not None:
        rebuilt, check = build(originals, pins["sources"])
    else:
        rebuilt, check = manifest(panel, sources)
    if rebuilt != blob:
        raise ValueError("universe.json differs from rebuilt projection")
    if encode(check, pretty=True) != pinned:
        raise ValueError("panel-sources.json differs from rebuilt provenance")
    return check


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("originals", type=Path, nargs="?", help="Folder of 12 original JSON files")
    parser.add_argument("--output", type=Path, help="Write a new candidate to a fresh folder only")
    args = parser.parse_args()
    if args.output is not None:
        if not args.originals:
            parser.error("--output requires originals")
        blob, check = build(args.originals)
        args.output.mkdir(parents=True, exist_ok=False)
        (args.output / "universe.json").write_bytes(blob)
        (args.output / "panel-sources.json").write_bytes(encode(check, pretty=True))
    check = verify(args.originals, args.output or DATA)
    sources = check["sources"]
    mode = "Originals and panel" if args.originals else "Packaged panel"
    print(f"{mode} verified. {len(sources)} issuers, "
          f"{sum(x['accessions'] for x in sources)} filings, "
          f"{sum(x['observations'] for x in sources)} observations. "
          f"SHA-256 {check['sha256']}")


if __name__ == "__main__":
    main()
