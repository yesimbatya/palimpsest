#!/usr/bin/env python3
"""Refresh explicit US issuer files as one private local batch. See docs/fetch.md."""
import argparse
import json
import os
from pathlib import Path
import re
import stat
import sys
from tempfile import TemporaryDirectory
import time

import httpx

ORIGIN = "https://data.sec.gov/api/xbrl/companyfacts/"
LIMIT = 25 * 1024**2
MAX_ISSUERS = 25


class Rejected(Exception):
    """Only fixed, non-sensitive strings are suitable for CLI output."""


class Parser(argparse.ArgumentParser):
    def error(self, message):
        # argparse normally repeats unrecognized input, potentially including a contact.
        raise Rejected("Use --output NEW_DIR followed by one or more numeric CIKs.")


def options(argv):
    parser = Parser(description=__doc__, allow_abbrev=False)
    parser.add_argument("--output", required=True, type=Path, action="append")
    parser.add_argument("cik", nargs="+", help="Positive SEC CIK of up to ten digits")
    args = parser.parse_args(argv)
    if len(args.output) != 1 or not 1 <= len(args.cik) <= MAX_ISSUERS:
        raise Rejected("Choose one new destination and 1–25 issuers.")
    ids = []
    for code in args.cik:
        if not re.fullmatch("[0-9]{1,10}", code) or not int(code) or code.zfill(10) in ids:
            raise Rejected("Each CIK must be unique and contain 1–10 digits with a positive value.")
        ids.append(code.zfill(10))
    contact = os.getenv("SEC_USER_AGENT", "")
    if (not re.fullmatch(r"[!-~][ -~]{1,199}", contact) or
            not re.fullmatch(r"[^@]+ [^ @]+@[^ @.]+(?:\.[^ @.]+)+", contact)):
        raise Rejected("Set SEC_USER_AGENT to your organization name followed by a contact email.")
    return args.output[0], ids, contact


def target(folder):
    if os.name != "posix" or folder.name in ("", ".."):
        raise Rejected("Choose a new directory in a trusted local POSIX folder.")
    path = folder.absolute()
    part = Path(path.anchor)
    for component in path.parent.parts[1:]:
        part /= component
        if not stat.S_ISDIR(part.lstat().st_mode):
            raise Rejected("Choose a parent directory without symbolic links.")
    if os.path.lexists(path):
        raise Rejected("Output already exists. Choose a new directory.")
    return path


def unique_keys(items):
    obj = dict(items)
    if len(obj) != len(items):
        raise ValueError("Repeated field")
    return obj


def invalid_constant(_):
    raise ValueError("Nonstandard JSON number")


def validate(body, cik):
    try:
        obj = json.loads(body.decode("utf-8-sig"), object_pairs_hook=unique_keys,
                         parse_constant=invalid_constant)
        if (isinstance(obj, dict) and type(obj.get("cik")) is int and obj["cik"] == int(cik)
                and isinstance(obj.get("entityName"), str) and obj["entityName"].strip()
                and isinstance(obj.get("facts"), dict)
                and isinstance(obj["facts"].get("us-gaap"), dict) and obj["facts"]["us-gaap"]):
            return
    except (ValueError, RecursionError):
        pass
    raise Rejected("Expected a UTF-8 Companyfacts object for this CIK with US GAAP facts.")


def download(client, cik):
    start = time.monotonic()
    with client.stream("GET", ORIGIN + "CIK" + cik + ".json") as response:
        if response.status_code != 200:
            raise Rejected(f"SEC HTTP {response.status_code}. No redirect or automatic retry.")
        mime = response.headers.get("content-type", "").partition(";")[0].strip().lower()
        encoding = response.headers.get("content-encoding", "identity").strip().lower()
        if mime not in ("application/json", "text/json") or encoding != "identity":
            raise Rejected("Expected uncompressed JSON.")
        length = response.headers.get("content-length")
        if length is not None and (not re.fullmatch("[0-9]{1,10}", length) or int(length) > LIMIT):
            raise Rejected("Invalid size or response over 25 MiB.")
        data = bytearray()
        for block in response.iter_bytes(65536):
            if time.monotonic() - start > 60 or len(data) + len(block) > LIMIT:
                raise Rejected("Response exceeded the time or 25 MiB size limit.")
            data.extend(block)
        if length is not None and int(length) != len(data):
            raise Rejected("Incomplete SEC response.")
    validate(data, cik)
    return data


def refresh(folder, ids, contact, transport):
    output = target(folder)
    # A trusted private parent and an exclusive reservation make a complete
    # directory visible via one same-filesystem POSIX rename. No merging.
    with TemporaryDirectory(dir=output.parent, prefix=".facts-") as scratch:
        with httpx.Client(headers={"User-Agent": contact, "Accept-Encoding": "identity",
                                   "Accept": "application/json"},
                          trust_env=False, follow_redirects=False, timeout=httpx.Timeout(20, connect=10),
                          transport=transport) as client:
            for index, cik in enumerate(ids):
                if index:
                    time.sleep(1)
                try:
                    body = download(client, cik)
                except Rejected as exc:
                    raise Rejected(f"Input {index + 1} of {len(ids)}. {exc}") from None
                except httpx.HTTPError:
                    raise Rejected(f"Network failure at input {index + 1} of {len(ids)}.") from None
                file = Path(scratch) / f"CIK{cik}.json"
                with os.fdopen(os.open(file, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600), "wb") as stream:
                    stream.write(body)
                    stream.flush()
                    os.fsync(stream.fileno())
        output.mkdir(mode=0o700, exist_ok=False)
        try:
            os.rename(scratch, output)
        except OSError:
            # Only the empty reservation can be removed. Never erase contents.
            output.rmdir()
            raise


def main(argv=None, *, transport=None):
    try:
        folder, ids, contact = options(argv)
    except Rejected as exc:
        print(exc, file=sys.stderr)
        return 2
    try:
        refresh(folder, ids, contact, transport)
    except KeyboardInterrupt:
        print("Refresh interrupted. Do not scan this attempt.", file=sys.stderr)
        return 130
    except (Rejected, OSError, httpx.HTTPError, ValueError) as exc:
        msg = str(exc) if isinstance(exc, Rejected) else "Unable to save this batch. Check the local output and connection."
        print(msg, "Do not scan this attempt.", file=sys.stderr)
        return 1
    print(f"Saved all {len(ids)} SEC Companyfacts files. Review scanner coverage separately.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
