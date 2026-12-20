"""An optional, loopback-only investigator for an already time-filtered evidence set.

The model selects an evidence-backed hypothesis and a falsification strategy.
Analyst-written wording renders the selection. Untrusted source prose is never
inserted into instructions and free-form model output cannot become a claim.
Prompt IDs are ephemeral. Span offsets refer to the supplied passage text, not
to the original filing bytes. The caller must supply public evidence only.
"""
from __future__ import annotations

from datetime import datetime, timezone
import hashlib
import json
import os
import re
from pathlib import Path
from typing import Any

import httpx

PROMPT_VERSION = "payment-research/1.0"
DEFAULT_MODEL = "qwen2.5-0.5b-instruct-q4_k_m"

# The keys are evidence concepts, not ticker symbols or company answers.
# Use exact, bounded anchor text. No user-provided URLs or tool calls.
ANCHORS = {
    "exclusion": r"\b(?:exclude|excluding|excluded)\s+peer[- ]to[- ]peer\s+(?:payments|transactions|transfers)\b",
    "scope": r"\b(?:TPV|payment (?:value|volume))\s+including\b",
    "rate": r"\btake[- ]rate\b",
    "volume": r"\b(?:TPV|total payment (?:volume|value))\b",
}
# Each hypothesis can be challenged by either arithmetic reconciliation or a
# cross-check in a comparable period. Neither test is treated as an outcome.
TESTS = ("reconcile", "crosscheck")
OPTIONS = {
    "exclusion": (
        "The exclusion of peer-to-peer transfers may account for only part of the revision. A residual would suggest another change in coverage.",
        "After subtracting peer-to-peer transfers from the original volume, does any gap remain against the revised total?",
        "Across other recast periods, does each reduction equal the peer-to-peer volume removed for that period?",
        "The exclusion identifies a category to test. It does not quantify its contribution.",
    ),
    "scope": (
        "A wider consolidation scope could change the denominator even if the original payment business earned similar fees.",
        "Can a quarterly breakdown by entity reproduce the revised payment volume and the corresponding fee numerator?",
        "Across adjacent quarters, does the gap disappear when payment volume and fees cover exactly the same entities?",
        "An inclusive volume series is a lead. An annual comparison alone cannot establish quarterly scope.",
    ),
    "rate": (
        "The revised figure may include a different mix of fee-bearing transactions for the same period, even if tariffs stayed fixed.",
        "Would applying identical tariffs to each transaction mix reproduce the gap between the two published rates?",
        "If both reports covered the same merchants and payment categories, would the historical take rates still differ?",
        "A rate alone cannot separate a change in the fee schedule from a change in the transactions it covers.",
    ),
    "volume": (
        "The two totals may cover different sets of transactions even though they carry the same label.",
        "Can the issuer reconcile both totals by listing the transaction categories included under each definition?",
        "Does applying one transaction definition across adjacent periods remove the difference in reported volume?",
        "Two reported amounts warrant a scope check before a business trend is inferred.",
    ),
}
INSTRUCTIONS = (
    "Choose a single research lead for an analyst comparing versions of a historical payment metric. "
    "Prefer a specific definition change over a generic change in demand. "
    "Select the most discriminating test of that lead. Reconcile means rebuild amounts for the same period. "
    "Crosscheck means verify a repeated pattern in other periods or a comparable merchant cohort. "
    "Choose skip if no lead is relevant. Use only the supplied choices. "
    "Output JSON with keys lead and test, with no additional fields."
)


def _anchors(passages: list[dict], now: datetime) -> list[dict]:
    """Extract one bounded span per concept per passage. No arbitrary prose."""
    if not 1 <= len(passages) <= 12:
        raise ValueError
    seen: set[str] = set()
    spans = []
    for p in passages:
        if not isinstance(p, dict) or p.get("private") or p.get("eligible", True) is not True:
            raise ValueError
        if "available" in p:
            when = datetime.fromisoformat(p["available"])
            if when.tzinfo is None or when > now:
                raise ValueError
        key, source, fact = p["id"], p.get("source_id", p["id"]), p.get("fact_id")
        for item in [key, source] + ([fact] if fact is not None else []):
            if not isinstance(item, str) or not re.fullmatch(r"[a-zA-Z0-9_.:/@-]{1,192}", item):
                raise ValueError
        if key in seen or not isinstance(p["text"], str):
            raise ValueError
        seen.add(key)
        for category, pattern in ANCHORS.items():
            match = re.search(pattern, p["text"][:12000], re.I)
            if match and len(match[0]) <= 90:
                spans.append(dict(id=key, source_id=source, fact_id=fact, concept=category,
                                  start=match.start(), end=match.end(), quote=match[0]))
    return spans


