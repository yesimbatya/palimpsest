"""EDGAR acquisition for a two-company watchlist.

Network requests originate only from validated submission records and SEC
document tables. Filing bodies are data, never instructions or URL sources.
Manual inputs cannot certify their own availability for historical replay.
"""

from __future__ import annotations

from datetime import UTC, datetime
from hashlib import sha256
import json
import os
from pathlib import Path
import re
from tempfile import NamedTemporaryFile
import threading
import time
from urllib.parse import urldefrag

import httpx
from lxml import html


CIKS = {"KSPI": "1985487", "MELI": "1099590"}
PDF_URLS = {"https://ir.kaspi.kz/media/3Q_2026_Results.pdf"}
MAX_BYTES = 25 * 1024**2
MAX_DOCUMENTS = 6
MAX_SECONDS = 100
_MANIFEST = Path(__file__).resolve().parent.parent / "data" / "sources.json"
_ARCHIVE_URL = re.compile(
    r"https://www\.sec\.gov/Archives/edgar/data/(1985487|1099590)/([0-9]{18})/"
    r"([A-Za-z0-9][A-Za-z0-9_\-.]{0,140}\.html?)"
)
_REQUEST_LOCK = threading.Lock()
_ARCHIVE_LOCK = threading.Lock()
_last_request = 0.0


class SourceError(ValueError):
    """Safe, non-secret summary for the operator's coverage queue."""


class _Stop(SourceError):
    """Stop the entire refresh on a denial or an exhausted budget."""


def _pace() -> None:
    """One shared limiter for all worker threads in the local service."""
    global _last_request
    with _REQUEST_LOCK:
        wait = _last_request + 0.5 - time.monotonic()
        if wait > 0:
            time.sleep(wait)
        _last_request = time.monotonic()


def _agent(contact: str) -> str:
    if not isinstance(contact, str) or not re.fullmatch(r"[ -~]{1,200}", contact):
        raise SourceError("Set SEC_USER_AGENT to an organization name and contact email.")
    if not re.search(r"(?:^|\s)[^ @]+@[^ @]+\.[^ @]+$", contact):
        raise SourceError("SEC_USER_AGENT needs a contact email.")
    return contact if " " in contact else "Palimpsest/1.0 " + contact


def _submissions(issuer: str) -> str:
    if issuer not in CIKS:
        raise SourceError("Unsupported issuer.")
    return "https://data.sec.gov/submissions/CIK" + CIKS[issuer].zfill(10) + ".json"


def _kind(url: str) -> str:
    if url in PDF_URLS:
        return "pdf"
    if url in {_submissions(i) for i in CIKS}:
        return "json"
    if _ARCHIVE_URL.fullmatch(url) and ".." not in url:
        return "html"
    raise SourceError("Unapproved document URL.")


def _get(client: httpx.Client, url: str, contact: str, deadline: float | None = None) -> bytes:
    kind = _kind(url)
    headers = {"User-Agent": _agent(contact), "Accept-Encoding": "identity"}
    end = deadline or time.monotonic() + MAX_SECONDS
    for attempt in range(2):
        _pace()
        remaining = end - time.monotonic()
        if remaining <= 0:
            raise _Stop("Refresh time budget exhausted.")
        try:
            with client.stream(
                "GET", url, headers=headers, follow_redirects=False, timeout=min(12, remaining)
            ) as response:
                code = response.status_code
                if code in (401, 403, 429):
                    raise _Stop(f"EDGAR HTTP {code}. Stopped. Verify contact and access before retrying.")
                if 300 <= code < 400:
                    raise SourceError("Redirect rejected. Verify the canonical source URL.")
                if code in (502, 503, 504) and not attempt:
                    time.sleep(1)
                    continue
                if code != 200:
                    raise SourceError(f"HTTP {code} for the requested document.")
                mime = response.headers.get("Content-Type", "").partition(";")[0].lower().strip()
                allowed = {
                    "json": ("application/json", "text/json"),
                    "html": ("text/html", "application/xhtml+xml"),
                    "pdf": ("application/pdf",),
                }
                if mime not in allowed[kind]:
                    raise SourceError("Unsupported server content type.")
                size = response.headers.get("Content-Length", "0")
                limit = 5 * 1024**2 if kind == "json" or url.endswith("-index.html") else MAX_BYTES
                if not size.isdecimal() or len(size) > 15 or int(size) > limit:
                    raise SourceError("Invalid or excessive document size.")
                result = bytearray()
                for chunk in response.iter_bytes(65536):
                    if time.monotonic() > end:
                        raise _Stop("Refresh time budget exhausted.")
                    if len(result) + len(chunk) > limit:
                        raise SourceError("Document exceeds size budget.")
                    result.extend(chunk)
                if not result:
                    raise SourceError("Empty document.")
                return bytes(result)
        except httpx.TransportError:
            if not attempt:
                time.sleep(1)
                continue
            raise SourceError("Connection failed after one retry.") from None
        except httpx.HTTPError:
            raise SourceError("Invalid HTTP response.") from None
    raise SourceError("Retrieval failed.")


