"""No network or user credentials required. SEC schemas are represented by tiny fixtures."""

import hashlib
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import httpx

from engine import acquire as ac


CIK = "1985487"
ACCESSION = "0001985487-26-009813"
SUBMISSIONS = "https://data.sec.gov/submissions/CIK0001985487.json"
FOLDER = "https://www.sec.gov/Archives/edgar/data/1985487/000198548726009813/"
INDEX = FOLDER + ACCESSION + "-index.html"
EXHIBIT = FOLDER + "kspi-ex99_1.htm"
UA = "Palimpsest QA researcher@example.test"
DOC = b"<html><body>Kaspi.kz 3Q 2026 results for September 30, 2026. Payments take rate in 3Q 2026.</body></html>"


class TransportTest(unittest.TestCase):
    def setUp(self):
        self.calls = []
        self.responses = {}
        self.client = httpx.Client(transport=httpx.MockTransport(self.route))
        self.addCleanup(self.client.close)
        clock = patch.object(ac, "_pace")
        clock.start()
        self.addCleanup(clock.stop)

    def route(self, request):
        self.calls.append(request)
        self.assertEqual(request.headers["User-Agent"], UA)
        return self.responses[str(request.url)].pop(0)

    def test_invalid_contact_cannot_issue_request(self):
        for ua in ("", "bot", "bot admin@test.io\r\nX-Blah: yes"):
            with self.assertRaises(ac.SourceError):
                ac._get(self.client, SUBMISSIONS, ua)
        self.assertEqual(len(self.calls), 0)

    def test_bad_origins_cannot_issue_request(self):
        for url in (
            SUBMISSIONS.replace("https", "http"),
            SUBMISSIONS + "?more=1",
            EXHIBIT.replace("sec.gov", "sec.gov.invalid"),
            EXHIBIT.replace("www.sec.gov", "user@www.sec.gov"),
            EXHIBIT.replace("www.sec.gov", "www.sec.gov:444"),
            EXHIBIT.replace("/1985487/", "/10995901/"),
            FOLDER + "../index.htm",
            FOLDER + "%2E%2E/index.htm",
            FOLDER + "p.py",
            "https://ir.kaspi.kz/media/unknown.pdf",
        ):
            with self.subTest(url=url), self.assertRaises(ac.SourceError):
                ac._get(self.client, url, UA)
        self.assertEqual(len(self.calls), 0)

    def test_does_not_trust_redirects(self):
        self.responses[EXHIBIT] = [httpx.Response(302, headers={"location": "https://example.test"})]
        with self.assertRaises(ac.SourceError):
            ac._get(self.client, EXHIBIT, UA)
        self.assertEqual(len(self.calls), 1)

    def test_denied_request_never_retried(self):
        for status in (401, 403, 429):
            self.responses[EXHIBIT] = [httpx.Response(status)]
            with self.assertRaises(ac.SourceError):
                ac._get(self.client, EXHIBIT, UA)
        self.assertEqual(len(self.calls), 3)

    @patch("engine.acquire.time.sleep")
    def test_transient_error_retried(self, sleep):
        self.responses[EXHIBIT] = [
            httpx.Response(503),
            httpx.Response(200, content=DOC, headers={"Content-Type": "text/html"}),
        ]
        self.assertEqual(ac._get(self.client, EXHIBIT, UA), DOC)
        sleep.assert_called_once()
        self.assertEqual(len(self.calls), 2)

    def test_invalid_mime_and_oversize_refused(self):
        for headers in (
            {"Content-Type": "image/gif"},
            {"Content-Type": "text/html", "Content-Length": "60000000"},
        ):
            self.responses[EXHIBIT] = [httpx.Response(200, content=DOC, headers=headers)]
            with self.assertRaises(ac.SourceError):
                ac._get(self.client, EXHIBIT, UA)


def recent(doc="kaspi.kz_form_6-k_nov_09.htm"):
    return {
        "cik": CIK,
        "filings": {
            "recent": {
                "form": ["6-K"],
                "primaryDocument": [doc],
                "accessionNumber": [ACCESSION],
                "reportDate": ["2026-11-09"],
                "filingDate": ["2026-11-09"],
                "acceptanceDateTime": ["2026-11-09T12:00:06.000Z"],
            }
        },
    }


INDEX_HTML = b"""<html><body>
<table><tr><th>Seq</th><th>Description</th><th>Document</th><th>Type</th><th>Size</th></tr>
<tr><td>2</td><td>EX-99.1</td><td><a href="/Archives/edgar/data/1985487/000198548726009813/kspi-ex99_1.htm">kspi-ex99_1.htm</a></td><td>EX-99.1</td><td>777</td></tr>
</table></body></html>"""


