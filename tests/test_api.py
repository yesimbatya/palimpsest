from fastapi.testclient import TestClient
from engine.api import create
from engine.compare import build
from tempfile import TemporaryDirectory
from unittest import TestCase
from pathlib import Path
import json
from unittest.mock import patch


class API(TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.app = create(Path(tmp.name), ":memory:")
        self.client = TestClient(self.app, headers={"X-Palimpsest": "1"})
        self.data = self.client.get("/v1/findings").json()
        self.k = self.data["findings"][0]
        self.area = "/v1/findings/" + self.k["id"]

    def test_cases(self):
        self.assertEqual(self.k["consistent"], "-2")
        self.assertEqual(self.k["mixed"], "-8")
        self.assertEqual([x["estimate"] for x in self.k["bridge"]], ["126.44", "126.69"])
        self.assertEqual(self.k["cause"], "unresolved")
        m = next(x for x in self.data["findings"] if x["period"] == "2023FY")
        self.assertEqual((m["mixed"], m["consistent"], m["cause"]), ("7.57", "34.02", "issuer_confirmed"))

    def test_time(self):
        when = "2026-11-09T12:00:05Z"
        path = "?cutoff=" + when
        earlier = self.client.get("/v1/findings" + path).json()
        for p in [self.area, "/v1/notes/" + self.k["id"], "/v1/passages/" + self.k["later"]["id"]]:
            self.assertEqual(self.client.get(p + path).status_code, 404)
        docs = self.app.state.db.all("sources")
        truncated = [d for d in docs if d["available"] <= when]
        self.assertEqual(build(truncated, when), earlier)
        self.assertNotIn(self.k["later"]["url"], json.dumps(earlier))
        at = self.client.get(self.area + "?cutoff=2026-11-09T12:00:06Z").json()
        self.assertEqual(len(at["bridge"]), 1)
        self.assertEqual(self.client.get("/v1/findings?cutoff=2026-01-01").status_code, 422)

    def test_reviews(self):
        data = dict(
            finding_id=self.k["id"],
            version=self.k["version"],
            disposition="inconclusive",
            reason="Secret XYZ",
            thesis="Pricing power",
        )
        r = self.client.post("/v1/reviews", json=data)
        self.assertEqual(r.status_code, 201, r.text)
        self.assertEqual(self.client.post("/v1/reviews", json=data).status_code, 409)
        url = "/v1/notes/" + self.k["id"]
        self.assertNotIn("Secret XYZ", self.client.get(url).text)
        self.assertIn("Secret XYZ", self.client.get(url + "?include_private=true").text)
        self.assertNotIn("Secret XYZ", self.client.get(self.area + "?cutoff=2026-11-11T00:00:00Z").text)
        self.assertEqual(
            self.client.post("/v1/reviews?cutoff=2026-11-11T00:00:00Z", json=data).status_code, 409
        )

    def test_refresh(self):
        payload = {"issuers": ["KSPI"], "idempotency_key": "refresh-123"}
        with patch(
            "engine.api.acquire.refresh", return_value={"sources": [], "errors": ["Offline"]}
        ) as fetch:
            for _ in range(2):
                run = self.client.post("/v1/refresh", json=payload).json()
            self.assertEqual(fetch.call_count, 1)
            self.assertEqual(self.client.get("/v1/runs/" + run["id"]).json()["state"], "partial")
            self.assertTrue(self.client.get("/v1/findings").json()["coverage"]["issues"])

    def test_local(self):
        self.assertEqual(
            self.client.post("/v1/refresh", headers={"Origin": "https://example.com"}, json={}).status_code,
            403,
        )
        self.assertEqual(self.client.get("/v1/findings", headers={"Host": "example.org"}).status_code, 400)
        self.assertEqual(
            self.client.post(
                "/v1/investigations",
                json=dict(finding_id=self.k["id"], version=self.k["version"], mode="offline"),
            ).json()["status"],
            "unavailable",
        )

    def test_fail_closed_requested_replay(self):
        paths = ["?cutoff=", "?mode=historical", "?cutoff=2024-01-01T00:00:00Z&cutoff=", "?mode=late"]
        for tail in paths:
            self.assertEqual(self.client.get("/v1/findings" + tail).status_code, 422)
        frozen = "?mode=historical&cutoff=2025-02-21T21:07:16Z"
        self.assertEqual(self.client.get("/v1/findings" + frozen).json()["coverage"]["documents"], 2)
        self.assertEqual(self.client.get("/v1/runs/abc" + frozen).status_code, 404)
        self.assertEqual(self.client.post("/v1/investigations?mode=historical", json={}).status_code, 409)

    def test_separate_issuer_status_and_duplicates(self):
        with patch(
            "engine.api.acquire.refresh",
            side_effect=lambda i, *args: {
                "errors": [] if i == "MELI" else ["Missing attachment K9"],
                "sources": [],
            },
        ):
            for key in ["first-request", "second-request"]:
                r = self.client.post(
                    "/v1/refresh", json={"issuers": ["KSPI", "MELI"], "idempotency_key": key}
                ).json()
                job = self.client.get("/v1/runs/" + r["id"]).json()
                self.assertEqual(job["state"], "partial")
        self.assertEqual(len(self.app.state.db.all("runs")), 2)
        self.assertEqual(len(self.app.state.db.all("sources")), 10)
        data = self.client.get("/v1/findings").json()
        self.assertTrue(data["coverage"]["refresh"]["MELI"]["last_success"])
        self.assertIsNone(data["coverage"]["refresh"]["KSPI"]["last_success"])
        self.assertFalse(self.client.get("/v1/findings?issuer=MELI").json()["coverage"]["issues"])
        self.assertIn("Missing attachment K9", str(data["coverage"]["issues"]))