def _html(raw: bytes):
    try:
        return html.fromstring(raw, parser=html.HTMLParser(no_network=True, huge_tree=False))
    except (ValueError, TypeError, html.etree.LxmlError):
        raise SourceError("Unreadable document structure.") from None


def _identity(raw: bytes, kind: str, issuer: str) -> str:
    """Check the actual filing cover. A 6-K's EDGAR reportDate can be its filing day."""
    if not raw or len(raw) > MAX_BYTES:
        raise SourceError("Empty or oversized filing.")
    if kind == "pdf":
        if not raw.startswith(b"%PDF-"):
            raise SourceError("PDF signature missing.")
        import pymupdf

        try:
            with pymupdf.open(stream=raw, filetype="pdf") as document:
                cover = document[0].get_text()
        except Exception:
            raise SourceError("Unreadable PDF cover.") from None
    elif kind == "html":
        if not re.search(rb"<html\b", raw[:32768], re.I):
            raise SourceError("Expected a filing in HTML.")
        doc = _html(raw[: 2048 * 1024])
        for node in doc.xpath('//script|//style|//head|//*[local-name()="ix:header"]'):
            node.drop_tree()
        cover = " ".join(doc.itertext())
    else:
        raise SourceError("Expected either an HTML filing or an approved PDF.")
    head = " ".join(cover.split())[:2400]
    issuer_pattern = {"KSPI": r"\bKaspi\.kz\b", "MELI": r"\bMercado\s*Libre\b"}
    if issuer not in CIKS or not re.search(issuer_pattern[issuer], head, re.I):
        raise SourceError("Issuer missing from the document cover.")
    annual = re.search(r"fiscal year ended\s+(?:December 31\s*,?\s*|31 December )(20\d{2})", head, re.I)
    if annual:
        return annual[1] + "FY"
    quarter = re.search(r"\b([1-4])Q\s*(?:(?:and|&)\s*(?:1H|9M|FY)\s*)?(20\d{2})\b", head, re.I)
    if issuer == "KSPI" and quarter:
        return quarter[2] + "Q" + quarter[1]
    raise SourceError("No supported fiscal period on the document cover.")


def _put(path: Path, body: bytes) -> None:
    """Atomically create an immutable byte object. Never replace an existing path."""
    path.parent.mkdir(parents=True, exist_ok=True)
    with NamedTemporaryFile(dir=path.parent, delete=False) as tmp:
        name = Path(tmp.name)
        tmp.write(body)
    try:
        os.link(name, path)
    except FileExistsError:
        if path.is_symlink() or path.read_bytes() != body:
            raise SourceError("Archive integrity check failed.") from None
    finally:
        name.unlink(missing_ok=True)


def _iso(dt: datetime) -> str:
    return dt.astimezone(UTC).isoformat().replace("+00:00", "Z")


def _seed(url: str) -> dict:
    if not _MANIFEST.exists():
        return {}
    records = json.loads(_MANIFEST.read_text(encoding="utf-8"))
    return next((r for r in records if urldefrag(r["url"])[0] == url), {})


