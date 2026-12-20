"""Build a portable teaching copy from the same cutoff-filtered engine."""

from engine.api import seed, build, ROOT, note, passages_for, investigate, json


def bundle():
    docs = seed()
    cutoffs = sorted({d["available"] for d in docs})
    out = {}
    for date in cutoffs + ["latest"]:
        snap = build(docs, date if date != "latest" else max(cutoffs))
        for f in snap["findings"]:
            f["markdown"] = note(f, snap["cutoff"], snap["coverage"])
            if date == "latest":
                f["analysis"] = investigate(passages_for(f, docs), "recorded")
                # A failed lookup is not a generated analysis. Keep timestamps
                # only for the actual recordings. Build time is not evidence.
                if f["analysis"]["status"] == "unavailable":
                    f["analysis"].pop("generated_at", None)
        out[date] = snap
    (ROOT / "web/cases.json").write_text(json.dumps(out, ensure_ascii=False, separators=(",", ":")))
    for f in snap["findings"]:
        print(f["period"], f["analysis"]["status"])




def annual():
    """Deduplicate accession and date pairs in the separate immutable panel."""
    compact = []
    for x in json.loads((ROOT / "data/universe.json").read_text()):
        reports, periods, groups = {}, {}, []
        for concept, obs in x["facts"]["us-gaap"].items():
            for unit, facts in obs["units"].items():
                rows = []
                for f in facts:
                    assert f['form'] == '10-K'
                    r = reports.setdefault((f["accn"], f["filed"]), len(reports))
                    d = periods.setdefault((f["start"], f["end"]), len(periods))
                    rows.append([r, d, f["val"]])
                groups.append([concept, unit, rows])
        compact.append([x["ticker"], x["cik"], x["entityName"], list(reports), list(periods), groups])
    (ROOT / "web/annual.json").write_text(json.dumps(compact, ensure_ascii=False, separators=(",", ":")))




def locators():
    """Store only the primary links for independently verified exact triples."""
    import csv
    base = ROOT / "validation/filings"
    source = json.loads((base / "sources.json").read_text())['documents']
    # Document order is preserved in both the CSV and underlying observations.
    from scripts.universe import CONCEPTS
    links = []
    rows = {}
    def locate(acc, loc):
        part = int(loc.split('.')[0]) - 1
        url = source[acc]['parts'][part]['url']
        assert part>=0 and url.startswith('https://www.sec.gov/Archives/edgar/data/')
        if url not in links:
            links.append(url)
        return links.index(url)
    with (base/'comparisons.csv').open() as f:
        for r in csv.DictReader(f):
            if r['outcome'] != 'verified':
                continue
            a,b = r['originalAccession'],r['laterAccession']
            ix = str(CONCEPTS.index(r['concept']))
            result = rows.setdefault(a+'|'+b, {})
            assert ix not in result
            result[ix]=[locate(a,r['originalLocation']),locate(b,r['priorLocation']),locate(b,r['currentLocation'])]
    (ROOT/'web/checks.json').write_text(json.dumps(dict(concepts=CONCEPTS,urls=links,pairs=rows),separators=(',',':')))


if __name__ == '__main__':
    bundle()
    annual()
    locators()
