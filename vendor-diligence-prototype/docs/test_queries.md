# Sample Test Queries / Test Cases

Automated coverage lives in `tests/test_workflow.py` (9 tests, run with
`pytest tests/ -v`). This document lists **manual test queries** — CLI
commands and UI actions a reviewer can run themselves to sanity-check
the prototype's behavior, plus what to expect from each.

## CLI test cases

### 1. Full happy-path run, single vendor
```bash
python run_pipeline.py --vendor "Linear"
```
**Expect:** trace shows all 3 agents running in order, 7/7 sources
fetched successfully, brief confidence = High, `data/briefs/linear_brief.*`
written in all 3 formats.

### 2. Run for every demo vendor at once
```bash
python run_pipeline.py --all
```
**Expect:** 6 vendors processed sequentially (GitHub, GitLab, Postman,
Linear, Notion, Vercel), one `=== Running workflow for X ===` block per
vendor, no crashes even though Postman's source list is intentionally
missing a status page and a help-center page.

### 3. Category filter narrows sources correctly
```bash
python run_pipeline.py --vendor "Linear" --category security
```
**Expect:** Source Collection Agent logs "Classified and stored 1
source(s) after filtering to category 'security'" — only the trust page
survives the filter; the resulting brief should still be structured but
built from a single source.

### 4. Missing-evidence vendor is flagged, not guessed
```bash
python run_pipeline.py --vendor "Postman"
```
**Expect:** `Missing or Unclear Information` includes `support` and
`documentation` (Postman's demo source list has no `help_center` or
`status_page` URL). The brief must **not** contain any support/docs
claim — check `data/briefs/postman_brief.md` and confirm the Support
section literally says "No support or documentation availability
information found."

### 5. Unknown vendor name
```bash
python run_pipeline.py --vendor "Totally Fake Vendor Inc"
```
**Expect:** `[skip] 'Totally Fake Vendor Inc' not found in ...` — no
crash, no fabricated output for a vendor that isn't in the source file.

### 6. A source URL with no matching local fixture (simulates a fetch failure)
```bash
python -c "
from src.orchestrator import run_workflow
run = run_workflow('Ghost Vendor', ['https://ghost-vendor.example.com/security'],
                    product_category='Test', mode='local')
print(run.brief.review_flags)
print(run.brief.confidence_level)
"
```
**Expect:** review_flags includes a fetch-failure flag and a "no
security information found" flag; confidence_level = "Low". This
confirms fetch failures are surfaced, never silently skipped.

### 7. Live mode against a real reachable URL (needs real internet access)
```bash
python run_pipeline.py --vendor "Linear" --mode live
```
**Expect:** identical trace structure to local mode, but each step logs
"Fetching ... in 'live' mode" and performs a real HTTP GET. If a URL
returns a non-200 status or times out, that source is flagged the same
way a missing fixture is in test case 6 — the failure path is shared
code, not mode-specific.

## Streamlit UI test cases

### 8. Basic run and tab navigation
1. `streamlit run app.py`
2. Select "Notion" from the vendor dropdown.
3. Click **▶ Run workflow**.
4. Check all 4 tabs populate: Sources (7 URLs listed), Agent Trace
   (3 agents' worth of log lines), Extracted Evidence (7 expandable
   cards), Vendor Brief (confidence badge + all sections filled).

### 9. Editing sources before running
1. Select any vendor.
2. In the sidebar text box, delete all lines except the pricing URL.
3. Click **Run workflow**.
**Expect:** the brief's "Missing or Unclear Information" section lists
every tag except `pricing` (and possibly `product`, if the pricing page
text also matches product keywords).

### 10. Export buttons produce valid files
1. Run any vendor.
2. On the Vendor Brief tab, click **Download JSON**, **Download
   Markdown**, and **Download CSV**.
**Expect:** all three downloads succeed; the JSON opens as valid JSON;
the CSV opens in a spreadsheet with one data row; the Markdown renders
with proper headers when opened in any Markdown viewer.

### 11. Replay without re-running (idempotency check)
1. Run "GitHub".
2. Switch to another vendor in the dropdown, then switch back to
   "GitHub" **without** clicking Run again.
**Expect:** the last run's results stay visible (Streamlit session
state) rather than resetting to the "click Run workflow" placeholder —
confirms the UI supports "replay the workflow" (viewing a prior run)
distinctly from re-executing it.

## SQLite corpus test case

### 12. Query the consolidated corpus
```bash
python scripts/export_sqlite.py
python -c "
import sqlite3
conn = sqlite3.connect('data/vendor_corpus.sqlite')
print(conn.execute('SELECT vendor_name, tags FROM evidence WHERE tags LIKE \"%security%\"').fetchall())
"
```
**Expect:** returns evidence rows across multiple vendors, each with
source URL and vendor name intact — confirms the structured corpus is
queryable as a single SQLite file, not just per-vendor CSV/JSON.