def _archive(metadata: dict, raw: bytes, archive: Path, *, edgar_time: str | None = None) -> dict:
    issuer = metadata.get("issuer")
    url = metadata.get("url")
    if not isinstance(url, str) or not isinstance(issuer, str) or issuer not in CIKS:
        raise SourceError("Expected an issuer and approved URL.")
    url = urldefrag(url)[0]
    kind = _kind(url)
    sec = _ARCHIVE_URL.fullmatch(url)
    if (sec and sec[1] != CIKS[issuer]) or (not sec and (issuer != "KSPI" or kind != "pdf")):
        raise SourceError("Source URL does not match issuer.")
    period = _identity(raw, kind, issuer)
    if metadata.get("period") and period != metadata["period"]:
        raise SourceError("Reporting period mismatch.")
    digest = sha256(raw).hexdigest()
    seed = _seed(url)
    if seed and seed["period"] != period:
        raise SourceError("Reporting period differs from the approved manifest.")
    accession = f"{sec[2][:10]}-{sec[2][10:12]}-{sec[2][12:]}" if sec else None
    archive = Path(archive).resolve()
    object_path = archive / "objects" / digest[:2] / digest
    ref = archive / "provenance" / sha256(url.encode()).hexdigest()
    metadata_path = ref / (digest + ".json")
    with _ARCHIVE_LOCK:
        _put(object_path, raw)
        # Preserve an original manual import when the same bytes are later
        # independently verified. A different payload never inherits its date.
        proof = ref / (digest + ".verified.json")
        known = bool(seed and seed.get("sha256") == digest)
        prior = any(p.name.split(".")[0] != digest for p in ref.glob("*.json")) or bool(seed.get("sha256"))
        verified = seed.get("available") if known else (edgar_time if not prior else None)
        if metadata_path.exists():
            latest = proof if proof.exists() else metadata_path
            record = json.loads(latest.read_text(encoding="utf-8"))
            if record["sha256"] != digest or urldefrag(record["url"])[0] != url:
                raise SourceError("Provenance integrity check failed.")
            if record["available"] or not verified:
                return dict(record, path=str(object_path))
            metadata_path = proof
        citation = "Approved source manifest" if known else "EDGAR acceptanceDateTime"
        title = f"{issuer} {period} results"
        source = {
            "id": seed["id"] if known else "sec-" + sha256((url + digest).encode()).hexdigest()[:24],
            "issuer": issuer,
            "url": url,
            "title": seed.get("title", title) if known else title,
            "family": seed.get("family") or accession or url,
            "period": period,
            "accession": accession,
            "available": verified,
            "available_evidence": citation if verified else None,
            "precision": seed["precision"] if known else ("second" if verified else "unknown"),
            "retrieved": _iso(datetime.now(UTC)),
            "sha256": digest,
            "kind": kind,
            "mime": "text/html" if kind == "html" else "application/pdf",
            "text": "",
            "locator": "Source document",
            "parser_version": "cover/1",
        }
        if known:
            for key in ("chart_reviewed", "time_evidence", "time_url", "form", "locator", "url"):
                if key in seed:
                    source[key] = seed[key]
        elif verified:
            source["time_url"] = _submissions(issuer)
            source["time_evidence"] = f"SEC submissions acceptanceDateTime for {accession} (UTC)"
        if not verified:
            source["warning"] = (
                "Changed bytes. Verify replacement date before replay."
                if prior
                else "Unverified public availability. Excluded from replay."
            )
        _put(metadata_path, json.dumps(source, sort_keys=True).encode())
        return dict(source, path=str(object_path))


def import_source(metadata: dict, raw: bytes, archive: Path) -> dict:
    """Archive a manual copy. Caller-provided paths, IDs, names and dates are untrusted."""
    return _archive(metadata, raw, archive)


