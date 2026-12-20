"""Verify selected Companyfacts amounts against SEC Inline XBRL 10-Ks offline."""
import argparse
import csv
from collections import Counter, defaultdict
from datetime import date, timedelta
from decimal import Decimal
from hashlib import sha256
from io import StringIO
import json
from pathlib import Path
import re
from lxml import etree


PANEL = dict(JNJ=200406, IBM=51143, GE=40545, PFE=78003, T=732717,
             MMM=66740, AAPL=320193, TSLA=1318605, AMZN=1018724,
             MSFT=789019, GOOGL=1652044, NVDA=1045810)
TAGS = """Revenues RevenueFromContractWithCustomerExcludingAssessedTax SalesRevenueNet
NetIncomeLoss OperatingIncomeLoss IncomeLossFromContinuingOperationsBeforeIncomeTaxesExtraordinaryItemsNoncontrollingInterest
GrossProfit EarningsPerShareDiluted EarningsPerShareBasic WeightedAverageNumberOfDilutedSharesOutstanding
ResearchAndDevelopmentExpense CostOfRevenue""".split()
UNITS = ("USD", "USD/shares", "shares")
DOCUMENT = "https://www.sec.gov/Archives/edgar/data/"
SUBMISSIONS = "https://data.sec.gov/submissions/"
FACTS = "https://data.sec.gov/api/xbrl/companyfacts/"
ROOT = Path(__file__).resolve().parent


def select(company):
    by_accession = defaultdict(lambda: defaultdict(set))
    filed = {}
    facts = company["facts"]["us-gaap"]
    for tag in TAGS:
        for unit, records in facts.get(tag, {}).get("units", {}).items():
            if unit not in UNITS:
                continue
            for r in records:
                if (r["form"] != "10-K" or r["filed"] > "2026-06-30"
                        or "start" not in r):
                    continue
                start, end = map(date.fromisoformat, [r["start"], r["end"]])
                if not 2014 <= end.year <= 2025 or not 350 <= (end - start).days + 1 <= 380:
                    continue
                key = (tag, unit, start, end)
                acc = r["accn"]
                if filed.setdefault(acc, r["filed"]) != r["filed"]:
                    raise ValueError("Conflicting dates in accession")
                by_accession[acc][key].add(Decimal(r["val"]))

    ends = defaultdict(list)
    for acc, raw in by_accession.items():
        ends[max(k[-1] for k in raw)].append(acc)

    eligible = {}
    for end1, issuers in sorted(ends.items()):
        if not 2019 <= end1.year <= 2024 or len(issuers) != 1:
            continue
        following = [a for d, accessions in ends.items()
                     if 350 <= (d - end1).days <= 380 for a in accessions]
        if len(following) != 1:
            continue
        acc1, acc2 = issuers[0], following[0]
        original, later = by_accession[acc1], by_accession[acc2]
        end2 = max(k[-1] for k in later)
        group = []
        for key in sorted(original.keys() & later.keys()):
            tag, unit, start, end = key
            if end != end1:
                continue
            current = (tag, unit, end1 + timedelta(days=1), end2)
            if current not in later:
                continue
            values = original[key], later[key], later[current]
            if not all(len(v) == 1 for v in values):
                continue
            group.append((key, current, tuple(next(iter(v)) for v in values)))
        if group:
            eligible[(end1, acc1, acc2)] = group

    selected, sources = {}, {}
    for k, group in eligible.items():
        end1, acc1, acc2 = k
        if k == max(eligible) or (int(company["cik"]) == PANEL["JNJ"] and end1.year == 2024) \
                or any(v[0] != v[1] for _, _, v in group):
            selected[(acc1, acc2)] = group
            for a in acc1, acc2:
                sources[a] = (filed[a], str(max(t[-1] for t in by_accession[a])))
    return selected, sources


def read_inputs(facts, documents):
    for ticker, cik in PANEL.items():
        stem = f"CIK{cik:010}"
        name = stem + ".json"
        raw = (facts / name).read_bytes()
        company = json.loads(raw, parse_float=Decimal)
        if int(company["cik"]) != cik:
            raise ValueError(stem)
        pairs, need = select(company)
        lookup = {}
        feeds = [documents / name] + sorted(documents.glob(stem + "-submissions-*.json"))
        metadata = {}
        for page in feeds:
            if not page.exists():
                continue
            data = page.read_bytes()
            history = json.loads(data)
            if page.name == name:
                if int(history["cik"]) != cik:
                    raise ValueError(stem)
                history = history["filings"]["recent"]
            for i, a in enumerate(history["accessionNumber"]):
                if a not in need:
                    continue
                dep = history["primaryDocument"][i]
                if ((history["filingDate"][i], history["reportDate"][i]) != need[a]
                        or history["form"][i] != "10-K"
                        or not re.fullmatch(r"[A-Za-z0-9_.-]+\.html?", dep)):
                    raise ValueError(f"Metadata inconsistency for {a}")
                metadata[SUBMISSIONS + page.name] = sha256(data).hexdigest()
                lookup[a] = DOCUMENT + str(cik) + "/" + a.replace("-", "") + "/" + dep
        metadata[FACTS + name] = sha256(raw).hexdigest()
        yield ticker, pairs, need, lookup, metadata

