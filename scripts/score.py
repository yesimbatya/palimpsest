"""Run the shipped scanner and verify the frozen comparison and challenge scores.

From the project root use python scripts/score.py. No network or external model.
"""
import csv
import hashlib
import json
import math
import subprocess
from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "validation"
PINS = {
    "panel/reference.csv": "68b52924e85e92e71e5db3bb32c68b6cd575bbc14cb6cc9a9967b028c1d2caf2",
    "panel/coverage.csv": "4d0099a04a6e51ab0c4c8ae1e4981e84410981420ff3fa33d1285ecec0177eb4",
    "filings/comparisons.csv": "d5160de0c0d26541d784129b2e6991ad96743d111b0d03d57ea37f734aac2dcf",
    "filings/sources.json": "f05953ff5a85a2d88e27f0b0bebe91a1a8496b1bc4c65a72bf9fd479a6a9a624",
    "external/inputs.json": "b277b2bba5cba0cef10177573bf75e092f462df1b94376644976d9f100885cdf",
    "external/reference.csv": "183a2a6058c5004193f6f0ae25a75119f1bf4e8945ff9979142b9747dc677185",
    "external/predictions.json": "3ed6ef257c2aad98df3a913728fe0b2dde584f7f1f1c4f6e22d4c30aac16d9c7",
}
FROZEN = "bb3f196e0a8af9ef2d2f262793ae0458fb5098b50de1919da341ab6690392d8d"
PERIOD = "ticker cik start end next_start next_end accn next_accn".split()
KEY = PERIOD + "concept unit filed next_filed".split()
AMOUNTS = ("original", "prior", "current")
SALES = {"SalesRevenueNet", "RevenueFromContractWithCustomerExcludingAssessedTax", "Revenues"}


def check(condition, message):
    if not condition:
        raise ValueError(message)


def read(name):
    with (DATA / name).open(encoding="utf8", newline="") as stream:
        return list(csv.DictReader(stream))


def index(rows, fields):
    result = {}
    for item in rows:
        key = tuple(item[f] for f in fields)
        check(key not in result, f"Duplicate key {key}")
        result[key] = item
    return result


def amounts(row):
    return tuple(Decimal(row[k]) for k in AMOUNTS)


def labels(row):
    a, b, c = amounts(row)
    return a != b, a > 0 and b > 0 and min(a, b) < c < max(a, b)


def rate(base, current):
    if base <= 0:
        return None
    pct = ((current - base) * 100 / base).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    return f"{pct:+.2f}%".replace("-", "−") if pct else "0.00%"


def check_prediction(row, ref):
    check(amounts(row) == amounts(ref), f"Wrong value {row}")
    changed, reversal = labels(ref)
    check(row["changed"] is changed and row["reversal"] is reversal, f"Wrong label {row}")
    a, b, c = amounts(ref)
    check((row["mixed"], row["revised"]) == (rate(a, c), rate(b, c)), f"Wrong growth {row}")


def panel(groups):
    truth = index(read("panel/reference.csv"), KEY)
    result = index((r for group in groups for r in group["rows"]), KEY)
    check(result.keys() == truth.keys(), "Missing or unexpected comparison identities")
    for key, ref in truth.items():
        check(labels(ref) == (bool(int(ref["changed"])), bool(int(ref["reversal"]))), key)
        check_prediction(result[key], ref)
    ledger = read("panel/coverage.csv")
    check((sum(int(r["current_observations"]) for r in ledger),
           sum(int(r["no_next_period"]) for r in ledger),
           sum(int(r["missing_prior"]) for r in ledger)) == (1118, 100, 28), "Coverage")
    check(len(groups) == 12 and sum(g["filings"] for g in groups) == 143, "Panel size")
    return truth, result


