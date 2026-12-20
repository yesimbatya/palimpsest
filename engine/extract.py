"""Narrow disclosure parsers for the supported issuer/metric families.

Excerpts are reviewed passages from the input manifest. Raw HTML is independently
scoped to the identified issuer, period and section or table. Deltas, alert
thresholds and the expected values of the design cases do not enter extraction.
"""
from decimal import Decimal
import hashlib
import re

from lxml import html


VERSION = "1.0"
QUARTER = r"[1-4]Q 20[0-9]{2}"
PERCENT = r"[0-9]{1,2}(?:\.[0-9]{1,4})?\s*%"
NUMBER = r"(?:[0-9]{1,3}(?:,[0-9]{3})+|[0-9]+)(?:\.[0-9]+)?"
MONEY_SCALE = {"million": 1, "billion": 1000, "trillion": 1000000}


def _clean(text):
    return " ".join(text.split())


def _decimal_text(x):
    return format(x, "f") if x != x.to_integral() else str(int(x))


def _fact(src, period, unit, raw, quote, locator, method, scope, scale=1, definition=""):
    number = re.search(NUMBER, raw).group().replace(",", "")
    value = Decimal(number)
    increment = Decimal(1).scaleb(value.as_tuple().exponent)
    if raw not in quote:
        raise ValueError("Observation missing from evidence")
    return {
        "source_id": src["id"], "issuer": src["issuer"], "period": period,
        "metric": "rate" if unit == "bp" else "tpv",
        "raw": raw, "unit": unit, "value": _decimal_text(value * scale),
        "precision": _decimal_text(increment * scale), "quote": quote,
        "locator": " · ".join(filter(None, [src.get("locator"), locator])),
        "method": method, "scope": scope, "definition": definition,
        "role": "current" if period == src["period"] else "comparative",
        "quote_sha256": hashlib.sha256(quote.encode()).hexdigest(),
        "parser_version": VERSION,
    }


def _quarter(label):
    quarter, year = label.split()
    return year + "Q" + quarter[0]


def _check_pair(period, prior):
    if (int(period[:4]) != int(prior[:4]) + 1 or period[4:] != prior[4:]):
        raise ValueError("Prior period must be the same quarter a year earlier")


def _payments(src, text, method):
    """Require either the issuer's named rate or an explicit TPV-growth anchor."""
    value_pattern = (rf"During ({QUARTER}),\s*(?:constant[- ]currency )?TPV\b"
                     rf"[^.!?]{{0,110}}?\bto (KZT\s*{NUMBER}\s+(million|billion|trillion))")
    direct = (rf"\bPayments take[- ]rate during ({QUARTER}) was ({PERCENT})"
              rf"(?:,?\s+(?:compared (?:with|to)|down from|up from) ({PERCENT}) in ({QUARTER}))?")
    compared = (rf"\bTPV growth reflects take[- ]rate (decline|decrease|increase|growth)"
                rf" to ({PERCENT}) from ({PERCENT}) in ({QUARTER})")
    volume = list(re.finditer(value_pattern, text, re.I))
    current = list(re.finditer(direct, text, re.I))
    pair = list(re.finditer(compared, text, re.I))
    if len(volume) > 1 or len(current) + len(pair) != 1:
        raise ValueError("Expected one Payments take-rate comparison and at most one TPV anchor")
    period = src["period"]
    rows = []
    if volume:
        v = volume[0]
        if _quarter(v[1]) != period:
            raise ValueError("TPV period differs from source period")
        rows.append(_fact(src, period, "KZT m", v[2], v[0], "Payments Platform / TPV",
                          method, "Payments", MONEY_SCALE[v[3].lower()]))
    if current:
        match = current[0]
        if _quarter(match[1]) != period:
            raise ValueError("Payments take-rate period mismatch")
    else:
        match = pair[0]
        if not volume or not (0 <= match.start()-volume[0].end() < 1500):
            raise ValueError("Missing TPV period anchor in the same section")
        if re.search(r"\b(?:marketplace|fintech|e-commerce)\b", text[volume[0].end():match.start()], re.I):
            raise ValueError("Comparison spans multiple segments")
        direction = -1 if match[1].lower() in ("decline", "decrease") else 1
        if direction * (Decimal(match[2][:-1]) - Decimal(match[3][:-1])) <= 0:
            raise ValueError("Reported direction and rate values conflict")
    locator = "Payments Platform / Take rate"
    rows.append(_fact(src, period, "bp", match[2], match[0], locator, method, "Payments", 100))
    if match[3]:
        prior = _quarter(match[4])
        _check_pair(period, prior)
        rows.append(_fact(src, prior, "bp", match[3], match[0], locator, method, "Payments", 100))
    return rows


def _numeric_cells(text):
    if not re.fullmatch(r"[\s$|0-9.,]+", text) or re.search(r"\$\s*\$", text):
        raise ValueError("Unsupported monetary row or insufficient cell data")
    values = text.replace("$", " ").replace("|", " ").split()
    if not values or not all(re.fullmatch(NUMBER, n) for n in values):
        raise ValueError("Ambiguous numeric cell")
    return values


