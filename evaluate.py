"""One-issuer historical comparison pilot. Run in the project directory.

The analyzer sees period-specific extracts, never the answer file. An alert
means a change to the same historical metric, not ordinary annual growth.
"""
import argparse
from collections import defaultdict
from decimal import Decimal
from hashlib import sha256
import inspect
import json
from math import sqrt
from pathlib import Path
import re
from engine.extract import extract
from engine.compare import difference

ROOT = Path(__file__).resolve().parent
PILOT = ROOT / "pilot"
NOTICE = re.compile(r"\b(?:recast|restated|reclassified)\b", re.I)


def fraction(n, d):
    """Wilson interval for a binomial proportion. Undefined without trials."""
    result = dict(n=n, d=d, estimate=None, wilson95=None)
    if d:
        z = 1.959963984540054
        p = n / d
        factor = 1 + z*z/d
        center = (p + z*z/(2*d)) / factor
        width = z*sqrt((p*(1-p) + z*z/(4*d))/d) / factor
        result.update(estimate=round(p, 6), wilson95=[round(max(0,center-width), 6),
                                                   round(min(1,center+width), 6)])
    return result


def classify(changed, prediction):
    # Every positive label in this particular holdout has a documented
    # definition change. A generic discrepancy is insufficient for this score.
    positive = prediction in ("definition", "changed")
    correct = changed and prediction == "definition"
    return dict(tp=int(correct), fp=int(positive and not correct),
                fn=int(changed and not correct), tn=int(not changed and prediction == "clear"),
                abstained=int(prediction == "abstain"))


def grounded(source, f):
    """Mechanical span and units check. Semantic correctness scored separately."""
    def clean(s):
        return " ".join(s.split())
    text, quote = clean(source["text"]), clean(f["quote"])
    raw = clean(f["raw"])
    definition = clean(f.get("definition") or "")
    return bool(f["source_id"] == source["id"] and f["issuer"] == source["issuer"]
                and f["locator"] and f["locator"].startswith(source["locator"])
                and quote and raw and raw in quote and quote in text
                and definition in text and f["unit"] == "USD m"
                and raw.replace(",", "").replace("$","").strip() == f["value"])


def project(sources, facts, latest):
    """Predeclare pairs by fiscal interval, never by observed change or label."""
    by_period = {(s["issuer"], s["period"]):s for s in sources}
    if len(by_period) != len(sources):
        raise ValueError("Expected one extract per reported interval")
    results = []
    for left in sources:
        p = left["period"]
        right = by_period.get((left["issuer"], str(int(p[:4])+1)+p[4:]))
        if right is None:
            continue
        def selected(doc):
            hits = [f for f in facts[doc["id"]] if f["metric"] == "tpv"
                    and f["source_id"] == doc["id"] and f["period"] == p
                    and f["issuer"] == doc["issuer"] and f["unit"] == "USD m"]
            return hits[0] if len(hits) == 1 else None
        a, b = None if latest else selected(left), selected(right)
        status = "missing or ambiguous"
        pred = "abstain"
        if latest:
            # Strong explicit-note baseline. Only the later extract's text is
            # consulted, even when its numerical column could not be parsed.
            pred = "definition" if NOTICE.search(right["text"]) else "clear"
            status = "explicit notice" if pred == "definition" else "no notice"
        elif a and b:
            x = difference(a, b)
            status = x["status"]
            if x["alert"]:
                pred = status
            elif status in ("unchanged", "changed", "rounding"):
                pred = "clear"
        results.append(dict(left=left["id"], right=right["id"], period=p, metric="tpv",
                            left_fact=a, right_fact=b, status=status, prediction=pred))
    return results


def key(row):
    return tuple(row[field] for field in ("left", "right", "period", "metric"))


def summarize(sources, rows, labels):
    """Score after both methods have finished producing predictions."""
    docs = {s["id"]:s for s in sources}
    expected = {key(r):r for r in labels}
    if (len(rows) != len(labels) or len(expected) != len(labels)
            or {key(r) for r in rows} != set(expected)):
        raise ValueError("Predicted comparison universe differs from frozen manifest")
    counts = defaultdict(int)
    report = []
    for r in rows:
        ref = expected[key(r)]
        for field, value in classify(ref["changed"], r["prediction"]).items():
            counts[field] += value
        pair_ok = True
        shown = []
        for side, field in (("left","original"), ("right","later")):
            f = r[side+"_fact"]
            shown.append(f["value"] if f else None)
            if not f:
                pair_ok = False
                continue
            ok = Decimal(f["value"]) == Decimal(ref[field])
            cited = grounded(docs[r[side]], f)
            counts["accepted"] += 1
            counts["numeric"] += int(ok)
            counts["citations"] += int(cited and ok)
            pair_ok = pair_ok and ok and cited
        counts["pairs_recovered"] += int(pair_ok)
        report.append({k:r[k] for k in ["left","right","period","metric","status","prediction"]}
                      | dict(expected_change=ref["changed"], observed=shown,
                             expected=[ref["original"], ref["later"]], grounded_pair=pair_ok))
    n = len(rows)
    tp, fp, fn = counts["tp"], counts["fp"], counts["fn"]
    return dict(counts=dict(counts), metrics={
        "precision":fraction(tp, tp+fp), "recall":fraction(tp, tp+fn),
        "abstention":fraction(counts["abstained"], n),
        "value_coverage":fraction(counts["accepted"], 2*n),
        "numeric_accuracy":fraction(counts["numeric"], counts["accepted"]),
        "grounded_numeric_citations":fraction(counts["citations"], counts["accepted"]),
        "both_baselines_recovered":fraction(counts["pairs_recovered"], n)
    }, comparisons=report)


