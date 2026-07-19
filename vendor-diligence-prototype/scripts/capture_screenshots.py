"""
Uses Playwright to drive the locally running Streamlit app and capture
real screenshots of each tab for the README / deliverable.

Assumes `streamlit run app.py` is already serving on localhost:8501.
"""

import time
import os
from playwright.sync_api import sync_playwright

OUT_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "screenshots")
os.makedirs(OUT_DIR, exist_ok=True)
URL = "http://localhost:8501"


def main():
    with sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_page(viewport={"width": 1440, "height": 1000})
        page.goto(URL, timeout=30000)
        page.wait_for_timeout(3000)
        page.screenshot(path=os.path.join(OUT_DIR, "01_overview_sources_tab.png"), full_page=True)

        # select vendor "Linear" in sidebar select box
        try:
            page.get_by_test_id("stSelectbox").first.click()
            page.wait_for_timeout(500)
            page.get_by_text("Linear", exact=True).click()
            page.wait_for_timeout(1000)
        except Exception as e:
            print("vendor select step skipped:", e)

        # click Run workflow button (use the primary button test id, not text
        # search, since "Run workflow" also appears in placeholder captions)
        try:
            page.get_by_test_id("stBaseButton-primary").click()
            page.wait_for_timeout(2500)
        except Exception as e:
            print("run click failed:", e)

        page.screenshot(path=os.path.join(OUT_DIR, "02_after_run_sources_tab.png"), full_page=True)

        # Agent Trace tab
        try:
            page.get_by_role("tab", name="🔎 Agent Trace").click()
            page.wait_for_timeout(800)
            page.screenshot(path=os.path.join(OUT_DIR, "03_agent_trace_tab.png"), full_page=True)
        except Exception as e:
            print("trace tab failed:", e)

        # Extracted Evidence tab
        try:
            page.get_by_role("tab", name="🧩 Extracted Evidence").click()
            page.wait_for_timeout(800)
            expanders = page.locator("details")
            if expanders.count() > 0:
                expanders.first.click()
                page.wait_for_timeout(500)
            page.screenshot(path=os.path.join(OUT_DIR, "04_extracted_evidence_tab.png"), full_page=True)
        except Exception as e:
            print("evidence tab failed:", e)

        # Vendor Brief tab
        try:
            page.get_by_role("tab", name="📋 Vendor Brief").click()
            page.wait_for_timeout(1000)
            page.screenshot(path=os.path.join(OUT_DIR, "05_vendor_brief_tab.png"), full_page=True)
        except Exception as e:
            print("brief tab failed:", e)

        browser.close()
    print("Screenshots saved to", OUT_DIR)


if __name__ == "__main__":
    main()
