"""Replay, dimensional consistency, and version-specific exports."""
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch

from fastapi.testclient import TestClient

from engine.api import create, seed
from engine.compare import build, note


def get_record(docs, key):
    return next(d for d in docs if d["id"] == key)


def kaspi_q3(view):
    return next(f for f in view["findings"] if f["issuer"] == "KSPI"
                and f["period"] == "2025Q3" and f["metric"] == "rate")


class ProjectionTests(TestCase):
    def test_A14_day_precision_is_applied_to_full_projection(self):
        docs = seed()
        chart = get_record(docs, "K4")
        chart.update(available="2026-11-09", precision="day", timezone="Asia/Hong_Kong")
        before = build(docs, "2026-11-09T15:59:59Z")
        self.assertNotIn("K4", [d["id"] for d in before["documents"]])
        self.assertEqual(len(kaspi_q3(before)["bridge"]), 1)
        boundary = "2026-11-09T16:00:00Z"
        after = build(docs, boundary)
        self.assertEqual(get_record(after["documents"], "K4")["available"], boundary)
        self.assertEqual(kaspi_q3(after)["available"], boundary)
        self.assertEqual(len(kaspi_q3(after)["bridge"]), 2)
        self.assertEqual(chart["available"], "2026-11-09")  # immutable input
        self.assertEqual(after, build(docs, boundary))
        self.assertIn("126.69", note(kaspi_q3(after)))

    def test_A14_unverified_day_timezone_is_ineligible(self):
        docs = seed()
        chart = get_record(docs, "K4")
        chart.update(available="2026-11-09", precision="day", timezone="Unavailable/Location")
        after = build(docs, "2026-11-11T00:00:00Z")
        self.assertNotIn("K4", [d["id"] for d in after["documents"]])

    def test_A09_cross_segment_volume_does_not_support_fee_bridge(self):
        for field, value in (
            ("segment", "Other"),
            ("duration", "Nine months"),
            ("scope", "Unrelated payments"),
            ("unit", "USD m"),
            ("currency", "USD"),
        ):
            with self.subTest(field=field):
                docs = seed()
                chart = get_record(docs, "K4")
                prior = next(f for f in chart["facts"] if f["period"] == "2025Q3")
                prior[field] = value
                view = build(docs, "2026-11-11T00:00:00Z")
                f = kaspi_q3(view)
                self.assertEqual([v["estimate"] for v in f["bridge"]], ["126.44"])
                self.assertNotIn("126.69", note(f))
                self.assertTrue(any("fee" in i["reason"] for i in view["coverage"]["issues"]))

    def test_A09_definition_change_still_reports_zero_denominator(self):
        for key, field in [("M1", "mixed"), ("M2", "consistent")]:
            with self.subTest(key=key):
                docs = seed()
                prior = next(f for f in get_record(docs, key)["facts"] if f["period"] == "2023FY")
                prior.update(value="0", raw="0")
                view = build(docs, "2026-11-11T00:00:00Z")
                f = next(x for x in view["findings"] if x["period"] == "2023FY")
                self.assertEqual(f["cause"], "issuer_confirmed")
                self.assertIsNone(f[field])
                self.assertTrue(any(
                    i["id"] == key and "Zero baseline" in i["reason"] for i in view["coverage"]["issues"]
                ))

    def test_A04_annual_change_is_separate_from_historical_revision(self):
        docs = seed()
        cutoff = "2026-11-09T12:00:06Z"
        f = kaspi_q3(build(docs, cutoff))
        self.assertEqual(f["cause"], "unresolved")
        explanation = "Kaspi attributes the two-basis-point annual decline to product mix."
        text = note(f)
        self.assertIn(explanation, text)
        self.assertIn("does not reconcile the separate six-basis-point revision", text)
        self.assertIn("p. 16](" + get_record(docs, "K3")["url"] + ")", text)
        get_record(docs, "K3")["sha256"] = "f" * 64
        self.assertNotIn(explanation, note(kaspi_q3(build(docs, cutoff))))
        for other in build(seed(), cutoff)["findings"]:
            if other["id"] != f["id"]:
                self.assertNotIn(explanation, note(other))


