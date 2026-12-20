"""Offline browser QA for the portable demo and, optionally, a disposable local API.

    CHROME_PATH=/path/to/chromium python scripts/browser_check.py
    python scripts/browser_check.py --server http://127.0.0.1:8000 --allow-test-writes

Install Playwright for Python separately. Without CHROME_PATH, use Playwright's
Chromium installation. The second command also writes a synthetic assessment
and investigation to the supplied local API. Never point it at your real journal.
"""

import argparse
import json
import math
import os
import platform
import time
from pathlib import Path
from urllib.parse import urlsplit
from uuid import uuid4

from playwright.sync_api import expect, sync_playwright

ROOT = Path(__file__).resolve().parents[1]
WIDTHS = (320, 375, 425, 768, 945, 1024, 1280, 1600)
WARM_SWITCHES = 30


def check(ok, message):
    if not ok:
        raise AssertionError(message)


def option_parser():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--html", type=Path, default=ROOT / "PALIMPSEST.html")
    p.add_argument("--server", default=None, help="Also test this disposable loopback server")
    p.add_argument(
        "--allow-test-writes",
        action="store_true",
        help="Allow synthetic review and investigation writes to the test server",
    )
    args = p.parse_args()
    if args.server:
        url = urlsplit(args.server)
        if (
            url.scheme != "http"
            or url.hostname not in {"127.0.0.1", "localhost", "::1"}
            or url.username is not None
            or url.password is not None
            or url.query
            or url.fragment
            or url.path not in ("", "/")
            or not url.port
        ):
            p.error("--server must be an HTTP loopback origin with an explicit port")
        if not args.allow_test_writes:
            p.error(
                "Server QA writes a private test review. Use --allow-test-writes only on a disposable server."
            )
    if not args.html.is_file():
        p.error(f"Missing portable demo: {args.html}")
    return args


def button(page, name):
    return page.get_by_role("button", name=name, exact=True)


def check_width(page, label):
    overflow = page.evaluate("""() => {
      const root = document.documentElement;
      const problems = [];
      if (root.scrollWidth > innerWidth) problems.push('page');
      for (const el of document.querySelectorAll('dialog[open], .compare, button, a, select, textarea')) {
        const r = el.getBoundingClientRect();
        if (!r.width || !r.height) continue;
        if (r.left < -1 || r.right > innerWidth + 1 || el.scrollWidth > el.clientWidth + 1)
          problems.push(el.getAttribute('aria-label') || el.textContent.slice(0, 32) || el.tagName);
      }
      return problems;
    }""")
    check(not overflow, f"{label} overflow: {overflow}")


def tab_to(page, target, max_tabs=40):
    """Use actual keyboard traversal and check visible, unobscured focus."""
    for tabs in range(max_tabs + 1):
        if target.evaluate("el => document.activeElement === el"):
            focused = target.evaluate("""el => {
              const r = el.getBoundingClientRect(), s = getComputedStyle(el);
              const hit = document.elementFromPoint(r.x + r.width/2, r.y + r.height/2);
              return el.matches(':focus-visible') && s.outlineStyle !== 'none'
                 && parseFloat(s.outlineWidth) > 0 && s.outlineColor !== 'transparent'
                 && r.left >= 0 && r.top >= 0 && r.bottom <= innerHeight
                 && r.right <= innerWidth && hit && el.contains(hit);
            }""")
            check(focused, f"Focus obscured on {target}")
            return tabs
        page.keyboard.press("Tab")
    raise AssertionError(f"Failed to reach {target} by keyboard")


def keyboard_walk(page, width, blocked_link):
    page.set_viewport_size({"width": width, "height": 850})
    page.reload()
    evidence = button(page, "Evidence")
    expect(evidence).to_be_visible()
    page.evaluate("document.fonts.ready.then(() => true)")
    first = tab_to(page, evidence)
    page.keyboard.press("Enter")
    dialog = page.get_by_role("dialog", name="Evidence")
    expect(dialog).to_be_visible()
    check_width(page, f"Evidence at {width}")
    link = dialog.get_by_role("link", name="Open original").first
    second = tab_to(page, link)
    url = link.get_attribute("href")
    parsed = urlsplit(url)
    check(
        parsed.scheme == "https" and parsed.hostname in {"www.sec.gov", "ir.kaspi.kz"},
        "Unexpected original destination",
    )
    # Intercept the new tab at the browser boundary. No request reaches the issuer.
    blocked_link["expected"] = url.split("#")[0]
    with page.context.expect_page() as created:
        page.keyboard.press("Enter")
    popup = created.value
    expect(popup.locator("body")).to_have_text("Original link intercepted offline")
    check(
        blocked_link.pop("matched", None) == blocked_link.pop("expected"),
        "The second activation must target the selected original",
    )
    popup.close()
    page.keyboard.press("Escape")
    expect(dialog).not_to_be_visible()
    return {"width": width, "tab_presses": first + second, "activations": 2}


def export(page, label):
    with page.expect_download() as pending:
        button(page, label).click()
    download = pending.value
    check(download.suggested_filename.endswith(".md"), "Expected Markdown export")
    text = Path(download.path()).read_text("utf-8")
    check("https://www.sec.gov/" in text, "No source in export")
    return text