X = "{http://www.xbrl.org/2003/instance}"
I = "{http://www.xbrl.org/2013/inlineXBRL}"
NIL = "{http://www.w3.org/2001/XMLSchema-instance}nil"
ISO = "http://www.xbrl.org/2003/iso4217"
GAAP = re.compile(r"https?://fasb\.org/us-gaap/\d{4}(?:-\d{2}-\d{2})?")


def qname(node, value):
    prefix, _, local = value.strip().rpartition(":")
    return node.nsmap.get(prefix or None, ""), local


def unit(node):
    def measure(child):
        if child is None or len(child) != 1 or child[0].tag != X + "measure":
            return None
        raw = child[0]
        return {(ISO, "USD"): "USD", (X[1:-1], "shares"): "shares"}.get(
            qname(raw, raw.text or ""))

    divide = node.find(X + "divide")
    if divide is None:
        return measure(node)
    if (len(node) == 1 and len(divide) == 2
            and measure(divide.find(X + "unitNumerator")) == "USD"
            and measure(divide.find(X + "unitDenominator")) == "shares"):
        return "USD/shares"
    return None


def period(node, cik):
    if node.find(".//" + X + "segment") is not None or node.find(X + "scenario") is not None:
        return None
    entity = node.find(X + "entity/" + X + "identifier")
    if (entity is None or entity.get("scheme") != "http://www.sec.gov/CIK"
            or not re.fullmatch("[0-9]+", entity.text or "") or int(entity.text) != cik):
        return None
    span = node.find(X + "period")
    if span is None or span.find(X + "startDate") is None or span.find(X + "endDate") is None:
        return None
    return date.fromisoformat(span.findtext(X + "startDate")), date.fromisoformat(span.findtext(X + "endDate"))


def decode(node):
    if (node.get(NIL, "false") not in ("false", "0") or node.get("sign", "") not in ("", "-")
            or node.find(".//" + I + "exclude") is not None):
        return None
    text = "".join(node.itertext()).strip()
    scale = node.get("scale", "0")
    if not re.fullmatch(r"[+-]?\d{1,2}", scale):
        return None
    if "format" in node.attrib:
        ns, fmt = qname(node, node.get("format"))
        if not ns.startswith("http://www.xbrl.org/inlineXBRL/transformation/"):
            return None
        if fmt in ("fixed-zero", "zerodash"):
            return Decimal(0) if text in ("", "—", "–", "−", "-") else None
        if fmt not in ("num-dot-decimal", "numdotdecimal"):
            return None
    elif "," in text:
        return None
    if not re.fullmatch(r"(?:(?:\d{1,3}(?:,\d{3})+)|\d+)(?:\.\d+)?", text):
        return None
    return Decimal(node.get("sign", "") + text.replace(",", "") + "E" + scale)


def read_filing(parts, cik):
    parser = etree.XMLParser(resolve_entities=False, no_network=True, load_dtd=False)
    roots = [etree.fromstring(b, parser) for b in parts]
    units, periods = {}, {}
    for root in roots:
        if root.getroottree().docinfo.doctype:
            raise ValueError("Document type declaration unsupported")
        for kind, table, transform in (("unit", units, unit),
                                       ("context", periods, lambda n: period(n, cik))):
            for el in root.iter(X + kind):
                identity = el.get("id")
                key = transform(el)
                if table.setdefault(identity, key) != key:
                    raise ValueError("Ambiguous context or unit")
    values = defaultdict(dict)
    for index, root in enumerate(roots):
        for loc, el in enumerate(root.iter(I + "nonFraction"), 1):
            ns, tag = qname(el, el.get("name", ""))
            if tag not in TAGS or not GAAP.fullmatch(ns):
                continue
            dates = periods.get(el.get("contextRef"))
            denom = units.get(el.get("unitRef"))
            if dates and denom:
                key = (tag, denom, *dates)
                values[key].setdefault(decode(el), f"{index+1}.{loc}")
    return values


