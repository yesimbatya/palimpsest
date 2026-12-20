"""Simulated SEC responses only. No sockets or credentials needed."""
from contextlib import redirect_stderr, redirect_stdout
import importlib.util
from io import StringIO
import os
import json
import shutil
import subprocess
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import httpx

SPEC = importlib.util.spec_from_file_location("fetch_facts", Path(__file__).resolve().parents[1] /
                                             "scripts" / "fetch-facts.py")
fetch = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(fetch)
CONTACT = "Fictional Test qa@example.invalid"
RAW = b' {"cik":200406, "entityName":"Example","facts":{"us-gaap":{"Revenues":{"units":{"USD":[{"val":0.12345678901234567891}]}}}}}\n'


def reply(body=RAW, **headers):
    return httpx.Response(200, content=body, headers={"Content-Type": "application/json", **headers})


class BatchTest(unittest.TestCase):
    def setUp(self):
        home = tempfile.TemporaryDirectory()
        self.addCleanup(home.cleanup)
        self.folder = Path(home.name).resolve()
        self.output = self.folder / "new"
        self.sent = []

    def run_cli(self, *ids, handler=None, contact=CONTACT):
        def accept(request):
            self.sent.append(request)
            return handler(request) if handler else reply()
        out = StringIO()
        with redirect_stderr(out), redirect_stdout(out), patch.dict(os.environ, {"SEC_USER_AGENT": contact}), \
                patch.object(fetch.time, "sleep") as sleep:
            code = fetch.main(["--output", str(self.output), *ids], transport=httpx.MockTransport(accept))
        self.assertNotIn("example.invalid", out.getvalue())
        self.assertNotIn("Fictional Test", out.getvalue())
        self.assertNotIn(str(self.folder), out.getvalue())
        self.sleep = sleep
        return code

    def test_q1_exact_sequential_files_and_headers(self):
        second = RAW.replace(b"200406", b"51143")
        responses = iter([reply(), reply(second)])
        self.assertEqual(self.run_cli("200406", "0000051143", handler=lambda _: next(responses)), 0)
        self.assertEqual(len(self.sent), 2)
        self.sleep.assert_called_once_with(1)
        for req, file, data in zip(self.sent, ["CIK0000200406.json", "CIK0000051143.json"],
                                   [RAW, second], strict=True):
            self.assertEqual(str(req.url), "https://data.sec.gov/api/xbrl/companyfacts/" + file)
            self.assertEqual(req.headers["user-agent"], CONTACT)
            self.assertEqual(req.headers["accept-encoding"], "identity")
            self.assertEqual((self.output / file).read_bytes(), data)
            self.assertEqual((self.output / file).stat().st_nlink, 1)
            self.assertEqual((self.output / file).stat().st_mode & 0o077, 0)
        self.assertEqual(len(list(self.output.iterdir())), 2)

    def test_q2_unsafe_inputs_never_make_requests(self):
        for bad in [("0",), ("42", "0000000042"), ("12345678901",), ("７",), ("https://example.invalid",),
                    ("2", "3.json"), tuple(str(i) for i in range(1, 27))]:
            self.assertEqual(self.run_cli(*bad), 2)
        for bad in ["", "x", "qa@example.invalid", CONTACT + "\r\nx: test", CONTACT + "  ", "x"*300 + " " + CONTACT]:
            self.assertEqual(self.run_cli("200406", contact=bad), 2)
        self.assertFalse(self.sent)
        self.assertFalse(list(self.folder.iterdir()))

    def test_q2_existing_or_linked_target_and_parent(self):
        self.output.mkdir()
        self.assertEqual(self.run_cli("200406"), 1)
        link = self.folder / "alias"
        link.symlink_to(self.output)
        self.output = link
        self.assertEqual(self.run_cli("200406"), 1)
        self.output = link / "child"
        self.assertEqual(self.run_cli("200406"), 1)
        self.assertFalse(self.sent)
        self.assertFalse(self.output.exists())

    def test_q3_block_redirection_denial_and_throttling(self):
        for status in (301, 302, 307, 308, 403, 404, 429, 500, 503):
            self.sent.clear()
            failed = httpx.Response(status, headers={"Location": "https://example.invalid"})
            self.assertEqual(self.run_cli("200406", "51143", handler=lambda _: failed), 1)
            self.assertEqual(len(self.sent), 1)
            self.assertFalse(list(self.folder.iterdir()))

    def test_q3_bad_responses_and_wrong_identity(self):
        for response in [reply(b"{}"), reply(b"\xff"), reply(b"<html>"), reply(b"[]"),
                         reply(RAW.replace(b"200406", b"200407")),
                         reply(RAW.replace(b"200406", b"200405,\"cik\":200406")),
                         reply(RAW.replace(b"us-gaap", b"ifrs-full")),
                         reply(**{"Content-Length": "1"}),
                         reply(**{"Content-Length": str(26 * 1024**2)}),
                         reply(**{"Content-Type": "text/html"})]:
            self.assertEqual(self.run_cli("200406", handler=lambda _: response), 1)
            self.assertFalse(list(self.folder.iterdir()))

    def test_q3_actual_stream_size_exceeds_cap_without_declared_length(self):
        with patch.object(fetch, "LIMIT", len(RAW)-1):
            message = reply()
            del message.headers["Content-Length"]
            self.assertEqual(self.run_cli("200406", handler=lambda _: message), 1)
            self.assertFalse(list(self.folder.iterdir()))

    def test_q4_second_failure_or_interrupt_rolls_back(self):
        for failure, expected in [(httpx.ReadTimeout(CONTACT), 1), (KeyboardInterrupt(), 130)]:
            self.sent.clear()
            def respond(request):
                if len(self.sent) == 2:
                    raise failure
                return reply()
            self.assertEqual(self.run_cli("200406", "51143", handler=respond), expected)
            self.assertFalse(list(self.folder.iterdir()))

    def test_q4_concurrent_output_survives(self):
        def compete(request):
            self.output.mkdir()
            (self.output / "other").write_text("private")
            return reply()
        self.assertEqual(self.run_cli("200406", handler=compete), 1)
        self.assertEqual((self.output / "other").read_text(), "private")
        self.assertEqual(list(self.output.iterdir()), [self.output / "other"])

    def test_q5_review_handoff_on_synthetic_annual_pair(self):
        def point(year, issue, amount):
            return {"form": "10-K", "start": f"{year}-01-01", "end": f"{year}-12-31",
                    "filed": f"{issue}-02-12", "accn": f"0000200406-{issue % 100}-000013", "val": amount}
        sample = json.loads(RAW)
        sample["facts"]["us-gaap"]["Revenues"]["units"]["USD"] = [
            point(2023, 2024, 100), point(2023, 2025, 80), point(2024, 2025, 95)]
        data = json.dumps(sample).encode()
        self.assertEqual(self.run_cli("200406", handler=lambda _: reply(data)), 0)
        self.assertEqual((self.output / "CIK0000200406.json").read_bytes(), data)
        app = Path(__file__).resolve().parents[1]
        if not shutil.which("node") or not (app / "web/node_modules/esbuild/lib/main.js").is_file():
            self.skipTest("Node 24 and the locked frontend dependencies are required for cross-runtime checks")
        report = self.folder / "check.md"
        subprocess.run(["node", "scripts/run-scan.mjs", "--input", str(self.output), "--output",
                        str(report), "--since", "2025-02-12"], check=True, capture_output=True,
                       cwd=app, timeout=25)
        note = report.read_text("utf-8")
        self.assertIn("−5.00%", note)
        self.assertIn("+18.75%", note)
        self.assertNotIn(CONTACT, note)