def review_check(page):
    private = "qa-" + uuid4().hex
    button(page, "Review").click()
    page.locator('textarea[name="thesis"]').fill(private + "-thesis")
    page.locator('textarea[name="reason"]').fill(private + "-reason")
    button(page, "Save assessment").click()
    expect(page.locator(".reviewed")).to_contain_text(private + "-reason")
    check(private not in export(page, "Export note"), "Default export leaked a private note")
    button(page, "Review · Reviewed").click()
    note = export(page, "Export with saved assessment")
    check(
        private + "-reason" in note and private + "-thesis" in note,
        "Explicit private export lacks the assessment",
    )
    button(page, "Close").click()
    return private


def replay_check(page, private):
    button(page, "Replay").click()
    slider = page.get_by_role("slider", name="Disclosure cutoff")
    expect(slider).to_be_visible()
    slider.focus()
    samples = []
    for step in range(WARM_SWITCHES + 2):  # discard a complete warm-up pair
        start = time.perf_counter()
        if step % 2 == 0:
            page.keyboard.press("Home")
            expect(page.get_by_text("No changes to compare")).to_be_visible()
        else:
            page.keyboard.press("End")
            expect(page.locator("h1")).to_be_visible()
        elapsed = (time.perf_counter() - start) * 1000
        if step >= 2:
            samples.append(elapsed)
        check(private not in page.locator("body").inner_text(), "Private note leaked into replay")
        check(
            button(page, "Review").count() == 0 and button(page, "Investigate").count() == 0,
            "Historical view has write controls",
        )
    p95 = sorted(samples)[math.ceil(0.95 * len(samples)) - 1]
    check(p95 < 2000, f"Replay p95 {p95:.1f}ms exceeds target")
    check(private not in export(page, "Export note"), "Private note in historical export")
    button(page, "Exit replay").click()
    expect(page.locator(".reviewed")).to_contain_text(private + "-reason")
    return {"warm_switches": len(samples), "p95_ms": round(p95, 2), "max_ms": round(max(samples), 2)}


def run(browser, url, portable):
    ctx = browser.new_context(
        viewport={"width": 1280, "height": 850}, reduced_motion="reduce", service_workers="block"
    )
    errors, blocked_link = [], {}
    origin = urlsplit(url)

    def guard(route):
        dest = urlsplit(route.request.url)
        if (dest.scheme, dest.netloc) == (origin.scheme, origin.netloc):
            if not portable or dest.path == origin.path:
                return route.continue_()
        if route.request.url == blocked_link.get("expected"):
            blocked_link["matched"] = route.request.url
            return route.fulfill(content_type="text/plain", body="Original link intercepted offline")
        errors.append(f"Unexpected request: {dest.scheme}://{dest.netloc}{dest.path}")
        return route.abort()

    ctx.route("**/*", guard)
    try:
        page = ctx.new_page()
        page.set_default_timeout(10000)
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.goto(url)
        expect(button(page, "Evidence")).to_be_visible()
        keyboard = [keyboard_walk(page, w, blocked_link) for w in (375, 1280)]
        button(page, "Investigate").click()
        expect(page.get_by_text("Alternative to test")).to_be_visible()
        live = button(page, "Ask local model")
        live_tested = False
        if live.count():
            live.click()
            expect(page.get_by_text("Local model", exact=True)).to_be_visible(timeout=60000)
            expect(page.get_by_text("Alternative to test")).to_be_visible()
            live_tested = True
        button(page, "Close").click()
        metrics = replay_check(page, review_check(page))
        button(page, "Sources").click()
        page.get_by_role("searchbox").fill("MELI")
        expect(page.locator("dialog article")).to_have_count(2)
        button(page, "Close").click()
        button(page, "Sources").click()
        for company in ("Kaspi.kz", "MercadoLibre"):
            page.get_by_role("checkbox", name=company).uncheck()
        button(page, "Close").click()
        expect(page.get_by_text("Your watchlist is empty")).to_be_visible()
        button(page, "Choose companies").click()
        page.get_by_role("checkbox", name="MercadoLibre").check()
        button(page, "Close").click()
        expect(page.locator("h1")).to_contain_text("Did payment volume grow 7.57% or 34.02%?")
        button(page, "Sources").click()
        page.get_by_role("checkbox", name="Kaspi.kz").check()
        button(page, "Close").click()
        expect(page.locator("h1")).to_contain_text("Did Kaspi’s take rate fall 8 bp or 2 bp?")
        for width in WIDTHS:
            page.set_viewport_size({"width": width, "height": 900})
            for tab in ("Research note", "Calculations", "Source trail"):
                button(page, tab).click()
                check_width(page, f"{tab} at {width}")
        check(not errors, errors)
        print(
            json.dumps(
                {
                    "mode": "portable" if portable else "server",
                    "browser": browser.version,
                    "host": platform.machine(),
                    "keyboard": keyboard,
                    "widths": WIDTHS,
                    "live_model_tested": live_tested,
                    "errors": errors,
                    **metrics,
                }
            ),
            flush=True,
        )
    finally:
        ctx.close()


if __name__ == "__main__":
    args = option_parser()
    with sync_playwright() as p:
        chromium = p.chromium.launch(executable_path=os.environ.get("CHROME_PATH"), args=["--disable-gpu"])
        try:
            run(chromium, args.html.resolve().as_uri(), True)
            if args.server:
                run(chromium, args.server, False)
        finally:
            chromium.close()
