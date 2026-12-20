"""Synthetic scoring arithmetic only. Never uses frozen pilot data."""
import unittest
from evaluate import fraction, classify, grounded, summarize, project

class EvaluatorTests(unittest.TestCase):
    def test_empty_ratio(self):
        self.assertIsNone(fraction(0, 0)["estimate"])
        self.assertIsNone(fraction(0, 0)["wilson95"])

    def test_wilson_perfect(self):
        result = fraction(5, 5)
        self.assertAlmostEqual(result["wilson95"][0], .565518, places=5)
        self.assertEqual(result["wilson95"][1], 1)

    def test_missing_positive(self):
        result = classify(True, "abstain")
        self.assertEqual((result["fn"], result["abstained"]), (1, 1))

    def test_abstention_is_not_true_negative(self):
        self.assertEqual(classify(False, "abstain")["tn"], 0)

    def test_wrong_alert_class(self):
        result = classify(True, "changed")
        self.assertEqual((result["fn"], result["fp"]), (1, 1))

    def test_citation(self):
        src = dict(id="example", issuer="MELI", text="row $ 1,234 | 1,005", locator="table")
        fact = dict(source_id="example", issuer="MELI", quote="$ 1,234 | 1,005",
                    locator="table / column", raw="1,234", value="1234", unit="USD m")
        self.assertTrue(grounded(src, fact))
        for field, wrong in [("value", "123"), ("locator", ""), ("quote", "incorrect"),
                             ("source_id", "other"), ("definition", "unsupported")]:
            self.assertFalse(grounded(src, dict(fact, **{field: wrong})))

    def test_explicit_notice_only(self):
        a = dict(issuer="ABC", period="2021Q1", id="a", text="original", family="a")
        b = dict(issuer="ABC", period="2022Q1", id="b", text="was recast", family="b")
        plan = project([a,b], {"a":[], "b":[]}, latest=True)
        self.assertEqual(plan[0]["prediction"], "definition")
        self.assertIsNone(plan[0]["left_fact"])
        self.assertEqual(project([a,b], {"a":[], "b":[]}, latest=False)[0]["prediction"], "abstain")