def check_filings(scores):
    docs = json.loads((DATA / "filings/sources.json").read_text())["documents"]
    triples, distinct, issuers = [], set(), set()
    for item in read("filings/comparisons.csv"):
        a, b = item["originalAccession"], item["laterAccession"]
        first, second = docs[a], docs[b]
        row = dict(item, cik=first["cik"], accn=a, next_accn=b, next_start=item["nextStart"],
                   next_end=item["nextEnd"], filed=first["filed"], next_filed=second["filed"])
        key = tuple(row[k] for k in KEY)
        check(item["outcome"] == "verified" and key in scores, f"Filing evidence missing {key}")
        check_prediction(scores[key], row)
        check(item["comparison"] == ("changed" if labels(row)[0] else "unchanged"), key)
        for role, acc in zip(AMOUNTS, (a, b, b)):
            source = docs[acc]
            start, end = ("next_start", "next_end") if role == "current" else ("start", "end")
            check(source["ticker"] == row["ticker"] and source["cik"] == row["cik"]
                  and source["reportDate"] == row["end" if acc == a else "next_end"]
                  and not source["error"], f"Filing metadata {acc}")
            part, ordinal = map(int, row[role + "Location"].split("."))
            check(row[role+"Check"] == "match" and 0 < part <= len(source["parts"])
                  and ordinal > 0, f"Bad locator {key}")
            base = f'https://www.sec.gov/Archives/edgar/data/{int(row["cik"])}/{acc.replace("-", "")}/'
            check(source["parts"][part-1]["url"].startswith(base), f"Bad filing URL {acc}")
            distinct.add((acc, row["concept"], row["unit"], row[start], row[end]))
        triples.append(scores[key])
        issuers.add(row["cik"])
    check((len(index(triples, KEY)), len(distinct), len(issuers), len(docs),
           sum(len(d["parts"]) for d in docs.values())) == (238, 671, 12, 54, 59),
          "Filing count")
    check((sum(r["changed"] for r in triples), pairs(triples), pairs(triples, "changed"))
          == (63, 30, 18), "Filing comparison counts")


def external(predictions):
    captured = json.loads((DATA / "external/predictions.json").read_text())
    check(predictions == captured, "Live scanner no longer reproduces pre-label predictions")
    targets = read("external/reference.csv")
    predicted = index(predictions, ["ticker", "year"])
    check(len(targets) == len(predicted) == len(index(targets, ["cik"])) == 8, "Targets")
    missed, positives, flips = [], 0, 0
    for target in targets:
        check(target["status"] == "verified", "Unresolved external statement")
        candidates = predicted[target["ticker"], int(target["target_year"])]["rows"]
        changed, reversal = labels(target)
        positives += changed
        flips += reversal
        if len(candidates) != 1:
            missed.append(target["ticker"])
            check(not candidates and reversal, "Unexpected abstention")
            continue
        row = candidates[0]
        check(row["unit"] == "USD" and row["concept"] in SALES
              and all(row[k] == target[k] for k in PERIOD), f"Wrong sales match {row}")
        check_prediction(row, target)
    check((missed, positives, flips) == (["DOV"], 8, 5), "External result changed")


def pairs(rows, field=None):
    return len({(r["cik"], r["accn"], r["next_accn"]) for r in rows if not field or r[field]})


def interval(k, n):
    if not n:
        return "undefined"
    z, p = 1.959963984540054, k/n
    midpoint = (p*n + z*z/2)/(n+z*z)
    radius = z*math.sqrt(n*p*(1-p)+z*z/4)/(n+z*z)
    return f"{k}/{n} ({100*max(0,midpoint-radius):.1f}–{100*min(1,midpoint+radius):.1f}%)"


def stats(truth, result, split, label):
    scope = [k for k in truth if not split or truth[k]["split"] == split]
    rows = [result[k] for k in scope]
    tp = sum(result[k]["changed"] and truth[k]["changed"] == "1" for k in scope)
    tn = sum(not result[k]["changed"] and truth[k]["changed"] == "0" for k in scope)
    alerts = sum(r["changed"] for r in rows)
    positives = len(scope) - sum(truth[k]["changed"] == "0" for k in scope)
    turns = sum(r["reversal"] for r in rows)
    return (f"| {label} | {len(scope)} | {tp} | {alerts-tp} | {positives-tp} | {tn} | "
            f"{turns} | {pairs(rows,'changed')}/{pairs(rows)} | "
            f"{interval(tp, alerts)} | {interval(tp, positives)} |")


