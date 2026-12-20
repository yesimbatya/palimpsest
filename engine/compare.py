"""Deterministic projection of the public record. All arithmetic in base ten."""

import hashlib
import json
import re
from collections import defaultdict
from datetime import datetime, timezone, timedelta
from decimal import Decimal as D, ROUND_HALF_UP
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

# The parser accepts offsets such as +00:80 by normalizing minutes. Reject
# malformed timezones before conversion can move a disclosure boundary.
_OFFSET = re.compile(r"(?:Z|[+-](?:[01]\d|2[0-3])(?::?[0-5]\d)?)$")
_K3_SHA256 = "56e8a584a6a119f257b7ec0f1b8796aae0a8946b3201e57c115a977343394dd1"


def instant(value):
    if not isinstance(value, str) or not _OFFSET.search(value):
        raise ValueError("Expected an ISO timestamp with timezone")
    d = datetime.fromisoformat(value)
    if not d.tzinfo:
        raise ValueError("Expected an ISO timestamp with timezone")
    try:
        return d.astimezone(timezone.utc)
    except OverflowError as err:
        raise ValueError("Timestamp is outside the supported UTC range") from err


def availability(source):
    date = source.get("available")
    if not date or source.get("precision") == "unknown":
        return None
    if len(date) == 10:
        if not source.get("timezone"):
            return None
        try:
            zone = ZoneInfo(source["timezone"])
            midnight = datetime.fromisoformat(date).replace(tzinfo=zone) + timedelta(days=1)
            return midnight.astimezone(timezone.utc)
        except (ZoneInfoNotFoundError, OverflowError, ValueError):
            return None
    return instant(date)


def visible(source, cutoff):
    t = availability(source)
    return t is not None and t <= instant(cutoff)


def digest(obj):
    return hashlib.sha256(json.dumps(obj, sort_keys=True, ensure_ascii=False).encode()).hexdigest()


def num(x):
    return format(x, "f").rstrip("0").rstrip(".") if x.as_tuple().exponent < 0 else format(x, "f")


def rounded(x):
    return str(x.quantize(D(".01"), rounding=ROUND_HALF_UP))


def delta(a, b):
    left, right = D(a["value"]), D(b["value"])
    if a["unit"] == "bp":
        return num(right - left)
    return rounded(100 * (right / left - 1)) if left > 0 else None


def documented(f):
    d = (f.get("definition") or "").lower()
    return ("recast" in d or "exclude" in d) and ("peer-to-peer" in d or "p2p" in d)


def difference(a, b):
    bad = dict(status="incompatible", alert=False, relative=None)
    if any(a[k] != b[k] for k in ("unit", "period", "issuer", "metric")):
        return bad
    if any(a.get(k) != b.get(k) for k in ("segment", "currency", "duration")):
        return bad
    if a.get("scope") != b.get("scope") and not documented(b):
        return bad
    absolute = D(b["value"]) - D(a["value"])
    left = D(a["value"])
    relative = absolute / abs(left) if left else None
    tolerance = sum(D(f.get("precision") or "0") for f in (a, b)) / 2
    recast = documented(b) and not documented(a)
    if recast:
        state = "definition"
    elif not absolute:
        state = "unchanged"
    elif abs(absolute) <= tolerance:
        state = "rounding"
    elif not left and a["unit"] != "bp":
        state = "zero_base"
    else:
        state = "changed"
    alert = recast or (
        state == "changed" and (abs(absolute) >= 3 if a["unit"] == "bp" else abs(relative) >= D(".01"))
    )
    return dict(
        status=state,
        alert=alert,
        absolute=num(absolute),
        relative=num(relative) if relative is not None else None,
    )


def enrich(source, f):
    # Whitelist metadata. Do not project raw bytes, absolute paths or private fields.
    x = {
        **f,
        "title": source["title"],
        "url": source["url"],
        "available": source["available"],
        "family": source["family"],
        "sha256": source.get("sha256"),
        "kind": source.get("kind", "excerpt"),
    }
    x["id"] = digest([source["id"], f])[:20]
    return x


def implied(vol, rate):
    value, fee = D(vol["value"]), D(rate["value"])
    dv, df = (D(f.get("precision") or "0") / 2 for f in (vol, rate))
    scale = D("10000000")  # million to billion × bp to fraction
    return {
        "estimate": rounded(value * fee / scale),
        "low": num((value - dv) * (fee - df) / scale),
        "high": num((value + dv) * (fee + df) / scale),
    }