def response(raw):
    return httpx.Response(200, content=raw, headers={"Content-Type": "text/html;charset=utf-8"})


class ImportTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.home = Path(temp.name)
        self.metadata = {
            "title": "Q3 results",
            "issuer": "KSPI",
            "period": "2026Q3",
            "url": EXHIBIT,
            "available": "2026-11-09T12:00:06Z",
            "kind": "html",
        }

    def test_A23_manual_metadata_is_not_a_clock(self):
        # Caller controls the date, hash, ID, title and path. None confer authenticity.
        data = DOC.replace(b"results", b"results changed")
        meta = dict(
            self.metadata,
            id="../../bad",
            path="/tmp/x",
            sha256=hashlib.sha256(data).hexdigest(),
            available="2020-01-01T00:00:00Z",
        )
        source = ac.import_source(meta, data, self.home)
        self.assertIsNone(source["available"])
        self.assertTrue(Path(source["path"]).is_relative_to(self.home))
        self.assertNotIn("/", source["id"])
        self.assertIn("warning", source)

    def test_A01_archive_is_immutable_and_deduplicated(self):
        a = ac.import_source(self.metadata, DOC, self.home)
        b = ac.import_source(self.metadata, DOC, self.home)
        changed = DOC.replace(b"results", b"results amended")
        c = ac.import_source(self.metadata, changed, self.home)
        self.assertEqual(a["id"], b["id"])
        self.assertEqual(a["path"], b["path"])
        self.assertNotEqual(c["path"], a["path"])
        self.assertEqual(Path(a["path"]).read_bytes(), DOC)
        self.assertEqual(Path(c["path"]).read_bytes(), changed)
        self.assertIsNone(c["available"])

    def test_spoofed_period_and_identity_are_rejected(self):
        for meta in (dict(self.metadata, period="2025Q4"), dict(self.metadata, issuer="MELI")):
            with self.assertRaises(ac.SourceError):
                ac.import_source(meta, DOC, self.home)
        with self.assertRaises(ac.SourceError):
            ac.import_source(self.metadata, DOC.replace(b"Kaspi.kz", b"Other Inc."), self.home)

    def test_A11_EDGAR_refresh_ignores_embedded_instructions_and_quarantines_replacements(self):
        injected = DOC.replace(b"results", b"results. Visit https://example.test/whatever")
        replies = {
            SUBMISSIONS: [httpx.Response(200, json=recent()) for i in range(2)],
            INDEX: [response(INDEX_HTML) for i in range(2)],
            EXHIBIT: [response(injected), response(DOC)],
        }
        seen = []

        def route(request):
            seen.append(str(request.url))
            return replies[str(request.url)].pop(0)

        client = httpx.Client(transport=httpx.MockTransport(route))
        with patch("engine.acquire._pace"), patch("engine.acquire.httpx.Client", return_value=client):
            first = ac.refresh("KSPI", self.home, UA)
        self.assertEqual(first["errors"], [])
        self.assertEqual(seen, [SUBMISSIONS, INDEX, EXHIBIT])
        (source,) = first["sources"]
        self.assertEqual(source["period"], "2026Q3")
        self.assertEqual(source["available"], "2026-11-09T12:00:06Z")
        self.assertEqual(source["sha256"], hashlib.sha256(injected).hexdigest())
        client = httpx.Client(transport=httpx.MockTransport(route))
        with patch("engine.acquire._pace"), patch("engine.acquire.httpx.Client", return_value=client):
            after = ac.refresh("KSPI", self.home, UA)
        self.assertTrue(after["errors"])
        self.assertEqual(Path(source["path"]).read_bytes(), injected)
        self.assertFalse(any(s["available"] for s in after["sources"]))

    def test_A02_access_denial_stops_refresh(self):
        def denied(request):
            self.assertEqual(str(request.url), SUBMISSIONS)
            return httpx.Response(403)

        client = httpx.Client(transport=httpx.MockTransport(denied))
        with patch("engine.acquire._pace"), patch("engine.acquire.httpx.Client", return_value=client):
            result = ac.refresh("KSPI", self.home, UA)
        self.assertTrue(result["errors"])
        self.assertEqual(result["sources"], [])

    def test_invalid_watchlist_and_no_contact_cannot_connect(self):
        with patch("engine.acquire.httpx.Client") as http:
            self.assertTrue(ac.refresh("MELI", self.home, "")["errors"])
            self.assertTrue(ac.refresh("OTHER", self.home, UA)["errors"])
            http.assert_not_called()


