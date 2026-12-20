import unittest
from engine.compare import difference, build, instant, visible, note


def fact(n, p="2021Q1", unit="bp", step="1", metric="rate"):
    return dict(
        value=str(n),
        period=p,
        unit=unit,
        precision=step,
        metric=metric,
        issuer="AAA",
        raw=str(n),
        quote=f"value {n}",
        locator="p.1",
    )


def source(i, year, *facts):
    return dict(
        id=i,
        issuer="AAA",
        family=i,
        available=f"{year}-05-01T00:00:00Z",
        title=i,
        url="https://example.org/" + i,
        period=f"{year}Q1",
        facts=[dict(x, source_id=i) for x in facts],
    )


class Compare(unittest.TestCase):
    def test_guardrails(self):
        a = fact(100)
        for b in [fact(110, "2021H1"), fact(110, unit="USD m"), dict(a, issuer="B"), dict(a, metric="tpv")]:
            self.assertEqual(difference(a, b)["status"], "incompatible")
        self.assertFalse(difference(a, fact(102))["alert"])
        self.assertTrue(difference(a, fact(103))["alert"])
        self.assertEqual(difference(fact(100, step="10"), fact(104))["status"], "rounding")
        x = fact(10000, metric="tpv", unit="USD m")
        self.assertFalse(difference(x, dict(x, value="10099"))["alert"])
        self.assertTrue(difference(x, dict(x, value="10100"))["alert"])
        self.assertIsNone(difference(dict(x, value="0"), x)["relative"])
        self.assertTrue(
            difference(x, dict(x, definition="recast to exclude peer-to-peer transactions"))["alert"]
        )

    def test_cutoff(self):
        a = source("a", 2021, fact(210))
        b = source("b", 2022, fact(205), fact(201, "2022Q1"))
        self.assertEqual(build([a, b], "2022-04-30T23:59:59Z"), build([a], "2022-04-30T23:59:59Z"))
        self.assertFalse(visible(dict(a, available=None), "2025-01-01T00:00:00Z"))
        self.assertTrue(visible(a, a["available"]))
        with self.assertRaises(ValueError):
            instant("2026-01-01")
        findings = build([a, b], b["available"])["findings"]
        self.assertEqual(len(findings), 1)
        f = findings[0]
        self.assertEqual((f["mixed"], f["consistent"]), ("-9", "-4"))
        self.assertIn("https://example.org/a", note(f))
        self.assertNotIn("secret", note(dict(f, review={"reason": "secret"})))

    def test_no_duplicate(self):
        a = source("a", 2021, fact(110))
        self.assertEqual(build([a, a], a["available"])["findings"], [])

    def test_reopen_and_private(self):
        a = source("a", 2021, fact(210))
        b = source("b", 2022, fact(205), fact(201, "2022Q1"))
        f = build([a, b], b["available"])["findings"][0]
        review = dict(
            finding_id=f["id"], version=f["version"], created_at="2022-06-01T00:00:00Z", reason="private"
        )
        b2 = dict(source("newer", 2023, fact(203), fact(202, "2022Q1")), family="second-update")
        latest = build([a, b, b2], b2["available"], reviews=[review])["findings"][0]
        self.assertTrue(latest["reopened"])
        self.assertNotIn("private", note(latest))

    def test_empty_metric(self):
        a = source("a", 2021, fact(210))
        b = source("b", 2022)
        self.assertEqual(len(build([a, b], b["available"])["coverage"]["issues"]), 1)

    def test_day_boundary(self):
        d = dict(available="2024-04-10", precision="day", timezone="Asia/Hong_Kong")
        self.assertFalse(visible(d, "2024-04-10T15:59:59Z"))
        self.assertTrue(visible(d, "2024-04-10T16:00:00Z"))

    def test_partial_measure_is_a_coverage_issue(self):
        from engine.api import seed

        a, b = [d for d in seed() if d["id"] in {"K1", "K3"}]
        b["facts"] = [x for x in b["facts"] if x["metric"] == "rate"]
        issues = build([a, b], b["available"])["coverage"]["issues"]
        self.assertTrue(any(t["id"] == "K3" and "volume" in t["reason"] for t in issues))

    def test_unverified_scope_cannot_support_growth(self):
        a = source("a", 2021, dict(fact(100), scope="Unknown"))
        b = source("b", 2022, dict(fact(110), scope="Unknown"), dict(fact(120, "2022Q1"), scope="Unknown"))
        report = build([a, b], b["available"])
        self.assertFalse(report["findings"])
        self.assertIn("scope", str(report["coverage"]["issues"]))
