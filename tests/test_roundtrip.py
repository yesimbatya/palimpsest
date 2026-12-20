"""Exercise the real API on archived HTML and simulated SEC index responses."""

import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from fastapi.testclient import TestClient
from engine import acquire
from engine.api import create, seed
from engine.compare import build, note, instant


class FullPath(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.home = Path(folder.name)
        self.app = create(self.home, ":memory:")
        self.addCleanup(self.app.state.db.close)
        self.client = TestClient(self.app, headers={"X-Palimpsest": "1"})

    @unittest.skipUnless(os.getenv("PALIMPSEST_ORIGINALS"), "optional originals")
    def test_two_jobs_one_original_then_one_missing_attachment(self):
        d = next(e for e in seed() if e["id"] == "K1")
        folder, filename = d["url"].rsplit("/", 1)
        feed = dict(
            cik=acquire.CIKS["KSPI"],
            filings={
                "recent": {
                    "form": ["6-K"],
                    "primaryDocument": ["f6-k.htm"],
                    "reportDate": ["2025-09-30"],
                    "accessionNumber": [d["accession"]],
                    "acceptanceDateTime": [d["available"]],
                }
            },
        )
        table = (
            f"<table><tr><td>1</td><td>Results</td><td><a>{filename}</a></td><td>EX-99.1</td></tr></table>"
        )
        pages = {
            acquire._submissions("KSPI"): json.dumps(feed).encode(),
            folder + "/" + d["accession"] + "-index.html": table.encode(),
            d["url"]: (Path(os.environ["PALIMPSEST_ORIGINALS"]) / "K1.htm").read_bytes(),
        }

        def get(client, url, *args):
            if url not in pages:
                raise acquire.SourceError("Attachment missing")
            return pages[url]

        def run(key):
            r = self.client.post("/v1/refresh", json={"issuers": ["KSPI"], "idempotency_key": key})
            return self.client.get("/v1/runs/" + r.json()["id"]).json()

        with (
            patch.dict(os.environ, SEC_USER_AGENT="Test owner@example.test"),
            patch.object(acquire, "_get", side_effect=get),
        ):
            for k in ["first-scan", "second-scan"]:
                status = run(k)
                self.assertEqual(status["state"], "complete", status)
                self.assertEqual(status["processed"], 1)
            self.assertEqual(len(self.app.state.db.all("raw")), 1)
            self.assertEqual(len(self.app.state.db.all("runs")), 2)
            del pages[d["url"]]
            self.assertEqual(run("third-scan")["state"], "partial")
            v = self.client.get("/v1/findings").json()
            self.assertEqual(v["coverage"]["refresh"]["KSPI"]["last_success"], status["completed"])
            self.assertIn(d["accession"], str(v["coverage"]["issues"]))
            self.assertEqual(v["coverage"]["observations"], 32)
            self.assertEqual(v["findings"][0]["original"]["value"], "109")

    def test_api_matches_removed_rows_at_every_boundary(self):
        from datetime import timedelta

        latest = self.client.get("/v1/findings").json()
        target = latest["findings"][0]
        res = self.client.post(
            "/v1/reviews",
            json=dict(
                finding_id=target["id"],
                version=target["version"],
                thesis="private theory",
                reason="future reason",
                disposition="weakens",
            ),
        )
        self.assertEqual(res.status_code, 201)
        self.client.get("/v1/findings")
        docs = seed()
        for d in docs:
            t = instant(d["available"])
            for moment in (t - timedelta(seconds=1), t):
                cutoff = moment.isoformat().replace("+00:00", "Z")
                expected = build([s for s in docs if instant(s["available"]) <= moment], cutoff)
                query = {"cutoff": cutoff}
                actual = self.client.get("/v1/findings", params=query).json()
                self.assertEqual(expected, actual)
                self.assertNotIn("future reason", str(actual))
                for f in expected["findings"]:
                    text = self.client.get("/v1/notes/" + f["id"], params=query).text
                    self.assertEqual(text, note(f, cutoff, expected["coverage"]))
