"""Recovery drills in private, disposable SQLite workspaces."""
from concurrent.futures import ThreadPoolExecutor
import contextlib
import hashlib
import io
import json
import os
from pathlib import Path
import sqlite3
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

from fastapi.testclient import TestClient

from engine.api import create
from engine import recovery


class JournalRecovery(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        self.home = self.root / "live"
        self.dest = self.root / "restored"
        self.file = self.root / "sample.pal"
        self.db = self.home / "journal.sqlite"
        self.enterContext(patch.dict(os.environ, DATABASE_URL=""))
        self.app = create(self.home)
        self.addCleanup(self.app.state.db.close)
        self.client = self.enterContext(TestClient(self.app, headers={"X-Palimpsest": "1"}))
        self.finding = self.client.get("/v1/findings").json()["findings"][0]
        self.target = {"finding_id": self.finding["id"], "version": self.finding["version"]}
        self.private = "synthetic Δ private review"
        self.review = dict(**self.target, thesis=self.private, reason="test", disposition="inconclusive")

    def write(self, previous=None):
        res = self.client.post("/v1/reviews", json=dict(self.review, previous_id=previous))
        self.assertEqual(res.status_code, 201)
        return res.json()["id"]

    def cli(self, *args):
        out = io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(out):
            code = recovery.main(list(map(str, args)))
        self.assertNotIn(self.private, out.getvalue())
        self.assertNotIn(str(self.root), out.getvalue())
        self.assertNotIn("Traceback", out.getvalue())
        return code, out.getvalue()

    def test_B1_B3_wal_full_history_with_api_and_stale_writer(self):
        with contextlib.closing(sqlite3.connect(self.db)) as keeper:
            keeper.execute("SELECT COUNT(*) FROM palimpsest_v1").fetchone()
            first = self.write()
            last = self.write(first)
            for mode, status in [("recorded", "validated"), ("offline", "unavailable")]:
                response = self.client.post("/v1/investigations", json=dict(**self.target, mode=mode))
                self.assertEqual(response.json()["status"], status)
            with patch("engine.api.acquire.refresh", return_value={"sources": [], "errors": ["offline"]}):
                self.client.post("/v1/refresh", json={"issuers": ["KSPI"], "idempotency_key": "fixture"})
            self.assertGreater(Path(str(self.db) + "-wal").stat().st_size, 0)
            receipt = recovery.backup(self.home, self.file)
            self.assertEqual(receipt["reviews"], 2)
            self.assertEqual(receipt["investigations"], 2)
            self.assertEqual(receipt, recovery.verify(self.file, against_home=self.home))
        with patch("engine.investigate._infer", side_effect=AssertionError("model invoked")):
            self.assertEqual(receipt, recovery.restore(self.file, self.dest, expected=receipt["sha256"]))
        self.assertEqual(receipt, recovery.verify(self.file, against_home=self.dest))
        self.assertEqual(self.file.stat().st_mode & 0o777, 0o600)
        self.assertEqual(self.dest.stat().st_mode & 0o777, 0o700)
        self.assertEqual((self.dest / "journal.sqlite").stat().st_mode & 0o777, 0o600)
        recovered = create(self.dest)
        self.addCleanup(recovered.state.db.close)
        for kind in ("sources", "review", "jobs", "runs", "analyses"):
            self.assertEqual(self.app.state.db.all(kind), recovered.state.db.all(kind))
        with TestClient(recovered, headers={"X-Palimpsest": "1"}) as user:
            view = user.get("/v1/findings").json()["findings"][0]
            self.assertEqual((view["review_count"], view["review"]["id"]), (2, last))
            self.assertNotIn(self.private, user.get("/v1/notes/" + view["id"]).text)
            self.assertEqual(user.post("/v1/reviews", json=dict(self.review, previous_id=first)).status_code, 409)
            self.assertEqual(user.post("/v1/reviews", json=dict(self.review, previous_id=last)).status_code, 201)

    def test_B2_stale_workspace_wrong_receipt(self):
        receipt = recovery.backup(self.home, self.file)
        self.write()
        self.assertNotEqual(self.cli("verify", self.file, "--against-home", self.home)[0], 0)
        self.assertEqual(receipt, recovery.verify(self.file))
        self.assertNotEqual(self.cli("restore", self.file, self.dest, "--expect", "0" * 64)[0], 0)
        self.assertFalse(self.dest.exists())

    def test_B2_damaged_and_unsupported(self):
        self.write()
        receipt = recovery.backup(self.home, self.file)
        data = self.file.read_bytes()
        env = json.loads(data)
        env["format"] = "unknown"
        self.assertIn(self.private.encode(), data)
        for raw in (b"", data[:-23], data.replace(b"synthetic", b"synthetix"),
                    b"\xff", b"[]", json.dumps(env).encode()):
            self.file.write_bytes(raw)
            self.assertNotEqual(self.cli("verify", self.file)[0], 0)
            self.assertNotEqual(self.cli("restore", self.file, self.dest, "--expect", receipt["sha256"])[0], 0)
            self.assertFalse(self.dest.exists())

    def test_B4_semantic_corruption_with_recomputed_checksum(self):
        self.write(self.write())
        self.client.post("/v1/investigations", json=dict(self.target, mode="recorded"))
        recovery.backup(self.home, self.file)
        data = self.file.read_bytes()
        for kind, mutate in [
            ("review", lambda r: r.update(previous_id=None)),
            ("review", lambda r: r.update(private=False)),
            ("review", lambda r: r.update(version="0" * 20)),
            ("analyses", lambda r: r["target"].update(finding_id="unknown")),
            ("analyses", lambda r: r["result"]["spans"][0].update(quote="unrelated")),
            ("analyses", lambda r: r["result"].update(evidence_sha256="0" * 64)),
            ("sources", lambda r: r["facts"][0].update(quote="other source")),
            ("sources", lambda r: r["facts"][0].update(value="25")),
        ]:
            with self.subTest(kind=kind):
                env = json.loads(data)
                row = next(r for r in reversed(env["rows"]) if r[1] == kind)
                body = json.loads(row[3])
                mutate(body)
                row[3] = json.dumps(body, ensure_ascii=False, separators=(",", ":"))
                encoded = json.dumps(env["rows"], ensure_ascii=False, separators=(",", ":")).encode()
                env["sha256"] = hashlib.sha256(encoded).hexdigest()
                self.file.write_text(json.dumps(env, ensure_ascii=False, separators=(",", ":")))
                self.assertNotEqual(self.cli("restore", self.file, self.dest, "--expect", env["sha256"])[0], 0)
                self.assertFalse(self.dest.exists())

    def test_B1_missing_invalid_schema_and_unfinished_job(self):
        absent = self.root / "absent"
        self.assertNotEqual(self.cli("backup", self.file, "--home", absent)[0], 0)
        self.assertFalse(absent.exists())
        with contextlib.closing(sqlite3.connect(self.db)) as conn:
            conn.execute("CREATE TABLE future_v2(a)")
            self.assertNotEqual(self.cli("backup", self.file, "--home", self.home)[0], 0)
            conn.execute("DROP TABLE future_v2")
        self.app.state.db.put("jobs", "pending", {"id": "pending", "issuers": ["KSPI"], "state": "queued"})
        self.assertNotEqual(self.cli("backup", self.file, "--home", self.home)[0], 0)
        self.assertFalse(self.file.exists())

    def test_B5_no_replacement_or_symlink(self):
        receipt = recovery.backup(self.home, self.file)
        original = self.file.read_bytes()
        self.write()
        self.assertNotEqual(self.cli("backup", self.file, "--home", self.home)[0], 0)
        self.assertEqual(original, self.file.read_bytes())
        symlink = self.root / "pointer"
        symlink.symlink_to(self.file)
        self.assertNotEqual(self.cli("verify", symlink)[0], 0)
        self.assertNotEqual(self.cli("backup", symlink, "--home", self.home)[0], 0)
        self.dest.mkdir()
        for path in (self.dest, self.home, symlink):
            self.assertNotEqual(self.cli("restore", self.file, path, "--expect", receipt["sha256"])[0], 0)
        self.assertEqual(list(self.dest.iterdir()), [])
        self.assertEqual(len(self.app.state.db.all("review")), 1)

    def test_B5_interrupted_publication(self):
        with patch("engine.recovery.os.link", side_effect=OSError(self.private)):
            self.assertNotEqual(self.cli("backup", self.file, "--home", self.home)[0], 0)
            self.assertEqual(list(self.root.iterdir()), [self.home])
        receipt = recovery.backup(self.home, self.file)
        with patch("engine.recovery.os.link", side_effect=OSError(self.private)):
            self.assertNotEqual(self.cli("restore", self.file, self.dest, "--expect", receipt["sha256"])[0], 0)
            self.assertFalse(self.dest.exists())
        self.assertEqual(set(self.root.iterdir()), {self.home, self.file})

    def test_B6_cli_process_and_no_private_output(self):
        self.write()
        result = subprocess.run(
            [sys.executable, "-m", "engine.recovery", "backup", self.file],
            env=dict(os.environ, PAL_HOME=str(self.home)), capture_output=True, text=True, check=True
        )
        self.assertNotIn(self.private, result.stdout + result.stderr)
        receipt = json.loads(result.stdout)
        self.assertEqual(receipt["reviews"], 1)
        self.assertEqual(self.cli("verify", self.file, "--expect", receipt["sha256"])[0], 0)
        with patch.dict(os.environ, DATABASE_URL="postgresql://" + self.private):
            self.assertNotEqual(self.cli("backup", self.root / "other.pal", "--home", self.home)[0], 0)
            self.assertNotEqual(self.cli("verify", self.file)[0], 0)
            self.assertNotEqual(self.cli("restore", self.file, self.dest, "--expect", receipt["sha256"])[0], 0)
        self.assertFalse(self.dest.exists())

    def test_B5_concurrent_publication_has_only_one_winner(self):
        def race(operation):
            def attempt(_):
                try:
                    return operation()
                except FileExistsError:
                    return None

            with ThreadPoolExecutor(max_workers=2) as pool:
                results = list(pool.map(attempt, (0, 1)))
            self.assertEqual(results.count(None), 1)
            return next(r for r in results if r)

        self.write()
        receipt = race(lambda: recovery.backup(self.home, self.file))
        winner = race(lambda: recovery.restore(self.file, self.dest, expected=receipt["sha256"]))
        self.assertEqual(receipt, winner)
        self.assertEqual(receipt, recovery.verify(self.file, against_home=self.dest))

    @unittest.skipUnless(os.getenv("PALIMPSEST_ORIGINALS"), "optional archives")
    def test_B1_B3_imported_records_recover_without_following_archive_paths(self):
        from manage import load_files
        from engine.store import Store

        origin = self.root / "from_raw"
        db = Store(origin / "journal.sqlite")
        try:
            imported = load_files(db, Path(os.environ["PALIMPSEST_ORIGINALS"]), origin)
        finally:
            db.close()
        self.assertEqual(imported, {"documents": 10, "observations": 32, "errors": []})
        receipt = recovery.backup(origin, self.file)
        (origin / "archive").rename(self.root / "detached")
        recovery.restore(self.file, self.dest, expected=receipt["sha256"])
        app = create(self.dest)
        self.addCleanup(app.state.db.close)
        with TestClient(app) as user:
            self.assertEqual(len(user.get("/v1/findings").json()["findings"]), 5)
        self.assertEqual(len(app.state.db.all("raw")), 10)
        self.assertFalse((self.dest / "archive").exists())
        self.assertEqual(receipt, recovery.verify(self.file, against_home=self.dest))

    def test_B6_parser_never_echoes_an_unknown_argument(self):
        out = io.StringIO()
        with contextlib.redirect_stderr(out), self.assertRaises(SystemExit) as stop:
            recovery.main(["verify", str(self.file), self.private])
        self.assertEqual(stop.exception.code, 2)
        self.assertNotIn(self.private, out.getvalue())