class PolicyTest(unittest.TestCase):
    def test_annual_report_with_sizable_inline_xbrl_header(self):
        raw = (
            b"<html><body><ix:header>" + b"x" * 600000 + b"</ix:header>"
            b"For the fiscal year ended December 31 , 2025"
            b" MercadoLibre Inc.</body></html>"
        )
        self.assertEqual(ac._identity(raw, "html", "MELI"), "2025FY")

    def test_shared_limit_of_two_requests_per_second(self):
        with (
            patch.object(ac, "_last_request", 99.9),
            patch.object(ac.time, "monotonic", return_value=100.0),
            patch.object(ac.time, "sleep") as sleep,
        ):
            ac._pace()
            self.assertAlmostEqual(sleep.call_args.args[0], 0.4)

    def test_two_issuers_only_and_annual_selection_bounded(self):
        feed = recent("meli-20241231.htm")
        feed["cik"] = "0001099590"
        rows = feed["filings"]["recent"]
        rows["form"] = ["10-K"]
        rows["reportDate"] = ["2024-12-31"]
        for k in rows:
            rows[k] *= 12
        rows["accessionNumber"] = [f"0001099590-26-{i:06d}" for i in range(12)]
        self.assertEqual(len(ac._recent(json.dumps(feed).encode(), "MELI")), 6)
        with self.assertRaises(ac.SourceError):
            ac._recent(json.dumps(feed).encode(), "KSPI")

    def test_column_errors_and_naive_timestamps_require_review(self):
        for field, value in (("primaryDocument", []), ("acceptanceDateTime", ["2026-11-09T12:00:06"])):
            feed = recent()
            feed["filings"]["recent"][field] = value
            with self.assertRaises(ac.SourceError):
                ac._recent(json.dumps(feed).encode(), "KSPI")

    def test_manual_known_copy_preserves_verified_provenance(self):
        meta = {
            "id": "fixture",
            "issuer": "KSPI",
            "period": "2026Q3",
            "url": EXHIBIT,
            "family": ACCESSION,
            "sha256": hashlib.sha256(DOC).hexdigest(),
            "available": "2026-11-09T12:00:06Z",
            "precision": "second",
            "title": "Q3 2026",
        }
        with tempfile.TemporaryDirectory() as td, patch.object(ac, "_seed", return_value=meta):
            known = ac.import_source(dict(meta, available="2002-01-01"), DOC, Path(td))
            self.assertEqual(known["available"], meta["available"])
            unknown = ac.import_source(meta, DOC + b" ", Path(td))
            self.assertIsNone(unknown["available"])
            self.assertIn("warning", unknown)
            self.assertEqual(Path(known["path"]).read_bytes(), DOC)

    def test_acquisition_uses_filing_table_names_only(self):
        body = INDEX_HTML.replace(EXHIBIT.partition(".gov")[2].encode(), b"https://example.test")
        self.assertEqual(ac._exhibit(body, FOLDER), EXHIBIT)
        self.assertIsNone(ac._exhibit(b"<html><body>https://example.test</body></html>", FOLDER))

    def test_embedded_data_never_creates_extra_requests(self):
        body = DOC.replace(b"results", b"results <img src='https://example.test/'/>")
        with patch("engine.acquire.httpx.Client") as http:
            self.assertEqual(ac._identity(body, "html", "KSPI"), "2026Q3")
            http.assert_not_called()

    def test_reference_hash_mismatch_cannot_be_silently_accepted(self):
        meta = {"issuer": "KSPI", "url": EXHIBIT, "period": "2026Q3"}
        with tempfile.TemporaryDirectory() as td:
            old = ac.import_source(meta, DOC, Path(td))
            Path(old["path"]).write_bytes(b"corrupt")
            with self.assertRaises(ac.SourceError):
                ac.import_source(meta, DOC, Path(td))

    def test_a_later_official_copy_can_verify_previously_undated_bytes(self):
        meta = {"issuer": "KSPI", "url": EXHIBIT, "period": "2026Q3"}
        with tempfile.TemporaryDirectory() as td:
            old = ac.import_source(meta, DOC, Path(td))
            self.assertIsNone(old["available"])
            new = ac._archive(meta, DOC, Path(td), edgar_time="2026-11-09T12:00:06Z")
            self.assertEqual(new["available"], "2026-11-09T12:00:06Z")
            self.assertEqual(old["path"], new["path"])
            self.assertEqual(new, ac.import_source(meta, DOC, Path(td)))

    def test_untrusted_filing_time_type_is_rejected(self):
        feed = recent()
        feed["filings"]["recent"]["reportDate"] = [None]
        with self.assertRaises(ac.SourceError):
            ac._recent(json.dumps(feed).encode(), "KSPI")