def build(records, cutoff, issuer=None, reviews=()):
    """Apply the time boundary before grouping, finding explanations or counting."""
    through = instant(cutoff)
    eligible = {}
    for record in records:
        if issuer and record["issuer"] != issuer:
            continue
        at = availability(record)
        if at is None or at > through:
            continue
        # Use a single eligible instant throughout joins, exports and the UI.
        # Keep date-only inputs unchanged in the underlying source journal.
        if len(record["available"]) == 10:
            record = dict(record, available=at.isoformat().replace("+00:00", "Z"))
        eligible[record["id"]] = record
    docs = sorted(eligible.values(), key=lambda r: (instant(r["available"]), r["id"]))
    grouped = defaultdict(list)
    issues = []
    facts = []
    for s in docs:
        if not s.get("facts") or s.get("warning"):
            issues.append({"id": s["id"], "reason": s.get("warning") or "No supported measure extracted"})
        elif s["issuer"] == "KSPI" and "Q" in s.get("period", "") and not s.get("chart_reviewed"):
            metrics = {f["metric"] for f in s["facts"] if f["period"] == s["period"]}
            for key, label in [("tpv", "payment volume"), ("rate", "take rate")]:
                if key not in metrics:
                    issues.append(dict(id=s["id"], reason="Check missing " + label + " for " + s["period"]))
        for f in s.get("facts", []):
            x = enrich(s, f)
            facts.append(x)
            grouped[(f["issuer"], f["period"], f["metric"])].append(x)
    findings = []
    history = []
    for (ticker, period, metric), series in list(grouped.items()):
        next_period = str(int(period[:4]) + 1) + period[4:]
        # Exclude same-period scope variants, which are not successive disclosures.
        for later in series:
            earlier = [
                f
                for f in series
                if f["family"] != later["family"] and instant(f["available"]) < instant(later["available"])
            ]
            if not earlier:
                continue
            original = earlier[0]
            if any(
                "scope" in f
                and str(f["scope"]).strip().casefold() in {"", "unknown", "none", "unspecified"}
                for f in (original, later)
            ):
                issues.append(
                    dict(id=later["source_id"], reason="Unknown reporting scope. Comparison withheld.")
                )
                continue
            cmp = difference(original, later)
            if cmp["status"] == "incompatible":
                conflict = next(
                    (
                        k
                        for k in ("unit", "currency", "duration", "segment", "scope")
                        if original.get(k) != later.get(k)
                    ),
                    "basis",
                )
                issues.append(
                    dict(
                        id=later["source_id"], reason="Incompatible " + conflict + ". Comparison withheld."
                    )
                )
                continue
            if any(h["key"] == [ticker, period, metric, later["family"]] for h in history):
                continue
            history.append(dict(key=[ticker, period, metric, later["family"]], **cmp))
            fid = digest([ticker, period, metric])[:16]
            findings = [old for old in findings if old["id"] != fid]
            if original["unit"] != "bp":
                # A documented definition change can still be material even
                # if one of the growth calculations has no valid denominator.
                for baseline in (original, later):
                    value = D(baseline["value"])
                    if value <= 0:
                        reason = "Zero baseline" if not value else "Negative baseline"
                        issues.append(
                            dict(
                                id=baseline["source_id"],
                                reason=f"{reason} for {period}. Growth cannot be computed on this basis.",
                            )
                        )
            if not cmp["alert"]:
                continue
            current = next(
                (
                    f
                    for f in grouped[ticker, next_period, metric]
                    if f["family"] == later["family"]
                    and all(
                        f.get(k) == later.get(k)
                        for k in ["unit", "scope", "currency", "segment", "duration"]
                    )
                ),
                None,
            )
            confirmed = cmp["status"] == "definition"
            selection = [original, later] + ([current] if current else [])
            bridge = []
            if metric == "rate":
                for f in (original, later):
                    volumes = [v for v in grouped[ticker, period, "tpv"] if v["family"] == f["family"]]
                    vol = next(
                        (
                            v
                            for v in volumes
                            if v["unit"] == "KZT m"
                            and v.get("currency", "KZT") == "KZT"
                            and all(v.get(k) == f.get(k) for k in ("segment", "scope", "duration"))
                        ),
                        None,
                    )
                    if vol:
                        bridge.append(dict(volume=vol, **implied(vol, f)))
                        selection.append(vol)
                    elif volumes:
                        issues.append(
                            dict(
                                id=volumes[0]["source_id"],
                                reason="No matching payment volume for the fee estimate. Check scope, period and units.",
                            )
                        )
                variants = [
                    v
                    for v in grouped[ticker, period[:4] + "FY", "tpv"]
                    if "hepsi" in str(v.get("scope", "")).lower()
                ]
                if variants:
                    selection.extend(
                        v
                        for v in grouped[ticker, period[:4] + "FY", "tpv"]
                        if v["family"] == variants[-1]["family"]
                    )
            version = digest([f["id"] for f in selection])[:20]
            previous = [
                r for r in reviews if r["finding_id"] == fid and instant(r["created_at"]) <= through
            ]
            review = previous[-1] if previous else None
            if confirmed:
                takeaway = "The issuer excluded peer-to-peer transfers from the earlier total. Using that revised figure puts both years on the same basis."
                question = "How much of comparable payment growth came from more active users, more frequent use or larger payments?"
            elif metric == "rate":
                takeaway = "The reported change depends on which baseline you use. The blended rate alone cannot establish a loss of pricing power."
                question = (
                    "How much of the difference survives after holding geography and payment mix constant?"
                )
            else:
                takeaway = "The same period appears with different totals. A change in reporting scope is possible. Its cause remains open."
                question = "Can the issuer reconcile both totals on a single reporting basis?"
            findings.append(
                dict(
                    id=fid,
                    version=version,
                    issuer=ticker,
                    period=period,
                    metric=metric,
                    cause="issuer_confirmed" if confirmed else "unresolved",
                    original=original,
                    later=later,
                    current=current,
                    revision=cmp["absolute"],
                    mixed=delta(original, current) if current else None,
                    consistent=delta(later, current) if current else None,
                    unit="bp" if metric == "rate" else "%",
                    evidence=selection,
                    bridge=bridge,
                    available=max((f["available"] for f in selection), key=instant),
                    takeaway=takeaway,
                    question=question,
                    review=review,
                    review_count=len(previous),
                    reopened=bool(review and review["version"] != version),
                )
            )
    # Combine corroborating volume changes with their rate finding for the same disclosure.
    ratekeys = {
        (x["issuer"], x["period"], x["later"]["family"])
        for x in findings
        if x["metric"] == "rate" and len(x["bridge"]) == 2
    }
    findings = [
        x
        for x in findings
        if x["metric"] == "rate" or (x["issuer"], x["period"], x["later"]["family"]) not in ratekeys
    ]
    findings.sort(key=lambda f: (instant(f["later"]["available"]), f["period"]), reverse=True)
    return dict(
        cutoff=cutoff,
        findings=findings,
        coverage=dict(
            documents=len(docs),
            observations=len(facts),
            comparisons=len(history),
            issues=issues,
            manifest=digest([(s["id"], s.get("sha256")) for s in docs]),
        ),
        documents=[
            {
                k: s.get(k)
                for k in ["id", "issuer", "title", "available", "url", "sha256", "kind", "locator"]
            }
            for s in docs
        ],
        observations=facts,
        history=history,
    )


