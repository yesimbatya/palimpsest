"""Browser acceptance for a built portable copy or a running server."""

import os, unittest
from pathlib import Path
from time import perf_counter


@unittest.skipUnless(os.getenv("PAL_DESK_TEST"), "set PAL_DESK_TEST for browser tests")
class DeskTest(unittest.TestCase):
    def test_workflow(self):
        from playwright.sync_api import sync_playwright

        with sync_playwright() as p:
            b = p.chromium.launch(executable_path=os.environ.get("CHROME_PATH"), args=["--disable-gpu"])
            page = b.new_page(viewport={"width": 1360, "height": 940})
            errors = []
            page.on("pageerror", lambda e: errors.append(str(e)))
            page.goto(os.getenv("PAL_DESK_TEST"))
            page.set_default_timeout(4000)
            page.locator("h1").wait_for()
            self.assertIn("1.09%", page.locator("main").inner_text())
            page.get_by_text("Evidence", exact=True).first.click()
            self.assertTrue(page.get_by_text("Open original", exact=False).count())
            page.get_by_role("button", name="Close", exact=True).click()
            page.get_by_role("button", name="MercadoLibre 2023FY").click()
            self.assertIn("34.02%", page.locator("main").inner_text())
            with page.expect_download() as event:
                page.get_by_role("button", name="Export note").click()
            self.assertIn("34.02", Path(event.value.path()).read_text())
            page.get_by_role("button", name="Replay").first.click()
            slider = page.locator("input[type=range]").first
            slider.focus()
            slider.press("Home")
            page.get_by_text("No changes to compare", exact=False).wait_for()
            slider.press("End")
            page.locator("h1").wait_for()
            for width in [375, 1280]:
                page.set_viewport_size(dict(width=width, height=890))
                self.assertLessEqual(page.evaluate("document.documentElement.scrollWidth"), width)
            self.assertFalse(errors, errors)
            b.close()