def _annual_kaspi(src, lines, method):
    """The FY table may repeat the most recent year in a second currency."""
    annual = []
    head = None
    for i, line in enumerate(lines):
        match = re.fullmatch(r"TPV( including Hepsiburada)?\s*(?:\(\d+\))?\s*(?=[0-9])(.*)", line, re.I)
        if not match:
            continue
        if head is None:
            head = " ".join(lines[:i])
        years = re.findall(r"\b20[0-9]{2}\b", head)
        values = _numeric_cells(match[2])
        if not re.search(r"year ended December 31", head, re.I) or not re.search(r"(?:₸|KZT)\s*billion", head, re.I):
            raise ValueError("Missing fiscal year or tenge unit")
        if len(years) != len(values):
            raise ValueError("Unmatched year/value columns")
        if len(years) > 1 and years[-1] == years[-2] and "$ billion" in head:
            years, values = years[:-1], values[:-1]
        if len(set(years)) != len(years) or max(years)+"FY" != src["period"]:
            raise ValueError("Ambiguous annual columns or period mismatch")
        scope = "Including Hepsiburada" if match[1] else "Reported TPV"
        for year, value in zip(years, values):
            annual.append(_fact(src, year+"FY", "KZT m", value, line,
                                "Payments / " + scope + " / " + year, method, scope, 1000))
    return annual


