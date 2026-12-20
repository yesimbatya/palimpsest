"""Offline check of the pinned Q3 fee cells in two Kaspi statements."""
import argparse
import hashlib
import json
from pathlib import Path
import re

from lxml import html

MANIFEST = Path(__file__).resolve().parents[1] / "data" / "kaspi-annex.json"
LABELS = {
    "payments fee revenue": "fees",
    "payments fee revenue - transaction revenue": "transaction",
    "payments fee revenue - membership revenue": "membership",
}
PERIOD = ("three months ended", "30 september", "2025")


def reconcile(amounts):
    if amounts.keys() != set(LABELS.values()):
        raise ValueError("Missing Payments fee row")
    if any(type(x) is not int or x < 0 for x in amounts.values()):
        raise ValueError("Expected whole, nonnegative KZT millions")
    if amounts["fees"] != amounts["transaction"] + amounts["membership"]:
        raise ValueError("Components do not reconcile to Payments fee revenue")


def read_manifest():
    data = json.loads(MANIFEST.read_text("utf8"))
    if data["period"] != "2025Q3" or data["unit"] != "KZT million":
        raise ValueError("Unexpected period or unit")
    sources = data["sources"]
    if [s["id"] for s in sources] != ["K5", "K6"]:
        raise ValueError("Unexpected list of statements")
    for record in sources:
        reconcile({key: record[key] for key in LABELS.values()})
    return sources


CURRENT = {"fees":137646,"transaction":128184,"membership":9462}


def extract(raw,period=PERIOD):
    tree = html.fromstring(raw, parser=html.HTMLParser(encoding="utf8", no_network=True))
    if "(in millions of kzt)" not in " ".join(tree.itertext()).casefold():
        raise ValueError("Unverified statement units")
    amounts = {}
    for table in tree.xpath("//table"):
        rows = []
        for tr in table.xpath("./tr|./tbody/tr|./thead/tr"):
            cells = [" ".join(td.text_content().casefold().split()) for td in tr.xpath("./td|./th")]
            if any(cells):
                rows.append([entry for entry in cells if entry])
        for row in rows:
            key = LABELS.get(row[0])
            if key is None:
                continue
            if key in amounts or len(row) != 5 or any(len(h) != 4 for h in rows[:3]):
                raise ValueError("Ambiguous row or header")
            # Both nine- and three-month groups contain a 2025 column.
            columns = list(zip(*rows[:3]))
            if columns.count(period) != 1:
                raise ValueError("Expected exactly one Q3 column for the requested year")
            cell = row[1 + columns.index(period)]
            if not re.fullmatch(r"[0-9]{1,3}(?:,[0-9]{3})*", cell):
                raise ValueError("Invalid amount cell")
            amounts[key] = int(cell.replace(",", ""))
    reconcile(amounts)
    return amounts


def verify(directory):
    sources = read_manifest()
    for record in sources:
        path = Path(directory) / (record["id"] + ".htm")
        if path.is_symlink() or not path.is_file() or path.stat().st_size > 10_000_000:
            raise ValueError(f"Missing or invalid file: {path.name}")
        raw = path.read_bytes()
        if hashlib.sha256(raw).hexdigest() != record["sha256"]:
            raise ValueError(f"{path.name} hash mismatch")
        amounts = extract(raw)
        if record["id"] == "K6" and extract(raw, ("three months ended", "30 september", "2026")) != CURRENT:
            raise ValueError("K6 current year differs from the investment note")
        if any(record[k] != amount for k, amount in amounts.items()):
            raise ValueError(f"{path.name} differs from annex")
    return sources


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path, help="Folder containing K5.htm and K6.htm")
    args = parser.parse_args()
    try:
        for source in verify(args.directory):
            print("{id} · Q3 2025 · {transaction:,} + {membership:,} = {fees:,} KZT million".format(**source))
        print("K6 · Q3 2026 · 128,184 + 9,462 = 137,646 KZT million")
    except (OSError, ValueError, KeyError) as e:
        parser.exit(1, f"Verification failed: {e}\n")