class ReviewTests(TestCase):
    def setUp(self):
        clock = patch("engine.api.now", return_value="2026-12-01T00:00:00Z")
        clock.start()
        self.addCleanup(clock.stop)
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        app = create(tmp.name, ":memory:")
        self.addCleanup(app.state.db.close)
        self.client = TestClient(app, headers={"X-Palimpsest": "1"}, raise_server_exceptions=False)
        self.addCleanup(self.client.close)
        self.detail = "/v1/findings"
        self.f = kaspi_q3(self.client.get(self.detail).json())
        self.url = "/v1/notes/" + self.f["id"]

    def save(self, at, label, previous_id=None):
        with patch("engine.api.now", return_value=at):
            r = self.client.post("/v1/reviews", json=dict(
                finding_id=self.f["id"], version=self.f["version"],
                disposition="inconclusive", thesis="Private " + label, reason=label,
                previous_id=previous_id,
            ))
        self.assertEqual(r.status_code, 201, r.text)
        return r.json()["id"]

    def test_A14_invalid_offset_never_returns_latest_or_internal_error(self):
        for value in ["0001-01-01T00:00:00+01:00", "2026-11-09T12:00:06+00:80",
                      "2026-11-09T12:00:06+01:00:75"]:
            with self.subTest(value=value):
                r = self.client.get(self.detail, params={"cutoff": value})
                self.assertEqual(r.status_code, 422)
        result = self.client.get(self.detail, params={"cutoff": "2026-11-09T20:00:06+08:00"})
        self.assertEqual(result.status_code, 200)
        self.assertEqual(kaspi_q3(result.json())["consistent"], "-2")

    def test_A13_no_future_review_in_list_detail_or_even_private_export(self):
        first = "2026-11-10T00:00:00Z"
        before = "2026-11-09T23:59:59Z"
        second = "2026-11-12T00:00:00Z"
        latest = "2026-12-01T00:00:00Z"
        first_id = self.save(first, "earlier")
        new_id = self.save(second, "later", first_id)
        with patch("engine.api.now", return_value=latest):
            for cutoff, expected in ((before, 0), (first, 1), (second, 2)):
                with self.subTest(cutoff=cutoff):
                    args = {"cutoff": cutoff}
                    visible = kaspi_q3(self.client.get(self.detail, params=args).json())
                    direct = self.client.get(self.detail + "/" + self.f["id"], params=args).json()
                    self.assertEqual(visible, direct)
                    self.assertEqual(visible["review_count"], expected)
                    self.assertEqual((visible["review"] or {}).get("id"), (None, first_id, new_id)[expected])
                    public = self.client.get(self.url, params=args)
                    self.assertEqual(public.status_code, 200)
                    self.assertNotIn("Private ", public.text)
                    private = self.client.get(self.url, params={**args, "include_private": True})
                    self.assertEqual(private.status_code, 200)
                    self.assertEqual("Private earlier" in private.text, expected == 1)
                    self.assertEqual("Private later" in private.text, expected == 2)

    def test_A16_pinned_export_rejects_stale_evidence_or_assessment(self):
        original = self.save("2026-11-10T00:00:00Z", "first review")
        args = dict(version=self.f["version"], review_id=original, include_private=True)
        old = self.client.get(self.url, params=args)
        self.assertEqual(old.status_code, 200)
        self.assertIn("Private first review", old.text)
        updated = self.save("2026-11-12T00:00:00Z", "new review", original)
        for params in [args, dict(version="stale"), dict(version="")]:
            stale = self.client.get(self.url, params=params)
            self.assertEqual(stale.status_code, 409)
            self.assertNotIn("Private ", stale.text)
        current = self.client.get(self.url, params={**args, "review_id": updated})
        self.assertEqual(current.status_code, 200)
        self.assertIn("Private new review", current.text)
        self.assertNotIn("Private ", self.client.get(self.url, params={"version": self.f["version"]}).text)
