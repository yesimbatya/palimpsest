"""Recheck pinned 10-K amounts without depending on mutable SEC JSON endpoints."""
import argparse
import csv
from datetime import date
from decimal import Decimal
import json
from pathlib import Path

from verify import DOCUMENT, PANEL, ROOT, inspect, trace


def replay(folder):
    sources = json.loads((ROOT / 'sources.json').read_bytes())['documents']
    holdings = {}
    for accession, source in sources.items():
        cik = PANEL[source['ticker']]
        url = source['parts'][0]['url']
        if not url.startswith(f"{DOCUMENT}{cik}/{accession.replace('-', '')}/"):
            raise ValueError(f"Unexpected 10-K for {accession}")
        values, parts, status = inspect(folder, url, cik)
        if parts != source['parts'] or status:
            raise ValueError(f"Missing, changed or unsupported filing {accession}")
        holdings[accession] = values

    count, unique = 0, set()
    with (ROOT / 'comparisons.csv').open(encoding='utf-8', newline='') as f:
        for row in csv.DictReader(f):
            a, b = row['originalAccession'], row['laterAccession']
            for role, acc in [('original', a), ('prior', b), ('current', b)]:
                start, end = ('nextStart', 'nextEnd') if role == 'current' else ('start', 'end')
                key = (row['concept'], row['unit'], date.fromisoformat(row[start]),
                       date.fromisoformat(row[end]))
                result, loc, _ = trace(holdings[acc], key, Decimal(row[role]))
                if (result != 'match' or result != row[role+'Check'] or loc != row[role+'Location']
                        or row['ticker'] != sources[acc]['ticker']
                        or sources[acc]['reportDate'] != row['end' if acc == a else 'nextEnd']):
                    raise ValueError(f"{acc} {role} {key} failed, status {result}")
                count += 1
                unique.add((acc, key))
            kind = 'changed' if Decimal(row['original']) != Decimal(row['prior']) else 'unchanged'
            if row['comparison'] != kind or row['outcome'] != 'verified':
                raise ValueError(f"Comparison mismatch for {a} and {b}")
    if not count or set(holdings) != {a for a, k in unique}:
        raise ValueError("Unexpected coverage")
    print(f"{count} amount checks across {len(unique)} distinct facts in {len(holdings)} 10-Ks")


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('documents', type=Path)
    replay(parser.parse_args().documents)
