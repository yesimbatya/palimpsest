"""Start a private server or reconstruct the packaged examples from original filings."""

from pathlib import Path
import os, json, argparse
from engine.api import Store, ROOT, save_source, acquire


def load_files(db, directory, home):
    records = json.loads((ROOT / "data/sources.json").read_text("utf8"))
    paths = [directory / (row["id"] + (".pdf" if ".pdf" in row["url"] else ".htm")) for row in records]
    if not any(p.exists() for p in paths):
        raise ValueError("No corresponding pinned source filenames found")
    results = {"observations": 0, "errors": [], "documents": 0}
    for d, path in zip(records, paths):
        try:
            if not path.is_file() or path.is_symlink() or not 0 < path.stat().st_size <= acquire.MAX_BYTES:
                raise ValueError("Missing or invalid source")
            verified = acquire.import_source(d, path.read_bytes(), home / "archive")
            if not verified.get("available"):
                raise ValueError("Changed bytes quarantined")
            results["observations"] += save_source(db, verified)
            results["documents"] += 1
        except (OSError, ValueError) as e:
            results["errors"].append(f"{d['id']}: {e}")
    return results


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--import-originals", type=Path)
    p.add_argument("--port", type=int, default=8080)
    options = p.parse_args()
    if options.import_originals:
        home = Path(os.getenv("PAL_HOME", str(Path.home() / ".palimpsest")))
        db = Store(os.getenv("DATABASE_URL") or str(home / "journal.sqlite"))
        result = load_files(db, options.import_originals, home)
        print(json.dumps(result, indent=2))
        raise SystemExit(1 if result["errors"] else 0)
    else:
        import uvicorn

        uvicorn.run("engine.api:create", factory=True, port=options.port, host="127.0.0.1")