def evaluate():
    manifest = {}
    for line in (PILOT/"SHA256SUMS").read_text().splitlines():
        digest, name = line.split()
        manifest[name] = digest
        if sha256((PILOT/name).read_bytes()).hexdigest() != digest:
            raise ValueError("Benchmark file changed: " + name)
    sources = json.loads((PILOT/"sources.json").read_text())
    facts, errors = {}, {}
    completed = defaultdict(list)
    for s in sources:
        if sha256(s["text"].encode()).hexdigest() != s["excerpt_sha256"]:
            raise ValueError("Corrupted source excerpt")
        try:
            result = extract(s.copy())
        except ValueError as exc:
            result = []
            errors[s["id"]] = str(exc)
        facts[s["id"]] = result
        p = s["period"]
        required = {p, str(int(p[:4])-1)+p[4:]}
        recovered = [f["period"] for f in result if f["metric"]=="tpv"
                     and f["unit"]=="USD m" and f["source_id"]==s["id"]]
        ok = len(recovered)==2 and set(recovered)==required
        if not ok:
            errors.setdefault(s["id"],"Incomplete or ambiguous column coverage")
        completed[s["family"]].append(ok)
    methods = {"cross_filing":project(sources, facts, False),
               "latest_only":project(sources, facts, True)}
    labels = json.loads((PILOT/"labels.json").read_text())
    methods = {m:summarize(sources, rows, labels) for m, rows in methods.items()}
    return dict(scope="MercadoLibre quarterly TPV, normalized excerpts only",
                review="Two AI-assisted reviews agreed on all labels. No human adjudication.",
                caution="Single issuer and one policy change. Overlapping intervals are dependent. Wilson limits descriptive only.",
                coverage={"complete_filing_families":fraction(sum(map(all, completed.values())),len(completed)),
                          "complete_excerpts":fraction(len(sources)-len(errors),len(sources))},
                errors=errors, methods=methods, input_sha256=manifest,
                code_sha256={"evaluate.py":sha256(Path(__file__).read_bytes()).hexdigest(),
                    "engine/extract.py":sha256((ROOT/"engine/extract.py").read_bytes()).hexdigest(),
                    "difference":sha256(inspect.getsource(difference).encode()).hexdigest(),
                    "engine/compare.py":sha256((ROOT/"engine/compare.py").read_bytes()).hexdigest()})


def markdown(result):
    def fmt(r):
        if not r["d"]:
            return "undefined (0/0)"
        lo, hi = r["wilson95"]
        return f'{r["n"]}/{r["d"]} · {r["estimate"]:.1%} [{lo:.1%}, {hi:.1%}]'
    methods=result["methods"]
    lines=["# Historical pilot · provisional","",result["scope"]+". "+result["review"],
           "",result["caution"],"", "## Coverage",""]
    for name, stat in result["coverage"].items():
        lines.append("- "+name.replace("_"," ").capitalize()+" — "+fmt(stat))
    lines += ["", "## Comparison results","",
              "Ratios include descriptive 95% Wilson intervals. See README.md for definitions.","",
              "| Metric | Cross-filing | Latest only |","| --- | --- | --- |"]
    for name in methods["cross_filing"]["metrics"]:
        lines.append("| "+name.replace("_"," ").capitalize()+" | "+" | ".join(
            fmt(r["metrics"][name]) for r in methods.values())+" |")
    lines+=["","| Method | TP | FP | FN | TN | Abstained |","| --- | ---: | ---: | ---: | ---: | ---: |"]
    for name,r in methods.items():
        lines.append("| "+name.replace("_"," ").capitalize()+" | "+" | ".join(
            str(r["counts"][k]) for k in ["tp","fp","fn","tn","abstained"])+" |")
    lines+=["","## Fiscal intervals","",
            "| Period | Expected class | Cross-filing | Latest only | Both values verified |",
            "| --- | --- | --- | --- | --- |"]
    for a,b in zip(methods["cross_filing"]["comparisons"], methods["latest_only"]["comparisons"]):
        lines.append("| {} | {} | {} | {} | {} |".format(a["period"],
           "definition" if a["expected_change"] else "clear",a["prediction"],b["prediction"],
           "yes" if a["grounded_pair"] else "no"))
    return "\n".join(lines)


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--markdown",action="store_true",help="write the summary in Markdown")
    args=parser.parse_args()
    report=evaluate()
    print(markdown(report) if args.markdown else json.dumps(report, indent=2))