def _meli_periods(header, n):
    """Support both annual tables and paired quarter/YTD columns in 10-Qs."""
    header = re.sub(r"\bthree and (six|nine) months ended", r"three months ended and \1 months ended", header, flags=re.I)
    durations = re.findall(r"(three months?|six months?|nine months?|years?)\s+ended", header, re.I)
    dates = re.findall(r"(?:March 31|June 30|September 30|December 31)", header, re.I)
    years = re.findall(r"\b20[0-9]{2}\b", header)
    if not durations or not dates or len(years) != n or n % len(durations):
        raise ValueError("Fiscal headers do not resolve to one period per value")
    if len(dates) == 1:
        dates *= len(durations)
    if len(dates) != len(durations):
        raise ValueError("Ambiguous month/day headers")
    months = {"march 31": "Q1", "june 30": "Q2", "september 30": "Q3", "december 31": "Q4"}
    periods = []
    for duration, end in zip(durations, dates):
        suffix = {"three": months[end.lower()], "six": "H1", "nine": "M9",
                  "year": "FY", "years": "FY"}[duration.split()[0].lower()]
        if suffix in ("FY", "H1", "M9") and end.lower() != {
                "FY": "december 31", "H1": "june 30", "M9": "september 30"}[suffix]:
            raise ValueError("Unsupported non-calendar reporting period")
        periods.extend([suffix]*(n//len(durations)))
    result = [year + period for year, period in zip(years, periods)]
    if len(set(result)) != len(result):
        raise ValueError("Repeated fiscal period")
    return result


def _meli(src, lines, notes, method):
    matches = [(i, re.fullmatch(r"Total payment volume\s*(?:\(([^)]+)\))?\s*(.*)", line, re.I))
               for i, line in enumerate(lines)]
    hits = [(i, match) for i, match in matches if match]
    if len(hits) != 1:
        raise ValueError("Expected one total payment volume row")
    i, match = hits[0]
    # Stop the header before the first metric so earlier row values cannot be years.
    head = " ".join(lines[:i])
    unit = re.search(r"\b(millions?|billions?)\b", head, re.I)
    if not unit or not ("$" in match[2] or re.search(r"\bUSD\b", head, re.I)):
        raise ValueError("Missing dollar scale")
    if re.search(r"\b(?:EUR|BRL|ARS|MXN)\b", head, re.I):
        raise ValueError("Mixed monetary units")
    values = _numeric_cells(match[2])
    fiscal_header = head[:unit.start()]
    if "ended" not in fiscal_header.lower():
        fiscal_header = head
    periods = _meli_periods(fiscal_header, len(values))
    if src["period"] not in periods or max(p[:4] for p in periods) != src["period"][:4]:
        raise ValueError("Period does not match the table")
    data = list(zip(periods, values))
    note = match[1]
    if note:
        section = re.search(r"\(" + re.escape(note) + r"\)\s*(.*?)(?=\(\d+\)\s*[A-Z]|$)", notes)
        if section:
            notes = section[1]
        elif re.search(r"\(\d+\)", notes):
            notes = ""
    recast = re.search(r"recast to exclude peer[- ]to[- ]peer transactions", notes, re.I)
    definition = recast[0] if recast else ""
    scope = "Excludes peer-to-peer" if recast else "Reported TPV"
    locator = "Key performance metrics / Total payment volume" + (f" ({note})" if note else "")
    scale = MONEY_SCALE[unit[0].lower().rstrip("s")]
    return [_fact(src, p, "USD m", value, match[0], locator + " / " + p, method, scope, scale, definition)
            for p, value in data if p[4:] == src["period"][4:]]


def _chart(src, text, method):
    if src.get("chart_reviewed") is not True or not re.search(r"\bTPV\s*\(?KZT\)?", text, re.I):
        raise ValueError("TPV chart requires verified column labels and a KZT unit")
    pairs = re.findall(r"([1-4])Q[’']([0-9]{2})\s+([0-9]+(?:\.[0-9]+)?T)\b", text)
    if len(pairs) != 2:
        raise ValueError("Expected two reviewed TPV columns")
    periods = ["20"+y+"Q"+q for q, y, _ in pairs]
    _check_pair(periods[1], periods[0])
    if periods[1] != src["period"]:
        raise ValueError("Chart does not cover this release")
    return [_fact(src, p, "KZT m", value, text, "TPV chart / "+p, method, "Payments", 1000000)
            for p, (_, _, value) in zip(periods, pairs)]


def _pdf(src, raw):
    """Read the TPV chart by aligning the x-centres of its data labels and quarter captions."""
    import pymupdf
    if not src.get("chart_reviewed") or src["issuer"] != "KSPI":
        raise ValueError("Manual chart verification required")
    if src.get("sha256") and hashlib.sha256(raw).hexdigest() != src["sha256"]:
        raise ValueError("Review applies to a different PDF version")
    with pymupdf.open(stream=raw, filetype="pdf") as doc:
        if not 0 < len(doc) < 200 or "kaspi" not in doc[0].get_text().lower():
            raise ValueError("Expected a Kaspi investor release")
        for page in doc:
            if "payments platform" not in page.get_text().lower():
                continue
            words = [((w[0]+w[2])/2, (w[1]+w[3])/2, w[4]) for w in page.get_text("words")]
            values = sorted(w for w in words if re.fullmatch(r"\d+(?:\.\d+)?T", w[2]))
            if len(values) != 2:
                continue
            left, right = values
            tolerance = (right[0]-left[0])/4
            if tolerance <= 0:
                raise ValueError("TPV column centres overlap")
            axes = [(x, y) for x, y, token in words if token == "TPV" and
                    any(abs(a-x) < tolerance and y < b < y+2*tolerance and t == "KZT" for a,b,t in words)]
            if not any(0 < left[0]-x < 6*tolerance and y < left[1] for x,y in axes):
                raise ValueError("No nearby TPV axis denominated in KZT")
            pairs = []
            for x, y, value in values:
                labels = [t for a,b,t in words if abs(a-x) < tolerance and b > y and
                          re.fullmatch(r"[1-4]Q[’']\d\d", t)]
                if len(labels) != 1:
                    raise ValueError("Ambiguous chart column alignment")
                pairs.append(labels[0]+" "+value)
            return _chart(src, "TPV (KZT)\n"+"\n".join(pairs),
                          f"PDF p. {page.number + 1}, column positions and visual review")
    raise ValueError("TPV chart not identified")


def extract(source: dict, raw: bytes | None = None) -> list[dict]:
    """Return supported observations with source evidence, abstaining on ambiguous layouts."""
    issuer = source.get("issuer")
    if issuer not in ("MELI", "KSPI") or not re.fullmatch(r"20\d\d(?:Q[1-4]|FY|M9|H1)", source.get("period", "")):
        raise ValueError("Unsupported issuer or period")
    if raw is not None and len(raw) > 32 * 1024 * 1024:
        raise ValueError("Source size above the supported limit")
    if raw is not None and raw.startswith(b"%PDF"):
        return _pdf(source, raw)
    root = None
    if raw is not None:
        if not raw.strip():
            raise ValueError("Empty source document")
        root = html.fromstring(raw, parser=html.HTMLParser(encoding="utf-8", no_network=True))
        for node in root.xpath('//script|//style|//noscript|//template|//*[@hidden]'):
            node.drop_tree()
        text = _clean(" ".join(root.itertext()))
        if not re.search({"KSPI": r"Kaspi\.kz", "MELI": r"Mercado\s*Libre"}[issuer], text, re.I):
            raise ValueError("Missing issuer identity")
    else:
        text = source.get("text", "")
    method = "HTML" if root is not None else "Reviewed excerpt"
    if issuer == "KSPI" and not source["period"].endswith("FY"):
        if re.match(r"^TPV\s*\(", text, re.I):
            return _chart(source, text, "Visually reviewed chart transcription")
        return _payments(source, _clean(text), method)
    if root is None:
        lines = [_clean(l) for l in text.splitlines() if l.strip()]
        notes = _clean(text)
    else:
        tables = []
        row_label = r"Total payment volume\b" if issuer == "MELI" else r"TPV including Hepsiburada\b"
        for j, tbl in enumerate(root.xpath("//table"), 1):
            rows = [_clean(" ".join(tr.itertext())) for tr in tbl.xpath("./tr|./tbody/tr|./thead/tr")]
            if any(re.match(row_label, row, re.I) for row in rows):
                tables.append((j, rows, tbl))
        if len(tables) != 1:
            raise ValueError("Expected one supported payment table")
        j, lines, tbl = tables[0]
        method += f" table {j}"
        notes = _clean(" ".join(tbl.xpath("following::text()[position() <= 125]")))[:4500]
    if issuer == "MELI":
        return _meli(source, lines, notes, method)
    return _annual_kaspi(source, lines, method)
