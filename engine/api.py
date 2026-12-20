"""Local, single-owner R1 API. Public evidence and review data have separate lifetimes."""

import json
import os
import threading
from datetime import datetime, timezone
from pathlib import Path
from typing import Literal
from uuid import uuid4
from fastapi import FastAPI, BackgroundTasks, HTTPException, Request
from fastapi.responses import Response
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field, ConfigDict
from starlette.middleware.trustedhost import TrustedHostMiddleware
from . import acquire
from .extract import extract, VERSION as PARSER_VERSION
from .compare import build, instant, note, digest
from .store import Store
from .investigate import investigate

ROOT = Path(__file__).resolve().parents[1]
Issuer = Literal["KSPI", "MELI"]


def now():
    return datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")


class Payload(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)


class Target(Payload):
    finding_id: str
    version: str


class Review(Target):
    disposition: Literal["supports", "weakens", "inconclusive"]
    thesis: str = Field(min_length=1, max_length=1000)
    reason: str = Field(min_length=1, max_length=2000)
    previous_id: str | None = None


class Inquiry(Target):
    mode: Literal["offline", "local", "recorded"] = "offline"


class Refresh(Payload):
    issuers: list[Issuer] = Field(min_length=1, max_length=2)
    idempotency_key: str = Field(min_length=6, max_length=100)


def seed():
    docs = json.loads((ROOT / "data/sources.json").read_text("utf8"))
    return [dict(d, facts=extract(d)) for d in docs]


def save_source(db, d):
    raw = Path(d["path"]).read_bytes()
    facts = extract(d, raw)
    if not facts:
        raise ValueError("No supported observations")
    # A validated replay of a bundled original does not duplicate the excerpt.
    old = db.get("sources", d["id"])
    if old and old["sha256"] != d["sha256"]:
        raise ValueError("Conflicting source identity")
    db.put("raw", d["sha256"], {k: v for k, v in d.items() if k != "path"})
    db.put("sources", d["id"], dict(d, facts=facts))
    return len(facts)


def passages_for(f, docs):
    wanted = {x["source_id"] for x in f["evidence"]}
    out = []
    for s in docs:
        if s["id"] not in wanted:
            continue
        txt = s.get("text") or "\n".join(dict.fromkeys(i["quote"] for i in s["facts"]))
        out.append(dict(id=s["id"], source_id=s["id"], available=s["available"], text=txt))
    return out


def find(projection, fid):
    for f in projection["findings"]:
        if f["id"] == fid:
            return f
    raise HTTPException(404, "No eligible finding")


