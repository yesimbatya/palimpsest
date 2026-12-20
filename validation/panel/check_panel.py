"""Verify saved labels against the announced hashes, dates, and coverage ledger."""
import csv
from collections import Counter
from datetime import date, timedelta
from decimal import Decimal
import hashlib
from pathlib import Path

ROOT = Path(__file__).resolve().parent
PINNED = {
    "reference.py": "f18121672af837114935a206794fdc3775cf3175733a73493a1751522e553315",
    "reference.csv": "68b52924e85e92e71e5db3bb32c68b6cd575bbc14cb6cc9a9967b028c1d2caf2",
    "coverage.csv": "4d0099a04a6e51ab0c4c8ae1e4981e84410981420ff3fa33d1285ecec0177eb4",
}

def require(condition, message):
    if not condition:
        raise ValueError(message)


def verify(directory=ROOT):
    for filename, expected in PINNED.items():
        require(hashlib.sha256((directory/filename).read_bytes()).hexdigest() == expected,
                f"{filename} differs from its commitment")
    counts, keys = {}, set()
    with (directory / "reference.csv").open(newline="") as f:
        for row in csv.DictReader(f):
            key = tuple(row[k] for k in ("cik","start","end","concept","unit","accn","next_accn"))
            require(key not in keys, f"Duplicate pair in {key}")
            keys.add(key)
            first, last, following, final, filing, next_filing = (
                date.fromisoformat(row[k]) for k in
                ("start","end","next_start","next_end","filed","next_filed"))
            require(last + timedelta(days=1) == following and
                    350 <= (last - first).days + 1 <= 380 and
                    350 <= (final - following).days + 1 <= 380, f"Incorrect date match in {key}")
            require(last <= filing < next_filing <= date(2026,6,30) and final <= next_filing,
                    f"Incorrect filing calendar in {key}")
            require(2014 <= last.year < 2026 and 2014 <= final.year < 2026,
                    f"Out of evaluation window in {key}")
            a,b,c = (Decimal(row[k]) for k in ("original","prior","current"))
            flip = a > 0 and b > 0 and ((a < c < b) or (b < c < a))
            require(int(row["changed"]) == int(a != b) and int(row["reversal"]) == int(flip),
                    f"Reference label disagrees with source amounts in {key}")
            bucket = counts.setdefault((row["split"], row["ticker"], row["cik"]), Counter())
            bucket.update(matched=1, changed=int(a != b), unchanged=int(a == b),
                          up=int(a < b), down=int(a > b), reversals=int(flip))
    with (directory / "coverage.csv").open(newline="") as f:
        for ledger in csv.DictReader(f):
            identity = ledger["split"], ledger["ticker"], ledger["cik"]
            observed = counts.pop(identity)
            for name, number in observed.items():
                require(number == int(ledger[name]), f"Bad ledger {identity}, {name}")
            outcomes = ("matched","no_next_period","ambiguous_accession","nonconsecutive",
                        "missing_prior","missing_current","date_conflict","amount_conflict",
                        "interval_conflict")
            require(sum(int(ledger[k]) for k in outcomes) == int(ledger["current_observations"]),
                    f"Unbalanced coverage {identity}")
    require(not counts, "Missing issuer in coverage ledger")


if __name__ == "__main__":
    verify()
    print("Reference commitments, dates, labels and coverage reconcile.")