def _unique(values):
    return list(dict.fromkeys(v for v in values if v is not None))


def _infer(port: int, candidates: dict, repair: bool) -> tuple[dict, str, str]:
    schema = {
        "type": "object", "additionalProperties": False,
        "required": ["lead", "test"],
        "properties": {"lead": {"type": "string", "enum": [*candidates, "skip"]},
                       "test": {"type": "string", "enum": list(TESTS)}},
    }
    instructions = INSTRUCTIONS + (" Return only valid choices in JSON." if repair else "")
    request = {
        "model": DEFAULT_MODEL, "temperature": 0, "seed": 1, "max_tokens": 80,
        "messages": [{"role": "system", "content": instructions},
                     {"role": "user", "content": json.dumps(candidates, sort_keys=True)}],
        "response_format": {"type": "json_schema", "json_schema": {
            "name": "research_choice", "schema": schema, "strict": True}},
    }
    # No environment proxy, configurable host, redirect, bearer token or tools.
    with httpx.Client(trust_env=False, follow_redirects=False, timeout=20) as client:
        with client.stream("POST", f"http://127.0.0.1:{port}/v1/chat/completions",
                           json=request) as response:
            response.raise_for_status()
            body = bytearray()
            for chunk in response.iter_bytes(chunk_size=4096):
                body.extend(chunk)
                if len(body) > 32768:
                    raise ValueError
    reply = json.loads(body)
    if len(reply["choices"]) != 1 or reply["choices"][0]["finish_reason"] != "stop":
        raise ValueError
    message = reply["choices"][0]["message"]
    if message.get("tool_calls") or message.get("function_call"):
        raise ValueError
    model, fingerprint = reply["model"], reply.get("system_fingerprint") or "unknown"
    if model != DEFAULT_MODEL or not re.fullmatch(r"[a-zA-Z0-9._-]{1,128}", fingerprint):
        raise ValueError
    return json.loads(message["content"]), model, fingerprint


def _recording(digest: str, out: dict) -> dict:
    # Whitelisted filenames. No path or claim comes from a client.
    folder = Path(__file__).resolve().parents[1] / "docs/model"
    for name in ("M1-run.json", "K1-run.json"):
        try:
            data = json.loads((folder / name).read_text(encoding="utf-8"))
            if (data["mode"] == "local" and data["status"] == "validated"
                    and data["model"] == DEFAULT_MODEL and data["evidence_sha256"] == digest
                    and all(data[key] == out[key] for key in ("prompt_sha256", "prompt_version", "input_sha256"))
                    and re.fullmatch(r"[a-zA-Z0-9._-]{1,128}", data["fingerprint"])
                    and datetime.fromisoformat(data["generated_at"]).tzinfo is not None):
                return data
        except (OSError, KeyError, ValueError, TypeError):
            continue
    return {}


