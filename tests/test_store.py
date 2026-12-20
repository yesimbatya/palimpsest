"""Storage contract. Set PALIMPSEST_TEST_POSTGRES to run against a disposable database too."""
import os
import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from uuid import uuid4

from engine.store import Store


class StorageContract:
    def setUp(self):
        self.namespace = uuid4().hex
        self.store = Store(self.dsn)
        self.addCleanup(self.store.close)

    def test_append_only_and_round_trip(self):
        key = self.namespace
        original = {"id": key, "issuer": "KSPI", "facts": [{"value": "1.090", "unit": "%"}],
                    "quote": "₸ and 'quoted' evidence", "private": False}
        self.assertIsNone(self.store.get("sources", key))
        self.assertTrue(self.store.put("sources", key, original))
        self.assertFalse(self.store.put("sources", key, dict(original, quote="changed")))
        self.assertTrue(self.store.put("runs", key, {"state": "done"}))
        other = Store(self.dsn)
        self.addCleanup(other.close)
        source = other.get("sources", key)
        self.assertEqual(original, source)
        source["facts"].clear()
        self.assertEqual(original, self.store.get("sources", key))
        self.assertEqual({"state": "done"}, other.get("runs", key))

    def test_history_and_lookup_are_parameterized(self):
        kind = self.namespace + "'); DROP TABLE records; --"
        for key in ["z", "a", "x"]:
            self.assertTrue(self.store.put(kind, key, {"id": key}))
        self.assertEqual(["z", "a", "x"], [x["id"] for x in self.store.all(kind)])
        self.assertEqual([], self.store.all(kind + "x"))
        self.assertIsNone(self.store.get(kind, "x' OR 1=1 --"))

    def test_idempotency_under_contention(self):
        key = self.namespace
        with ThreadPoolExecutor(max_workers=6) as worker:
            writes = list(worker.map(lambda n: self.store.put("jobs", key, {"n": n}), range(24)))
        self.assertEqual(1, sum(writes))
        self.assertEqual({"n": writes.index(True)}, self.store.get("jobs", key))

    def review(self, suffix, finding=""):
        return {"id": self.namespace + suffix, "finding_id": self.namespace + finding,
                "created_at": "2026-12-16T08:00:00Z", "reason": "reviewed"}

    def test_stale_review_does_not_replace_or_insert(self):
        a, b, c, d = self.review("a"), self.review("b"), self.review("c"), self.review("d", "other")
        self.assertFalse(self.store.append_review(a, "missing"))
        self.assertTrue(self.store.append_review(a, None))
        self.assertFalse(self.store.append_review(b, None))
        self.assertFalse(self.store.append_review(d, a["id"]))
        self.assertTrue(self.store.append_review(d, None))
        self.assertTrue(self.store.append_review(b, a["id"]))
        self.assertFalse(self.store.append_review(c, a["id"]))
        self.assertIsNone(self.store.get("review", c["id"]))
        self.assertTrue(self.store.append_review(c, b["id"]))
        self.assertEqual([a, b, c], [r for r in self.store.all("review")
                                    if r["finding_id"] == self.namespace])

    def test_concurrent_reviews_have_only_one_winner_per_revision(self):
        other = Store(self.dsn)
        self.addCleanup(other.close)
        previous = None
        with ThreadPoolExecutor(max_workers=6) as worker:
            for revision in range(2):
                candidates = [self.review(f"{revision}-{i}") for i in range(12)]
                pending = [worker.submit((self.store if i % 2 else other).append_review, row, previous)
                           for i, row in enumerate(candidates)]
                results = [future.result() for future in pending]
                self.assertEqual(1, sum(results))
                previous = candidates[results.index(True)]["id"]
        self.assertEqual(2, len([r for r in other.all("review")
                                if r["finding_id"] == self.namespace]))

    def test_invalid_writes_remain_invisible(self):
        with self.assertRaises(ValueError):
            self.store.put("data", self.namespace, {"value": float("nan")})
        with self.assertRaises(ValueError):
            self.store.append_review({"id": self.namespace}, None)
        self.assertIsNone(self.store.get("data", self.namespace))


class SQLite(StorageContract, unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.dsn = str(Path(folder.name) / "nested" / "test.db")
        super().setUp()

    def test_memory_store_is_shared_across_worker_threads(self):
        store = Store(":memory:")
        self.addCleanup(store.close)
        with ThreadPoolExecutor(max_workers=2) as worker:
            self.assertTrue(worker.submit(store.put, "sources", "K1", {"id": "K1"}).result())
        self.assertEqual({"id": "K1"}, store.get("sources", "K1"))


if os.environ.get("PALIMPSEST_TEST_POSTGRES"):
    class Postgres(StorageContract, unittest.TestCase):
        dsn = os.environ["PALIMPSEST_TEST_POSTGRES"]