def trace(values, key, expected):
    candidates = values.get(key, {})
    if not candidates:
        return "absent", "", ""
    if None in candidates:
        return "unsupported", candidates[None], ""
    if len(candidates) != 1:
        return "conflict", "|".join(candidates.values()), "|".join(map(str, candidates))
    amount, location = next(iter(candidates.items()))
    return "match" if amount == expected else "mismatch", location, format(amount, "f")

# Some 10-Ks incorporate financial statements by reference. Each supplemental
# filename below must appear as a relative anchor in that same submission.
EXHIBITS = {
    "ibm-20201231x10k.htm": "ibm-20201231xex13.htm",
    "ibm-20211231x10k.htm": "ibm-20211231xex13.htm",
    "ibm-20241231.htm": "ibm-20241231_d2.htm",
    "ibm-20251231.htm": "ibm-20251231_d2.htm",
    "pfe-12312019x10kshell.htm": "pfe-exhibit13x12312019.htm",
}


def inspect(documents, url, cik):
    folder, name = url.rsplit("/", 1)
    pieces, info = [], []
    for piece in [name] + ([EXHIBITS[name]] if name in EXHIBITS else []):
        if pieces:
            parser = etree.XMLParser(resolve_entities=False, no_network=True, load_dtd=False)
            tree = etree.fromstring(pieces[0], parser)
            if not any(a.get("href") == piece for a in tree.iter("{*}a")):
                raise ValueError("Missing exhibit link")
        source = {"url": folder + "/" + piece, "sha256": None}
        info.append(source)
        path = documents / piece
        if not path.is_file():
            return {}, info, "unavailable"
        content = path.read_bytes()
        source["sha256"] = sha256(content).hexdigest()
        pieces.append(content)
    try:
        return read_filing(pieces, cik), info, None
    except (etree.XMLSyntaxError, ValueError) as exc:
        return {}, info, "unsupported-" + type(exc).__name__


def evaluate(facts, documents):
    manifest = {"feeds": {}, "documents": {}}
    rows = []
    for ticker, pairs, need, index, feeds in read_inputs(facts, documents):
        cik = PANEL[ticker]
        manifest["feeds"].update(feeds)
        parsed = {}
        for acc, (filed, report) in sorted(need.items()):
            values, sources, status = inspect(documents, index[acc], cik) if acc in index \
                else ({}, [], "missing-submission")
            parsed[acc] = (values, status)
            manifest["documents"][acc] = {
                "ticker": ticker, "cik": str(cik).zfill(10), "filed": filed,
                "reportDate": report, "parts": sources, "error": status
            }
        for (a, b), triples in pairs.items():
            for old, new, values in triples:
                row = dict(ticker=ticker, concept=old[0], unit=old[1],
                           start=old[2], end=old[3], nextStart=new[2], nextEnd=new[3],
                           originalAccession=a, laterAccession=b,
                           comparison="changed" if values[0] != values[1] else "unchanged")
                statuses = []
                for source, key, v, role in zip((a, b, b), (old, old, new), values,
                                              ("original", "prior", "current"), strict=True):
                    actual, error = parsed[source]
                    status, location, result = (error, "", "") if error else trace(actual, key, v)
                    row[role] = format(v, "f")
                    row[role + "Location"] = location
                    row[role + "Check"] = status
                    row[role + "Difference"] = result if status != "match" else ""
                    statuses.append(status)
                row["outcome"] = "verified" if set(statuses) == {"match"} else "unverified"
                rows.append(row)
    stream = StringIO()
    writer = csv.DictWriter(stream, fieldnames=list(rows[0]), lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)
    outputs = {
        "sources.json": json.dumps(manifest, indent=2, sort_keys=True) + "\n",
        "comparisons.csv": stream.getvalue()
    }
    return outputs, Counter((r["comparison"], r["outcome"]) for r in rows), manifest


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("facts", type=Path, help="Companyfacts JSON directory")
    parser.add_argument("documents", type=Path, help="10-K and submissions directory")
    parser.add_argument("--output", type=Path, help="Write a new comparison instead of verifying the pinned one")
    args = parser.parse_args()
    outputs, counts, manifest = evaluate(args.facts, args.documents)
    print(f"{len(manifest['documents'])} 10-Ks, {sum(counts.values())} selected comparisons")
    for (kind, status), n in sorted(counts.items()):
        print(f"{n} {kind} {status}")
    if args.output:
        args.output.mkdir(parents=True, exist_ok=True)
        for name, data in outputs.items():
            (args.output / name).write_bytes(data.encode())
    else:
        for name, data in outputs.items():
            if (ROOT / name).read_bytes() != data.encode():
                raise SystemExit(f"{name} differs from the saved check")
        print("Both evidence files matched byte for byte.")


if __name__ == "__main__":
    main()