def create(home=None, dsn=None):
    home = Path(home or os.getenv("PAL_HOME", str(Path.home() / ".palimpsest")))
    db = Store(dsn or os.environ.get("DATABASE_URL") or str(home / "journal.sqlite"))
    for d in seed():
        db.put("sources", d["id"], d)
    app = FastAPI(title="Palimpsest · private R1", docs_url=None, redoc_url=None)
    app.state.db = db
    gate = threading.RLock()
    jobs = threading.Lock()
    app.add_middleware(
        TrustedHostMiddleware, allowed_hosts=["127.0.0.1", "localhost", "testserver", "[::1]"]
    )

    @app.middleware("http")
    async def private(req: Request, next_call):
        origin = req.headers.get("origin")
        if (origin and origin != f"{req.url.scheme}://{req.headers.get('host')}") or req.headers.get(
            "sec-fetch-site"
        ) == "cross-site":
            return Response(status_code=403)
        if req.method != "GET" and req.headers.get("x-palimpsest") != "1":
            return Response(status_code=403)
        params = req.query_params
        historical = "cutoff" in params or params.get("mode") == "historical"
        if req.method != "GET" and historical:
            return Response("Historical mode is read-only", status_code=409)
        if req.url.path.startswith("/v1/"):
            if any(len(params.getlist(k)) > 1 for k in params):
                return Response("Ambiguous parameter", status_code=422)
            if params.get("mode", "latest") not in {"historical", "latest"}:
                return Response("Unknown mode", status_code=422)
            if historical and not params.get("cutoff"):
                return Response("Historical requests need a cutoff", status_code=422)
            if historical and req.url.path.startswith("/v1/runs/"):
                return Response("Unknown run", status_code=404)
        res = await next_call(req)
        res.headers["Cache-Control"] = "no-store"
        res.headers["X-Frame-Options"] = "DENY"
        res.headers["Referrer-Policy"] = "no-referrer"
        res.headers["X-Content-Type-Options"] = "nosniff"
        return res

    def snapshot(cutoff=None, issuer=None):
        try:
            if cutoff and instant(cutoff) > instant(now()):
                raise ValueError
            view = build(db.all("sources"), cutoff or now(), issuer, db.all("review"))
        except ValueError as e:
            raise HTTPException(422, "Use an elapsed ISO date and time including zone") from e
        if not cutoff:
            cover = view["coverage"]
            runs = db.all("runs")
            states = {}
            for symbol in [issuer] if issuer else ["KSPI", "MELI"]:
                applicable = [r for r in runs if symbol in r["issuers"]]
                latest = applicable[-1] if applicable else None
                states[symbol] = {
                    "last_success": next(
                        (
                            r["completed"]
                            for r in reversed(applicable)
                            if not r.get("errors_by_issuer", {}).get(symbol, r["errors"])
                        ),
                        None,
                    ),
                    "last_attempt": latest and latest["completed"],
                }
                if latest:
                    for msg in latest.get("errors_by_issuer", {}).get(symbol, latest["errors"]):
                        item = {"id": latest["id"], "reason": msg}
                        if item not in cover["issues"]:
                            cover["issues"].append(item)
            cover["refresh"] = states
            view["can_refresh"] = bool(os.getenv("SEC_USER_AGENT"))
            view["can_ask"] = bool(os.getenv("PALIMPSEST_MODEL_PORT"))
        return view

    @app.get("/v1/findings")
    def get_all(issuer: Issuer | None = None, cutoff: str | None = None):
        return snapshot(cutoff, issuer)

    @app.get("/v1/findings/{fid}")
    def detail(fid: str, cutoff: str | None = None):
        return find(snapshot(cutoff), fid)

    @app.get("/v1/passages/{pid}")
    def passage(pid: str, cutoff: str | None = None):
        for f in snapshot(cutoff)["observations"]:
            if f["id"] == pid:
                return f
        raise HTTPException(404, "No eligible passage")

    @app.get("/v1/notes/{fid}")
    def export(
        fid: str,
        cutoff: str | None = None,
        include_private: bool = False,
        version: str | None = None,
        review_id: str | None = None,
    ):
        view = snapshot(cutoff)
        f = find(view, fid)
        # A refresh or an edit in another tab can change the note after it
        # was read. Honor optional pins against the very snapshot we export.
        if version is not None and version != f["version"]:
            raise HTTPException(409, "Evidence changed. Reload before exporting.")
        if review_id is not None and review_id != (f.get("review") or {}).get("id"):
            raise HTTPException(409, "Assessment changed. Reload before exporting.")
        return Response(
            note(f, view["cutoff"], view["coverage"], include_private),
            media_type="text/markdown",
            headers={"Content-Disposition": f'attachment; filename="{f["issuer"]}-{f["period"]}.md"'},
        )

    @app.post("/v1/reviews", status_code=201)
    def review(body: Review):
        with gate:
            f = find(snapshot(), body.finding_id)
            rec = dict(**body.model_dump(), id=uuid4().hex, created_at=now(), private=True, analyst="owner")
            if f["version"] != body.version or not db.append_review(rec, body.previous_id):
                raise HTTPException(409, "Evidence or review changed. Reload the latest record.")
            return rec

    @app.post("/v1/investigations")
    def ask(body: Inquiry):
        f = find(snapshot(), body.finding_id)
        if f["version"] != body.version:
            raise HTTPException(409, "Evidence changed")
        output = investigate(passages_for(f, db.all("sources")), mode=body.mode)
        db.put("analyses", uuid4().hex, dict(target=body.model_dump(), result=output, time=now()))
        return output

    def scan(run_id, symbols):
        errors = []
        processed = attempted = 0
        failures = {}
        with jobs:
            started = now()
            for symbol in symbols:
                start = len(errors)
                try:
                    result = acquire.refresh(symbol, home / "archive", os.environ.get("SEC_USER_AGENT", ""))
                    errors.extend(result["errors"])
                    attempted += len(result["sources"]) + len(result["errors"])
                    for d in result["sources"]:
                        try:
                            with gate:
                                save_source(db, d)
                            processed += 1
                        except (ValueError, OSError, KeyError):
                            errors.append(d["id"] + " needs manual review")
                except Exception:
                    errors.append(symbol + " refresh failed. Cached sources retained.")
                failures[symbol] = errors[start:]
            end = now()
            manifest = build(db.all("sources"), end)["coverage"]["manifest"]
            db.put(
                "runs",
                run_id,
                dict(
                    id=run_id,
                    issuers=symbols,
                    completed=end,
                    errors=errors,
                    started=started,
                    cutoff=end,
                    manifest=manifest,
                    parser_version=PARSER_VERSION,
                    rule_version="1.0",
                    errors_by_issuer=failures,
                    attempted=attempted,
                    processed=processed,
                    state="partial" if errors else "complete",
                ),
            )

    @app.post("/v1/refresh", status_code=202)
    def refresh(body: Refresh, background: BackgroundTasks):
        symbols = sorted(set(body.issuers))
        key = digest([symbols, body.idempotency_key])
        if db.put("jobs", key, dict(id=key, issuers=symbols, created=now(), state="queued")):
            background.add_task(scan, key, symbols)
        return {"id": key}

    @app.get("/v1/runs/{key}")
    def run_status(key: str):
        obj = db.get("runs", key) or db.get("jobs", key)
        if not obj:
            raise HTTPException(404, "Unknown run")
        return obj

    web = ROOT / "web" / "out"
    if web.exists():
        app.mount("/", StaticFiles(directory=web, html=True), name="web")
    return app
