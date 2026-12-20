"""Read the preselected panel of printed sales rows directly from saved SEC HTML."""
import argparse
import csv
import hashlib
import re
from datetime import date, timedelta
from decimal import Decimal
from pathlib import Path

from lxml import html

HERE = Path(__file__).resolve().parent
PINS = {
    "protocol.md": "689b14ec5d2b465b6a6be54c97b050da4575291a258c0273b5e10bbf892b52fc",
    "reference.csv": "183a2a6058c5004193f6f0ae25a75119f1bf4e8945ff9979142b9747dc677185",
    "statements.csv": "51fcbf4c9df5da11113d22b34c2971c138ce44ddbff067211932e2b90e74eb4e",
}


def check(condition, reason):
    if not condition:
        raise ValueError(reason)


def records(name):
    with (HERE/name).open(encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def text(node):
    return " ".join(" ".join(node.itertext()).split())


def context(table, before):
    pieces = []
    for parent in [table, *table.iterancestors()]:
        for sibling in parent.itersiblings(preceding=before):
            pieces.append(text(sibling))
            if sum(map(len, pieces)) >= 400:
                break
        if sum(map(len, pieces)) >= 400:
            break
    combined = " ".join(reversed(pieces) if before else pieces)
    return combined[-400:] if before else combined[:400]


def amounts(row):
    return [Decimal(n.replace(",", "")) for n in re.findall(r"\d[\d,]*(?:\.\d+)?", row)]


def read_table(document, source):
    label = source["filename"]
    table = document.xpath("//table")[int(source["table"])]
    before, after = context(table, True), context(table, False)
    check(source["statement_title"].casefold() in before.casefold(), f"{label} heading mismatch")
    check(re.search(r"\b"+re.escape(source["printed_page"])+r"\b", after), f"{label} page mismatch")
    rows = [text(x) for x in table.xpath(".//tr") if text(x)]
    heading = " ".join(rows[:3])
    scale = int(source["scale"])
    word = {1_000: "thousands", 1_000_000: "millions"}[scale]
    check(word in (before + " " + heading).lower(), f"{label} wrong scale")
    fy = int(source["fy"])
    check(re.search(fr"\b{fy}\s+{fy-1}\s+{fy-2}\b", heading), f"{label} wrong year order")
    if label == "RTX-2019-ex13.htm":
        pos = next(i for i, r in enumerate(rows) if r.startswith("Service sales "))
        sales = amounts(rows[pos+1])
        product, service = amounts(rows[pos-1]), amounts(rows[pos])
        check(rows[pos-1].startswith("Product sales ") and
              sales == [a+b for a,b in zip(product,service,strict=True)],
              "United Technologies sales subtotal does not reconcile")
    else:
        matches = [r for r in rows if r.startswith(source["row_label"]+" ")]
        check(len(matches)==1, f"{label} requires one stated top-line row")
        sales = amounts(matches[0])
    check(len(sales)==3, f"{label} requires three annual amounts")
    return [x*scale for x in sales]


def verify(path):
    for name, digest in PINS.items():
        check(hashlib.sha256((HERE/name).read_bytes()).hexdigest()==digest, f"{name} changed")
    refs = {r["ticker"]:r for r in records("reference.csv")}
    check(len(refs)==8 and all(r["status"]=="verified" for r in refs.values()), "Unexpected panel")
    seen = set()
    for entry in records("statements.csv"):
        name = entry["filename"]
        body = (path/name).read_bytes()
        check(hashlib.sha256(body).hexdigest()==entry["sha256"], f"{name} differs from source manifest")
        doc = html.fromstring(body, parser=html.HTMLParser(no_network=True, huge_tree=True))
        ticker = entry["ticker"]
        ref = refs[ticker]
        current = (entry["fy"]==ref["target_year"])
        prefix = "next_" if current else ""
        directory = f"/data/{int(ref['cik'])}/{ref[prefix+'accn'].replace('-','')}/"
        check(directory in entry["url"], f"{name} issuer or accession changed")
        if entry["role"]=="cover":
            links = doc.xpath('//a[@href="utx-20191231.htm"]')
            check(len(links)==1 and "2019 Annual Report to Shareowners" in text(links[0]),
                  "Exhibit 13 link absent")
            continue
        check(entry["url"]==ref[prefix+"url"], f"{name} URL mismatch")
        check(int(entry["fy"])==int(ref["target_year"])-(not current), f"{name} year mismatch")
        check(date.fromisoformat(ref["end"])+timedelta(days=1)==date.fromisoformat(ref["next_start"]),
              f"{name} periods do not meet")
        check(ref[prefix+"end"] <= entry["issued_date"], f"{name} filing predates its period")
        sales = read_table(doc, entry)
        expected = [Decimal(ref[k]) for k in (("current","prior") if current else ("original",))]
        check(sales[:len(expected)]==expected, f"{name} did not reproduce printed amounts")
        seen.add((ticker,current))
    check(len(seen)==16, "Could not locate all statements")
    print("8 issuer pairs, 16 consolidated statements and 24 top-line amounts matched. "
          "The 2019 United Technologies exhibit link and printed subtotal reconcile.")


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("path",type=Path,help="Folder containing the named 10-K HTML files.")
    verify(parser.parse_args().path)
