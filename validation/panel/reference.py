"""Construct the reference from full Companyfacts responses with SQLite and Decimal.

This file deliberately has no imports from the application. Run from the project
root with python validation/panel/reference.py ../universe --out /tmp/panel-check.
"""

import argparse
import csv
import hashlib
import io
import json
import re
import sqlite3
from collections import Counter
from contextlib import closing
from datetime import date
from decimal import Decimal
from pathlib import Path


ISSUERS = {
    "JNJ": 200406, "IBM": 51143, "GE": 40545, "PFE": 78003,
    "T": 732717, "MMM": 66740, "AAPL": 320193, "TSLA": 1318605,
    "AMZN": 1018724, "MSFT": 789019, "GOOGL": 1652044, "NVDA": 1045810,
}
RESERVED = {"AMZN", "MSFT", "GOOGL", "NVDA"}
CONCEPTS = (
    "Revenues", "RevenueFromContractWithCustomerExcludingAssessedTax", "SalesRevenueNet",
    "NetIncomeLoss", "OperatingIncomeLoss",
    "IncomeLossFromContinuingOperationsBeforeIncomeTaxesExtraordinaryItemsNoncontrollingInterest",
    "GrossProfit", "EarningsPerShareDiluted", "EarningsPerShareBasic",
    "WeightedAverageNumberOfDilutedSharesOutstanding", "ResearchAndDevelopmentExpense",
    "CostOfRevenue",
)
UNITS = ("USD", "USD/shares", "shares")
HEADER = ("split,ticker,cik,concept,unit,start,end,next_start,next_end,accn,filed,"
          "next_accn,next_filed,original,prior,current,changed,reversal").split(",")
REASONS = (
    "matched", "no_next_period", "ambiguous_accession", "nonconsecutive",
    "missing_prior", "missing_current", "date_conflict", "amount_conflict", "interval_conflict",
)
CHECKS = (
    "selected_annual_observations", "identical_duplicates", "in_window_accessions",
    "current_observations",
) + REASONS + (
    "changed", "unchanged", "up", "down", "reversals", "changed_filing_pairs",
    "matched_filing_pairs",
)

# Keep amounts as canonical strings. SQLite numeric storage can lose significant
# digits in large dollar amounts. Decimal comparisons are performed in Python.
SCHEMA = """
CREATE TABLE raw(
    accn TEXT NOT NULL, filed TEXT NOT NULL,
    start TEXT NOT NULL, end TEXT NOT NULL,
    concept TEXT NOT NULL, unit TEXT NOT NULL, value TEXT NOT NULL
);
"""
VIEWS = """
CREATE TABLE filings AS
    SELECT accn, MAX(end) period_end, MIN(filed) filed,
           COUNT(DISTINCT filed) filing_dates
    FROM raw
    GROUP BY accn
    HAVING MAX(end) BETWEEN '2014-01-01' AND '2025-12-31';

CREATE TABLE years AS
    WITH annual AS (
        SELECT period_end, MIN(accn) accn, COUNT(*) n
        FROM filings GROUP BY period_end
    )
    SELECT *, LEAD(period_end) OVER(ORDER BY period_end) next_end,
              LEAD(n) OVER(ORDER BY period_end) next_n,
              LEAD(accn) OVER(ORDER BY period_end) next_accn
    FROM annual;

CREATE TABLE cells AS
    SELECT accn, start, end, concept, unit,
           MIN(value) value, COUNT(DISTINCT value) nvalues
    FROM raw
    GROUP BY accn, start, end, concept, unit;

CREATE TABLE current_cells AS
    SELECT c.*, f.filed, f.filing_dates,
           COUNT(*) OVER(PARTITION BY c.accn, c.concept, c.unit) nintervals
    FROM cells c JOIN filings f ON f.accn=c.accn AND f.period_end=c.end;

CREATE INDEX ci ON cells(accn, start, end, concept, unit);
CREATE INDEX yi ON current_cells(accn, start, concept, unit);
"""

# A current cell gets one and only one outcome. If multiple next accessions
# exist, do not select either one for scoring. The temporary join to MIN(accn)
# only identifies the rejected year; the count check precedes all matching.
COMPARE = """
SELECT a.concept, a.unit, a.start, a.end, z.start next_start, y.next_end,
       a.accn, a.filed, y.next_accn, f.filed next_filed,
       a.value original, b.value prior, z.value current,
       CASE
         WHEN y.next_end IS NULL THEN 'no_next_period'
         WHEN y.n != 1 OR y.next_n != 1 THEN 'ambiguous_accession'
         WHEN a.filing_dates != 1 OR f.filing_dates != 1 OR f.filed <= a.filed THEN 'date_conflict'
         WHEN julianday(y.next_end) - julianday(a.end) NOT BETWEEN 350 AND 380
              THEN 'nonconsecutive'
         WHEN b.accn IS NULL THEN 'missing_prior'
         WHEN z.accn IS NULL THEN 'missing_current'
         WHEN a.nintervals != 1 OR z.nintervals != 1 THEN 'interval_conflict'
         WHEN a.nvalues != 1 OR b.nvalues != 1 OR z.nvalues != 1 THEN 'amount_conflict'
         ELSE 'matched'
       END AS reason
FROM current_cells a
JOIN years y ON y.period_end = a.end
LEFT JOIN filings f ON f.accn = y.next_accn
LEFT JOIN cells b ON b.accn=y.next_accn AND b.start=a.start AND b.end=a.end
                  AND b.concept=a.concept AND b.unit=a.unit
LEFT JOIN current_cells z ON z.accn=y.next_accn AND z.start=date(a.end, '+1 day')
                          AND z.concept=a.concept AND z.unit=a.unit
ORDER BY a.end, a.concept, a.unit, a.start, a.accn
"""