def main():
    check(hashlib.sha256((ROOT/"web/app/scan.ts").read_bytes()).hexdigest() == FROZEN,
          "Scanner changed after freeze")
    for name, digest in PINS.items():
        check(hashlib.sha256((DATA / name).read_bytes()).hexdigest() == digest, f"Input drift {name}")
    output = json.loads(subprocess.check_output(["node", "scripts/predict.mjs"], cwd=ROOT))
    truth, result = panel(output["panel"])
    check_filings(result)
    external(output["extra"])
    rows = list(result.values())
    changes = [r for r in rows if r["changed"]]
    flips = [r for r in rows if r["reversal"]]
    check((len(rows), len(changes), len(flips), pairs(rows), pairs(changes), pairs(flips))
          == (990, 111, 27, 131, 32, 14), "Published panel results")
    check(sum(r["unit"] == "USD" for r in flips) == 14 and
          not any(result[k]["reversal"] and result[k]["unit"] == "USD"
                  for k in truth if truth[k]["split"] == "holdout"), "USD coverage")
    print(f"""# What the scanner caught and missed

**Dover was the miss.** The scanner recovered seven of eight sales revisions from a separate set of issuer statements. It found four of five changes in growth direction. An exact tag match works well when the issuer keeps the same tag. It can fail when the label changes.

## Eight additional issuers

Each company contributed one sales comparison. The [selection](../validation/external/protocol.md) deliberately favored companies with changes in business mix. The [matching rule](../validation/external/matching.md) accepts one USD sales candidate with the correct CIK, dates, accessions and three exact amounts. The program regenerated the [saved predictions](../validation/external/predictions.json) before scoring the [statement readings](../validation/external/reading.md).

| Outcome | True positives | False positives | Misses | True negatives | Precision | Recall |
|---|---:|---:|---:|---:|---:|---:|
| Sales revision | 7 | 0 | 1 | 0 | {interval(7,7)} | {interval(7,8)} |
| Direction reversal | 4 | 0 | 1 | 3 | {interval(4,4)} | {interval(4,5)} |

Dover moved from `SalesRevenueNet` to `Revenues`. No single tag supported all three values. The scanner abstained, missing both the revision and the reversal. A separate review warning added after scoring earns no credit. All eight sales baselines changed, so this sample cannot estimate a false-alarm rate for unchanged sales.

## Twelve-issuer annual panel

The [independent calculation](../validation/panel/README.md) and scanner use the same SEC Companyfacts records. Of 1,118 current observations across 143 filings, 100 lacked a following year in the window and 28 lacked a matching prior-year comparator. These 128 exclusions remain outside the same-tag accuracy denominator. All 990 eligible rows matched on issuer, both periods, accessions, filing dates, tag, unit and all 2,970 decimal amounts. Growth signs were checked before rounding. Nonpositive baselines suppress the corresponding percentage.

| Issuers | Eligible | TP | FP | FN | TN | Reversals | Changed / all filing pairs | Precision | Recall |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
{stats(truth,result,'dev','Development · 8')}
{stats(truth,result,'holdout','Reserved · 4')}
{stats(truth,result,None,'All · 12')}

A positive means the earlier amount changed. TP and TN count correctly flagged and correctly unchanged rows. FP and FN count false alarms and misses. A simple baseline that retains only the latest filing has no earlier version to compare. Always calling the baseline unchanged gives 879 true negatives, 111 misses, 0 false alarms, undefined precision and {interval(0,111)} recall.

The 27 reversals span 14 accession pairs. Fourteen involve USD amounts. All six reserved reversals involve EPS or shares. This gap motivated the separate sales challenge above.

## Original filing checks

A [second extraction](../validation/filings/README.md) checked 238 of the 990 rows against 54 original 10-Ks and five linked exhibits. All 63 changed and 175 unchanged comparisons matched, including source identities and the three amounts per row. The 714 checks cover 671 distinct facts. The changes span 18 of 30 filing pairs. This selected subset overlaps the panel and adds no new trials to it.

Parentheses show descriptive 95% Wilson intervals. Rows share issuers, documents and economic events. Even different filing pairs can reflect one decision. These intervals assume independent trials for scale only. Neither test establishes population accuracy, economic materiality or human review.

Run `python scripts/score.py` from the project root after installing frontend dependencies. The runner checks frozen inputs and recomputes the results with the application scanner. To re-extract values from the original filings, follow the two linked evidence reports.""")


if __name__ == "__main__":
    main()
