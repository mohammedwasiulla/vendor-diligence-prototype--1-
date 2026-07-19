# Assumptions and Limitations

## Assumptions this prototype makes

1. **The reviewer supplies or approves the source URLs.** The Source
   Collection Agent classifies and (optionally) filters URLs given to
   it; it does not discover new vendor URLs on its own. We assumed the
   ops team already has a workflow for finding a vendor's official
   domain (this is the "shortlisted vendor" step that happens before
   this tool runs).
2. **Public pages are in English and reasonably well-formed HTML.** The
   extraction chain (trafilatura → BeautifulSoup → regex fallback) was
   not tested against heavily JS-rendered single-page apps, pages behind
   cookie-consent walls that block server-side rendering, or non-English
   content.
3. **One page = one topic, roughly.** Tagging assumes a security page is
   mostly about security, a pricing page is mostly about pricing, etc.
   Real pages that mix many topics (e.g. a single long "Trust & Legal"
   page covering security, privacy, and terms) will get multiple tags
   correctly, but the evidence note picked for each tag might come from
   a sentence that happens to contain a keyword rather than the single
   most relevant sentence — see "Known limitations" below.
4. **A fixed 8-tag vocabulary is enough for a first pass.** We assumed
   ops reviewers care primarily about security, privacy, pricing,
   support, integrations, uptime, documentation, and general product
   info — not a longer or more nuanced taxonomy. This is easy to extend
   (`TAGS` and `TAG_KEYWORDS` in `src/models.py` / `extraction_utils.py`)
   if reviewers want more categories.
5. **5–8 vendors per run is the target scale**, per the spec — the
   design (flat CSV/JSON/SQLite, no vector database, no queue) assumes
   this stays a bounded, occasional-use tool rather than a
   continuously-running crawler over hundreds of vendors.

## Known limitations

- **Keyword tagging, not semantic understanding.** `TAG_KEYWORDS` is a
  small, auditable dictionary, not an ML classifier. This means:
  - **False positives are possible.** A word like "available" appearing
    anywhere on a page can trigger the `uptime` tag even if the page
    isn't discussing uptime. We saw this in our own demo runs.
  - **Tagging happens per-page, not per-sentence**, so the "evidence
    note" attached to a tag is "a representative sentence from a page
    that matched that tag's keywords somewhere on the page" — not
    guaranteed to be the exact sentence that caused the match.
  - This is exactly why every brief carries a mandatory disclaimer and
    links every claim to its source URL — it's built to be **checked**,
    not trusted blindly.
- **The confidence-level rule is simple and may over-rate dense pages.**
  In our own demo run, all 6 sample vendors scored "High" confidence,
  because the demo fixture pages are short and information-dense (each
  page hits several tag keywords). Real vendor pages are often longer,
  noisier, and split across more sub-pages — we'd expect more Medium/Low
  ratings in practice. **This threshold should be recalibrated after a
  few real (live-mode) runs**, not trusted as-is from the demo data.
- **Demo data mode is offline, not live.** The bundled fixtures in
  `fixtures/` stand in for real pages because this build environment's
  network is sandboxed to a small domain allowlist that does not
  include arbitrary vendor sites. The `live` fetch path is implemented
  and unit-tested at the function level, but was not exercised against
  real vendor domains end-to-end before this submission. Fixture text
  was written originally for this demo — it was not scraped or copied
  from any real vendor's site.
- **No retrieval or embeddings layer.** For 5–8 vendors, full-text
  keyword matching over ~5-7 short pages per vendor is fast and
  sufficient. `requirements.txt` documents `sentence-transformers` /
  `faiss-cpu` / `chromadb` as optional if a team scales this up to a
  much larger source corpus later.
- **No de-duplication across near-identical pages.** If two source URLs
  for the same vendor contain overlapping content (e.g. a marketing page
  that repeats pricing info also found on the pricing page), both will
  surface similar evidence snippets rather than being merged.
- **No rate limiting or politeness delay between fetches in `live`
  mode.** For 5-8 vendors × ~7 pages this is a small number of requests,
  but a production deployment fetching many vendors on a schedule should
  add a delay between requests and respect `robots.txt`.

## Where manual review is required (always)

This tool is explicitly a **first-pass aid**. A human reviewer must, at
minimum:
- Verify every fact in the "Security and Trust" and "Privacy and
  Data-Handling" sections against the actual source page before relying
  on it for any decision — these are the categories most likely to
  matter for compliance and are exactly the categories the keyword
  tagger is most likely to get wrong (over- or under-match).
- Investigate every item under "Missing or Unclear Information" and
  every "Review Flag" — these are gaps the pipeline found, not
  confirmations that the information doesn't exist.
- Treat the "Confidence Level" as a rough triage signal (worth
  double-checking a Low-confidence vendor first), not a pass/fail
  determination.
- Never use this tool's output as the sole basis for a procurement,
  risk, or compliance decision — see the Scope Boundaries section of the
  README.
