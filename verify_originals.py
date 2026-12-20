"""Reproduce the private design cases on pinned original documents.

Run python verify_originals.py /path/to/raw to stay offline.
See docs/raw-check.md for provenance, limitations and optional retrieval.
"""
from __future__ import annotations

import argparse
from contextlib import nullcontext
from datetime import timedelta
import hashlib
import json
import os
from pathlib import Path
import re
import sys
from urllib.parse import urldefrag

import httpx
from lxml import html

from engine import acquire, compare
from engine.extract import extract

MANIFEST = Path(__file__).resolve().parent / "data" / "sources.json"


def require(ok, message):
    if not ok:
        raise ValueError(message)


def read_source(source, directory, client, contact):
    """Fetch only missing originals, checking the pinned digest before saving."""
    url = urldefrag(source["url"])[0]
    kind = acquire._kind(url)
    require(kind in {"pdf", "html"}, "unexpected original format")
    key = source["id"]
    require(re.fullmatch("[A-Z0-9]{1,16}", key), "invalid source ID")
    path = directory / (key + (".pdf" if kind == "pdf" else ".htm"))
    require(not path.is_symlink(), f"{key} symlink refused")
    missing = not path.exists()
    if missing:
        require(client is not None, f"{path.name} missing. Supply the original or explicitly request --fetch.")
        raw = acquire._get(client, url, contact)
    else:
        require(path.is_file() and 0 < path.stat().st_size <= acquire.MAX_BYTES, f"{key} invalid size")
        raw = path.read_bytes()
    require(hashlib.sha256(raw).hexdigest() == source["sha256"], f"{key} original hash mismatch. Review manually.")
    if missing:
        directory.mkdir(mode=0o700, parents=True, exist_ok=True)
        acquire._put(path, raw)
    return raw


def check_quote(fact, text):
    """Validate plain passages separately from parser metadata."""
    quote = fact["quote"]
    require(fact["raw"] in quote and quote in text, "quote absent from source or missing raw value")
    require(hashlib.sha256(quote.encode()).hexdigest() == fact["quote_sha256"], "broken quote digest")
    require(fact.get("definition", "") in text, "missing footnote in original")


def observations(source, raw):
    kind = "pdf" if raw.startswith(b"%PDF") else "html"
    period = acquire._identity(raw, kind, source["issuer"])
    require(period == source["period"], "document cover disagrees with manifest")
    # Withhold the excerpt and its answers from the full-document parser.
    meta = {**source, "kind":kind, "text":""}
    retrieved = extract(meta, raw)
    reviewed = extract(source)
    require(retrieved and reviewed, "no matching observations")
    if kind == "html":
        root = html.fromstring(raw, parser=html.HTMLParser(encoding="utf-8", no_network=True))
        body = " ".join(" ".join(root.itertext()).split())
        for fact in retrieved:
            check_quote(fact, body)
    else:
        # Chart labels are positioned graphically, not in prose reading order.
        import pymupdf
        with pymupdf.open(stream=raw, filetype="pdf") as doc:
            tokens = {w[4] for w in doc[15].get_text("words")}
        for fact in retrieved:
            period = fact["period"]
            label = period[-1] + "Q’" + period[2:4]
            require({fact["raw"], label, "TPV", "KZT"} <= tokens, "missing chart label or value")
            require(fact["quote"] == source["text"], "PDF layout disagrees with visual transcription")
    for fact in reviewed:
        check_quote(fact, source["text"])
    fields = ("issuer","metric","period","unit","scope","value","precision","role","raw","definition")
    def values(facts):
        return sorted(tuple(f[k] for k in fields) for f in facts)
    require(values(retrieved) == values(reviewed), "original and excerpt observations differ")
    return dict(meta, facts=retrieved), dict(source, facts=reviewed)


def summary(snapshot):
    """Compare semantics. Extraction method, quote length and evidence IDs can legitimately differ."""
    keys = ("issuer","period","metric","cause","revision","mixed","consistent","unit")
    return sorted(tuple(f[key] for key in keys) +
                  (tuple((b["estimate"],b["low"],b["high"]) for b in f["bridge"]),)
                  for f in snapshot["findings"])


def replay(records):
    """Check both sides of each release instant against a physically truncated source set."""
    times = sorted({compare.availability(s) for s in records})
    for t in times:
        for boundary in (t - timedelta(seconds=1), t):
            cutoff = boundary.isoformat()
            visible = [s for s in records if compare.availability(s) <= boundary]
            full = compare.build(records, cutoff)
            partial = compare.build(visible, cutoff)
            require(full == partial, f"future data affected replay at {cutoff}")
            require(len(full["documents"]) == len(visible), f"wrong coverage at {cutoff}")
            yield full


def verify(directory: Path, fetch=False):
    sources = json.loads(MANIFEST.read_text(encoding="utf-8"))
    require(len(sources) == len({s["id"] for s in sources}) == 10, "expected the ten R1 sources")
    contact = acquire._agent(os.getenv("SEC_USER_AGENT", "")) if fetch else ""
    originals, excerpts = [], []
    with (httpx.Client() if fetch else nullcontext()) as client:
        for s in sources:
            try:
                raw = read_source(s, directory, client, contact)
                a, b = observations(s, raw)
            except (ValueError, OSError) as error:
                raise ValueError(f"{s['id']}: {error}") from error
            originals.append(a)
            excerpts.append(b)
            print(f"{s['id']:6}  {len(a['facts'])} observations   {s['sha256'][:12]}…")
    boundaries = 0
    for left, right in zip(replay(originals), replay(excerpts), strict=True):
        require(summary(left) == summary(right), f"case mismatch at {left['cutoff']}")
        require(left["history"] == right["history"], "comparison history differs")
        boundaries += 1
    require(not left["coverage"]["issues"], "source review needed")
    print(f"{boundaries} boundaries × two representations matched truncated histories")
    for entry in summary(left):
        print("  ".join(str(v) for v in entry[:8]))
    print(f"Verified {len(originals)} sources, {len(left['observations'])} observations, "
          f"{len(left['findings'])} findings. Manifest {left['coverage']['manifest']}")
    return left


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", nargs="?", type=Path, default=Path("raw"))
    parser.add_argument("--fetch", action="store_true", help="Retrieve missing pinned documents with SEC_USER_AGENT")
    args = parser.parse_args()
    try:
        verify(args.directory, args.fetch)
    except (ValueError, KeyError, OSError) as error:
        sys.exit(f"Verification stopped. {error}")
