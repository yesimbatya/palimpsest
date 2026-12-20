"""Back up, verify or restore the private SQLite journal. See docs/recovery.md."""

import argparse
from contextlib import closing
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import sqlite3
import sys
from tempfile import TemporaryDirectory

from .api import Inquiry, Review, now, passages_for, seed
from .compare import build, instant
from .investigate import OPTIONS
from .store import Store

FORMAT = "palimpsest-journal-v1"
LIMIT = 64 * 1024 * 1024
TABLE = "palimpsest_v1"
FIELDS = "seq,kind,record_id,body,finding,predecessor"


class RecoveryError(Exception):
    """Only hard-coded messages from this class are safe for the CLI."""


def _check(condition, message="Journal validation failed. Check the file and release."):
    if not condition:
        raise RecoveryError(message)


def _local():
    _check(os.name == "posix" and not os.environ.get("DATABASE_URL"),
           "Requires a local POSIX SQLite workspace with no database override.")


def _json(obj):
    return json.dumps(obj, ensure_ascii=False, allow_nan=False, separators=(",", ":")).encode()


def _pairs(items):
    obj = dict(items)
    _check(len(obj) == len(items))
    return obj


def _receipt(rows):
    return {"sha256": sha256(_json(rows)).hexdigest(), "records": len(rows),
            "reviews": sum(row[1] == "review" for row in rows),
            "investigations": sum(row[1] == "analyses" for row in rows)}


def _read(home):
    path = Path(home).expanduser() / "journal.sqlite"
    _check(not path.parent.is_symlink() and not path.is_symlink() and path.is_file(),
           "Select a workspace containing a regular journal.sqlite file.")
    # A single read transaction sees committed WAL frames and excludes partial writes.
    schema = "SELECT name,type,sql FROM sqlite_schema ORDER BY name"
    template = Store(":memory:")
    try:
        with template._transaction() as db:
            expected = db.execute(schema).fetchall()
    finally:
        template.close()
    with closing(sqlite3.connect(path.absolute().as_uri() + "?mode=ro", uri=True)) as db:
        db.execute("PRAGMA trusted_schema=OFF")
        db.execute("BEGIN")
        _check(db.execute(schema).fetchall() == expected, "Unsupported SQLite schema.")
        _check(db.execute("PRAGMA integrity_check").fetchall() == [("ok",)])
        size = db.execute(f"SELECT coalesce(sum(length(cast(body as blob))),0) FROM {TABLE}").fetchone()[0]
        _check(size <= LIMIT, "Journal exceeds the 64 MiB workspace limit.")
        rows = [list(r) for r in db.execute(f"SELECT {FIELDS} FROM {TABLE} ORDER BY seq")]
    _validate(rows)
    return rows


def _finding(target, docs, at):
    # A new source may have arrived while local inference was running.
    # Only precedents already appended when this entry was saved can qualify.
    for count in range(len(docs), 0, -1):
        for f in build(docs[:count], at)["findings"]:
            if (f["id"], f["version"]) == (target.finding_id, target.version):
                return f
    raise RecoveryError("An assessment or investigation refers to missing evidence.")


def _analysis(record, docs):
    target = Inquiry.model_validate(record["target"])
    result = record["result"]
    finding = _finding(target, docs, record["time"])
    _check(result["mode"] == target.mode)
    instant(result["generated_at"])
    if result["status"] != "validated":
        _check(result["status"] in ("rejected", "unavailable") and not result["spans"]
               and not result["citations"] and not result["hypothesis"] and not result["question"])
        return
    _check(target.mode in ("recorded", "local") and result["claim_kind"] == "hypothesis")
    passages = passages_for(finding, docs)
    if target.mode == "recorded":
        passages.sort(key=lambda p: p["id"])
    texts = {p["id"]: p["text"] for p in passages}
    _check(sha256(_json(list(texts.items()))).hexdigest() == result["evidence_sha256"])
    citations = []
    for span in result["spans"]:
        key, start, end = span["id"], span["start"], span["end"]
        _check(span["source_id"] == key and 0 <= start < end <= len(texts[key])
               and texts[key][start:end] == span["quote"])
        if key not in citations:
            citations.append(key)
    _check(len(citations) >= 2 and result["citations"] == result["source_ids"] == citations)
    hypothesis, reconcile, crosscheck, rationale = OPTIONS[result["concept"]]
    questions = {"reconcile": reconcile, "crosscheck": crosscheck}
    _check(result["hypothesis"] == hypothesis and result["rationale"] == rationale
           and result["question"] == questions[result["selection"]["test"]])


