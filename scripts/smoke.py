"""Check packaged builds and a temporary API without opening a network port."""
import os
import re
import sys
import tempfile
from pathlib import Path

from fastapi.testclient import TestClient

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from engine.api import create  # noqa: E402


def check(condition, message):
    if not condition:
        raise AssertionError(message)


def smoke():
    portable = (ROOT / "PALIMPSEST.html").read_text("utf-8")
    check('id="cases"' in portable, "Offline cases missing")
    check("Compare tables" in portable, "Offline comparison missing")
    check(not re.search(r"<script[^>]*\bsrc\s*=", portable, re.I), "External script found")
    for key in ["DATABASE_URL", "PALIMPSEST_MODEL_PORT", "SEC_USER_AGENT"]:
        os.environ.pop(key, None)
    with tempfile.TemporaryDirectory() as tmp:
        with TestClient(create(home=Path(tmp))) as client:
            page = client.get("/")
            check(page.status_code == 200 and "Palimpsest" in page.text, "Local app missing")
            assets = re.findall(r'(?:src|href)="(/(?:_next|fonts)/[^"]+)"', page.text)
            check(assets and all(client.get(p).status_code == 200 for p in assets), "Asset missing")
            snap = client.get("/v1/findings").json()
            check(len(snap["documents"]) == 10 and len(snap["observations"]) == 32, "Unexpected corpus")
            check(len(snap["findings"]) == 5, "Five watchlist findings expected")
            check(not any(f["review"] for f in snap["findings"]), "Nonempty user journal")
            item = snap["findings"][0]
            check((item["mixed"], item["consistent"]) == ("-8", "-2"), "Incorrect alert example")
            path = "/v1/notes/" + item["id"]
            note = client.get(path, params={"version": item["version"]})
            check(note.status_code == 200 and "product mix" in note.text, "Note lost the explanatory context")
            check(client.get(path, params={"version": "old"}).status_code == 409, "Stale note accepted")
            print(f"Packaged app passed. {len(assets)} assets served. Five findings. Empty journal.")


if __name__ == "__main__":
    smoke()