def canonical(x):
    if type(x) not in (int, Decimal):
        raise ValueError("Expected a JSON number, read with parse_float=Decimal")
    value = Decimal(x)
    if not value.is_finite():
        raise ValueError("Nonfinite amount")
    if not value:
        return "0"
    text = format(value, "f")
    return text.rstrip("0").rstrip(".") if "." in text else text


def parse_date(s):
    parsed = date.fromisoformat(s)
    if parsed.isoformat() != s:
        raise ValueError(f"Expected a canonical ISO day, got {s!r}")
    return parsed


def observations(company):
    tags = company["facts"]["us-gaap"]
    for concept in CONCEPTS:
        units = tags.get(concept, {}).get("units", {})
        for unit in UNITS:
            for item in units.get(unit, ()):
                if item.get("form") != "10-K" or "start" not in item:
                    continue
                start, end, filed = (parse_date(item[k]) for k in ("start", "end", "filed"))
                if not 350 <= (end-start).days + 1 <= 380:
                    continue
                if not end <= filed <= date(2026, 6, 30):
                    continue
                if not re.fullmatch(r"[0-9]{10}-[0-9]{2}-[0-9]{6}", item["accn"]):
                    raise ValueError(f"Malformed accession {item['accn']!r}")
                yield (item["accn"], item["filed"], item["start"], item["end"],
                       concept, unit, canonical(item["val"]))


def identity(ticker):
    return dict(split="holdout" if ticker in RESERVED else "dev",
                ticker=ticker, cik=f"{ISSUERS[ticker]:010d}")


def evaluate(ticker, company):
    if company["cik"] != ISSUERS[ticker]:
        raise ValueError(f"File for {ticker} has the wrong CIK")
    counts = Counter({key: 0 for key in CHECKS})
    rows = []
    with closing(sqlite3.connect(":memory:")) as db:
        db.row_factory = sqlite3.Row
        db.executescript(SCHEMA)
        db.executemany("INSERT INTO raw VALUES (?, ?, ?, ?, ?, ?, ?)", observations(company))
        db.executescript(VIEWS)
        counts["selected_annual_observations"] = db.execute("SELECT count(*) FROM raw").fetchone()[0]
        counts["identical_duplicates"] = db.execute(
            "SELECT count(*) - (SELECT count(*) FROM (SELECT DISTINCT * FROM raw)) FROM raw"
        ).fetchone()[0]
        counts["in_window_accessions"] = db.execute("SELECT count(*) FROM filings").fetchone()[0]
        counts["current_observations"] = db.execute("SELECT count(*) FROM current_cells").fetchone()[0]
        for candidate in db.execute(COMPARE):
            values = dict(candidate)
            reason = values.pop("reason")
            counts[reason] += 1
            if reason != "matched":
                continue
            a,b,c = (Decimal(values[key]) for key in ("original", "prior", "current"))
            changed = int(a != b)
            reversal = int(0 < min(a,b) < c < max(a,b))
            counts["changed" if changed else "unchanged"] += 1
            counts["up"] += int(b > a)
            counts["down"] += int(b < a)
            counts["reversals"] += reversal
            rows.append(dict(**identity(ticker), **values, changed=changed, reversal=reversal))
    counts["changed_filing_pairs"] = len({(r["accn"],r["next_accn"]) for r in rows if r["changed"]})
    counts["matched_filing_pairs"] = len({(r["accn"],r["next_accn"]) for r in rows})
    if counts["current_observations"] != sum(counts[r] for r in REASONS):
        raise ValueError("Candidate accounting does not balance")
    if counts["up"]+counts["down"] != counts["changed"]:
        raise ValueError("Direction counts do not balance")
    return rows, dict(counts)


def encode(headers, rows):
    buffer = io.StringIO(newline="")
    writer = csv.DictWriter(buffer, fieldnames=headers, lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)
    return buffer.getvalue().encode("utf-8")


def generate(directory):
    rows, coverage = [], []
    for ticker, cik in ISSUERS.items():
        source = (directory / f"CIK{cik:010d}.json").read_bytes()
        data = json.loads(source, parse_float=Decimal)
        records, counts = evaluate(ticker, data)
        if not counts["in_window_accessions"]:
            raise ValueError(f"No eligible accession for {ticker}")
        rows.extend(records)
        coverage.append(dict(**identity(ticker), sha256=hashlib.sha256(source).hexdigest(), **counts))
    return {
        "reference.csv": encode(HEADER, rows),
        "coverage.csv": encode(("split","ticker","cik","sha256", *CHECKS), coverage)
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    results = generate(args.directory)
    args.out.mkdir(exist_ok=True, parents=True)
    for name, content in results.items():
        (args.out / name).write_bytes(content)
        print(name, hashlib.sha256(content).hexdigest())