def _validate(rows):
    _check(isinstance(rows, list) and rows)
    seen, heads, pending, docs = set(), {}, {}, []
    for seq, row in enumerate(rows, 1):
        _check(isinstance(row, list) and len(row) == 6 and type(row[0]) is int and row[0] == seq)
        _, kind, key, body, finding, parent = row
        _check(isinstance(key, str) and key and (kind, key) not in seen and isinstance(body, str))
        seen.add((kind, key))
        obj = json.loads(body, object_pairs_hook=_pairs)
        _check(isinstance(obj, dict))
        _json(obj)  # Reject non-finite numbers and malformed Unicode.
        if kind == "review":
            review = Review.model_validate({k: obj[k] for k in Review.model_fields})
            _check(finding == review.finding_id and obj["id"] == key and obj["private"] is True
                   and obj["analyst"] == "owner" and review.previous_id == heads.get(finding)
                   and parent == (review.previous_id or ""))
            _finding(review, docs, obj["created_at"])
            heads[finding] = key
            continue
        _check(finding is None and parent is None)
        if kind == "sources":
            _check(obj["id"] == key and obj["facts"] and re.fullmatch("[0-9a-f]{64}", obj["sha256"]))
            for fact in obj["facts"]:
                _check(fact["source_id"] == key and fact["issuer"] == obj["issuer"]
                       and sha256(fact["quote"].encode()).hexdigest() == fact["quote_sha256"])
            docs.append(obj)
        elif kind == "raw":
            _check(obj["sha256"] == key)
        elif kind == "analyses":
            _analysis(obj, docs)
        elif kind == "jobs":
            _check(obj["id"] == key and obj["state"] == "queued")
            pending[key] = obj["issuers"]
        elif kind == "runs":
            _check(key in pending and obj["id"] == key and pending.pop(key) == obj["issuers"]
                   and obj["state"] in ("complete", "partial") and isinstance(obj["errors"], list))
            instant(obj["completed"])
        else:
            raise RecoveryError("Unsupported journal record type.")
    _check(not pending, "Incomplete refresh. Wait for completion or inspect the stopped workspace.")
    # Without these IDs, opening the recovered app would silently seed new records.
    documents = {doc["id"]: doc for doc in docs}
    for original in seed():
        doc = documents.get(original["id"])
        _check(doc and doc["sha256"] == original["sha256"])
        if doc["kind"] == "excerpt":
            _check(doc == original)
    build(docs, now())


def _load(path, expected):
    path = Path(path).expanduser()
    _check(not path.is_symlink() and path.is_file(), "Select a regular backup file.")
    with path.open("rb") as stream:
        raw = stream.read(LIMIT + 1)
    _check(len(raw) <= LIMIT, "Backup exceeds the 64 MiB workspace limit.")
    env = json.loads(raw.decode("utf8"), object_pairs_hook=_pairs)
    _check(isinstance(env, dict) and set(env) == {"format", "sha256", "rows"} and env["format"] == FORMAT)
    _check(_json(env) == raw, "Backup bytes changed.")
    rows = env["rows"]
    _check(sha256(_json(rows)).hexdigest() == env["sha256"], "Backup checksum mismatch.")
    _check(expected is None or expected == env["sha256"], "Backup does not match this receipt.")
    _validate(rows)
    return rows


def _publish(staged, final):
    with staged.open("rb") as stream:
        os.fsync(stream.fileno())
    # A hard link is atomic and cannot replace an existing destination.
    os.link(staged, final)


def backup(home, output):
    _local()
    output = Path(output).expanduser()
    rows = _read(home)
    receipt = _receipt(rows)
    data = _json({"format": FORMAT, "sha256": receipt["sha256"], "rows": rows})
    _check(len(data) <= LIMIT, "Backup exceeds the 64 MiB workspace limit.")
    with TemporaryDirectory(dir=output.parent) as tmp:
        staged = Path(tmp) / "snapshot"
        staged.touch(mode=0o600, exist_ok=False)
        staged.write_bytes(data)
        _check(_load(staged, receipt["sha256"]) == rows)
        _publish(staged, output)
    return receipt


def verify(path, *, expected=None, against_home=None):
    _local()
    rows = _load(path, expected)
    if against_home is not None:
        _check(rows == _read(against_home), "Workspace differs from snapshot. Check for newer records.")
    return _receipt(rows)


def restore(path, destination, *, expected):
    _local()
    _check(expected, "Restore requires a saved checksum.")
    dest = Path(destination).expanduser()
    rows = _load(path, expected)
    with TemporaryDirectory(dir=dest.parent) as tmp:
        stage = Path(tmp) / "journal.sqlite"
        Store(stage).close()
        with closing(sqlite3.connect(stage)) as db:
            # Produce one self-contained file before final publication.
            _check(db.execute("PRAGMA journal_mode=DELETE").fetchone() == ("delete",))
            with db:
                db.executemany(f"INSERT INTO {TABLE} ({FIELDS}) VALUES (?,?,?,?,?,?)", rows)
        _check(rows == _read(tmp))
        dest.mkdir(mode=0o700)
        try:
            _publish(stage, dest / "journal.sqlite")
        except BaseException:
            dest.rmdir()  # Never remove a directory that contains user files.
            raise
    return _receipt(rows)


class _Parser(argparse.ArgumentParser):
    def error(self, message):
        # Default argparse diagnostics may echo sensitive command-line input.
        self.exit(2, "Invalid recovery arguments. See python -m engine.recovery --help.\n")


def main(argv=None):
    parser = _Parser(description=__doc__)
    subs = parser.add_subparsers(dest="command", required=True)
    save = subs.add_parser("backup")
    save.add_argument("path")
    save.add_argument("--home", default=os.environ.get("PAL_HOME") or Path.home() / ".palimpsest")
    check = subs.add_parser("verify")
    check.add_argument("path")
    check.add_argument("--expect")
    check.add_argument("--against-home")
    recover = subs.add_parser("restore")
    recover.add_argument("path")
    recover.add_argument("destination")
    recover.add_argument("--expect", required=True)
    args = parser.parse_args(argv)
    try:
        if args.command == "backup":
            receipt = backup(args.home, args.path)
        elif args.command == "verify":
            receipt = verify(args.path, expected=args.expect, against_home=args.against_home)
        else:
            receipt = restore(args.path, args.destination, expected=args.expect)
    except RecoveryError as exc:
        print(str(exc), file=sys.stderr)
        return 1
    except FileExistsError:
        print("Choose a new destination. Existing files and folders are preserved.", file=sys.stderr)
        return 1
    except Exception:
        # Validation errors can contain complete private bodies and file paths.
        print("Recovery check failed. Check file integrity, release, paths and permissions.", file=sys.stderr)
        return 1
    print(json.dumps(receipt))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