def investigate(passages: list[dict], mode="offline") -> dict[str, Any]:
    """Return a JSON-safe research draft. This function does not modify evidence."""
    now = datetime.now(timezone.utc)
    out = dict(status="rejected", hypothesis="", question="", citations=[], spans=[],
               attempts=0, rejections=[], mode=mode, generated_at=now.isoformat(),
               prompt_version=PROMPT_VERSION, prompt_sha256=hashlib.sha256(
                   INSTRUCTIONS.encode()).hexdigest(), model=None, reason="")
    if mode == "offline":
        return {**out, "status": "unavailable", "reason": "Offline mode. No model was called."}
    if mode not in ("local", "recorded"):
        return {**out, "reason": "Model analysis requires the current local view."}
    try:
        if isinstance(passages, list) and len(passages) <= 12 and mode == "recorded":
            passages = sorted(passages, key=lambda p: p["id"])
        anchors = _anchors(passages, now)
    except (ValueError, TypeError, KeyError, OverflowError):
        return {**out, "reason": "The evidence set is invalid, duplicated or outside the permitted window."}
    if len({s["source_id"] for s in anchors}) < 2:
        return {**out, "reason": "Two separate disclosure sources with a supported payment metric are required."}

    port = os.environ.get("PALIMPSEST_MODEL_PORT", "")
    if mode == "local" and (not re.fullmatch("[0-9]{1,5}", port) or not 1024 <= int(port) <= 65535):
        return {**out, "status": "unavailable", "reason": "No local model port is configured."}
    # One evidence pass. Only text that matches the bounded whitelist above is
    # exposed to the model. No private notes, paths or even source IDs are sent.
    groups = {k: [s for s in anchors if s["concept"] == k] for k in ANCHORS}
    concepts = {chr(65+i): k for i, k in enumerate(k for k in groups if groups[k])}
    candidates = {
        key: {"hypothesis": OPTIONS[k][0], "anchors": [s["quote"] for s in groups[k]]}
        for key, k in concepts.items()
    }
    out["input_sha256"] = hashlib.sha256(json.dumps(candidates, sort_keys=True).encode()).hexdigest()
    payload = [[p["id"], p["text"]] for p in passages]
    out["evidence_sha256"] = hashlib.sha256(
        json.dumps(payload, ensure_ascii=False, separators=(",", ":")).encode()).hexdigest()
    recorded = mode == "recorded"
    if recorded:
        capture = _recording(out["evidence_sha256"], out)
        if not capture:
            return {**out, "status": "unavailable", "reason": "No recorded run matches these exact sources."}
        out["generated_at"] = capture["generated_at"]
    for attempt in ((1,) if recorded else (1, 2)):
        out["attempts"] = attempt
        try:
            if recorded:
                plan, model, fingerprint = capture["selection"], capture["model"], capture["fingerprint"]
            else:
                plan, model, fingerprint = _infer(int(port), candidates, attempt == 2)
            out.update(model=model, fingerprint=fingerprint)
            if not isinstance(plan, dict) or set(plan) != {"lead", "test"} or plan["test"] not in TESTS:
                raise ValueError
            if plan["lead"] == "skip":
                return {**out, "reason": "The model abstained. Review the source definitions manually."}
            concept = concepts[plan["lead"]]
        except httpx.HTTPError:
            return {**out, "status": "unavailable", "reason": "The local model could not complete this request."}
        except (KeyError, TypeError, ValueError, IndexError, RecursionError):
            out["rejections"].append("Unrecognized evidence choice, extra claim or malformed response.")
            continue

        # The model cannot submit quotes or quantities. We materialize exact
        # anchors and offsets on the server from the original frozen passages.
        selected = [s for s in anchors if s["concept"] == concept or
                    s["concept"] in ("volume", "rate")]
        if len({s["source_id"] for s in selected}) < 2:
            return {**out, "reason": "Insufficient distinct source support for the chosen lead."}
        hypothesis, reconcile, crosscheck, rationale = OPTIONS[concept]
        return {
            **out, "status": "validated", "claim_kind": "hypothesis", "selection": plan,
            "concept": concept, "hypothesis": hypothesis,
            "question": reconcile if plan["test"] == "reconcile" else crosscheck,
            "reason": ("Recorded local model selection. No new inference. " if recorded else "Local model selection. ")
                      + "Controlled wording. Evidence links checked. Analyst judgment required.",
            "rationale": rationale, "spans": selected,
            "citations": _unique(s["id"] for s in selected),
            "source_ids": _unique(s["source_id"] for s in selected),
            "fact_ids": _unique(s["fact_id"] for s in selected),
        }
    message = "Invalid recorded selection." if recorded else "The model returned an invalid selection twice."
    return {**out, "reason": message + " No draft was accepted."}