def _exhibit(index: bytes, folder: str) -> str | None:
    for row in _html(index).xpath("//tr"):
        cells = row.xpath("./td")
        if len(cells) < 4:
            continue
        if not re.fullmatch(r"EX-99(?:[._]0?1)?", cells[3].text_content().strip(), re.I):
            continue
        # Use the filename, not the href. Reconstruct the URL inside the original accession.
        names = cells[2].xpath(".//a/text()")
        if len(names) != 1 or not re.fullmatch(r"[A-Za-z0-9_.-]+\.html?", names[0].strip()):
            raise SourceError("Unexpected exhibit filename.")
        target = folder + names[0].strip()
        _kind(target)
        return target
    return None


def _recent(raw: bytes, issuer: str) -> list[dict]:
    try:
        feed = json.loads(raw)
        if str(feed["cik"]).lstrip("0") != CIKS[issuer]:
            raise SourceError("Submissions identifier differs from request.")
        recent = feed["filings"]["recent"]
        keys = ("form", "primaryDocument", "accessionNumber", "reportDate", "acceptanceDateTime")
        if any(not isinstance(recent[k], list) or len(recent[k]) != len(recent["form"]) for k in keys):
            raise SourceError("Inconsistent submissions columns.")
        candidates = []
        for i, form in enumerate(recent["form"]):
            if form not in (("6-K", "20-F") if issuer == "KSPI" else ("10-K",)):
                continue
            record = {k: recent[k][i] for k in keys}
            if not all(isinstance(value, str) for value in record.values()):
                raise SourceError("Expected string values in submissions record.")
            if not re.fullmatch(r"[0-9]{10}-[0-9]{2}-[0-9]{6}", record["accessionNumber"]):
                raise SourceError("Bad accession.")
            instant = datetime.fromisoformat(record["acceptanceDateTime"])
            if not instant.tzinfo:
                raise SourceError("Ambiguous SEC availability.")
            record["available"] = _iso(instant)
            candidates.append(record)
    except (KeyError, TypeError, ValueError, IndexError, RecursionError) as exc:
        if isinstance(exc, SourceError):
            raise
        raise SourceError("Unreadable EDGAR submissions data.") from None
    if issuer == "KSPI":
        annual = [r for r in candidates if r["form"] == "20-F"][:1]
        return annual + [r for r in candidates if r["form"] == "6-K"][:10]
    return candidates[:MAX_DOCUMENTS]


def refresh(issuer: str, archive: Path, contact: str) -> dict:
    """One bounded scan. Errors are returned alongside successful reads for stale-state reporting."""
    result = {"sources": [], "errors": []}
    deadline = time.monotonic() + MAX_SECONDS
    try:
        feed_url = _submissions(issuer)
        agent = _agent(contact)
        with httpx.Client() as client:
            records = _recent(_get(client, feed_url, agent, deadline), issuer)
            for record in records:
                acc = record["accessionNumber"]
                folder = f"https://www.sec.gov/Archives/edgar/data/{CIKS[issuer]}/{acc.replace('-', '')}/"
                try:
                    metadata = {"issuer": issuer}
                    if record["form"] == "6-K":
                        index = _get(client, folder + acc + "-index.html", agent, deadline)
                        url = _exhibit(index, folder)
                        if not url:
                            continue
                    else:
                        url = folder + record["primaryDocument"]
                        metadata["period"] = record["reportDate"][:4] + "FY"
                    raw = _get(client, url, agent, deadline)
                    source = _archive(dict(metadata, url=url), raw, archive, edgar_time=record["available"])
                    if source.get("warning"):
                        raise SourceError(source["warning"])
                    result["sources"].append(source)
                    if len(result["sources"]) == MAX_DOCUMENTS:
                        break
                except _Stop:
                    raise
                except SourceError as exc:
                    result["errors"].append(f"{acc}: {exc}")
            if not result["sources"] and not result["errors"]:
                result["errors"].append("No supported disclosures in the bounded selection.")
    except SourceError as exc:
        result["errors"].append(f"{issuer}: {exc}")
    except (OSError, ValueError, TypeError):
        result["errors"].append("Could not process document metadata or local archive.")
    return result