def note(f, cutoff=None, coverage=None, private=False):
    """Generate one checkable, dated research note from the selected projection."""
    a, b, c = f["original"], f["later"], f["current"]
    rate = f["metric"] == "rate"
    metric = "Payments take rate" if rate else "Total payment volume"
    issuer = {"KSPI": "Kaspi.kz", "MELI": "MercadoLibre"}.get(f["issuer"], f["issuer"])

    def period(x):
        return x[4:] + " " + x[:4]

    def unit(x):
        return "bp" if x["unit"] == "bp" else x["unit"].replace(" m", " million")

    def signed(n, suffix):
        if n is None:
            return "Unavailable"
        return (
            (("+" if D(n) > 0 else "") + str(n)).replace("-", "−") + ("" if suffix == "%" else " ") + suffix
        )

    def formula(x, d):
        if not c or d is None:
            return "Unavailable"
        expr = f"{c['value']} − {x['value']}" if rate else f"100 × ({c['value']} ÷ {x['value']} − 1)"
        return f"{expr} = {signed(d, f['unit'])}"

    lines = [
        f"# {issuer} · {metric} · {period(f['period'])}",
        f"Reconstructed through {cutoff or f['available']} · {f['issuer']}",
        "**Issuer explanation on file**" if f["cause"] == "issuer_confirmed" else "**Cause unresolved**",
        f["takeaway"],
    ]
    if coverage and coverage["issues"]:
        lines.append(
            f"> Coverage is incomplete. Review {len(coverage['issues'])} source issues before relying on this comparison."
        )
    lines.append("## What changed")
    lines.append(
        f"For {period(a['period'])}, the first disclosure ({a['source_id']}) reported {a['raw']}. "
        f"The later comparison ({b['source_id']}) used {b['raw']}. "
        f"The revision was {b['value']} − {a['value']} = {signed(f['revision'], unit(a))}."
    )
    if c:
        lines.append(
            f"The {period(c['period'])} figure was {c['raw']} ({c['source_id']}). "
            f"The calculations below use {unit(a)}."
        )
        lines.append(
            "| Basis | Calculation |\n|---|---:|\n"
            + f"| Issuer comparison · {b['source_id']} | {formula(b, f['consistent'])} |\n"
            + f"| Mixed basis · illustrative only · {a['source_id']} | {formula(a, f['mixed'])} |"
        )
    else:
        lines.append("No compatible next-period value was available.")
    if b.get("definition"):
        lines.append(f"Reported change in definition ({b['source_id']})\n\n> {b['definition']}")
    # An attributed reading of one archived page, separate from extraction.
    # A replacement or a different comparator cannot inherit this explanation.
    if (
        rate
        and f["issuer"] == "KSPI"
        and f["period"] == "2025Q3"
        and c
        and b["source_id"] == c["source_id"] == "K3"
        and b.get("sha256") == c.get("sha256") == _K3_SHA256
        and f["consistent"] == "-2"
        and f["revision"] == "-6"
    ):
        lines.append(
            "Kaspi attributes the two-basis-point annual decline to product mix. "
            "That explanation does not reconcile the separate six-basis-point revision to Q3 2025. "
            f"[K3 · Payments Platform · p. 16]({b['url']})"
        )
    if f["bridge"]:
        lines.append("## Implied fees")
        lines.append(
            "Multiply payment volume by the reported rate. Divide by 10,000 to convert basis points to a fraction."
        )
        for item in f["bridge"]:
            v = item["volume"]
            r = next(x for x in (a, b) if x["family"] == v["family"])
            refs = " and ".join(dict.fromkeys((v["source_id"], r["source_id"])))
            lines.append(
                f"- {refs} · {num(D(v['value']) / 1000000)} trillion KZT × {r['value']} bp ≈ **{item['estimate']} billion KZT**. "
                f"Rounding range {item['low']} to {item['high']} billion KZT."
            )
        lines.append(
            "The inputs are rounded. The ranges assume a half-increment on either side of each printed value. The available annual scope figures cannot establish an exact quarterly fee reconciliation."
            if any("Hepsiburada" in e.get("scope", "") for e in f["evidence"])
            else "The inputs are rounded. Estimated fees cannot establish an exact quarterly reconciliation."
        )
    lines.extend(["## Open question", f["question"], "## Evidence"])
    for e in f["evidence"]:
        lines.append(
            f"- [{e['source_id']} · {e['title']}]({e['url']}) · {e['available']} · {e['locator']} · {period(e['period'])} · {e['raw']} ({e['value']} {unit(e)})"
        )
    if coverage:
        lines.append("## Coverage")
        lines.append(
            f"{coverage['documents']} source files · {coverage['observations']} observations · {len(coverage['issues'])} issues. "
            "Only the loaded collection is covered. Some documents represent the same release. SEC acceptance time is a proxy for availability."
        )
        lines.append(f"Manifest SHA-256 `{coverage['manifest']}`")
    if private and f.get("review"):
        r = f["review"]
        lines.append("## Private review")
        if f.get("reopened"):
            lines.append("Earlier assessment only. New evidence requires another review.")
        for k in ("thesis", "disposition", "reason"):
            lines.append(f"**{k.title()}**")
            lines.append("    " + str(r.get(k, "")).replace("\r", "").replace("\n", "\n    "))
    return "\n\n".join(lines) + "\n"
