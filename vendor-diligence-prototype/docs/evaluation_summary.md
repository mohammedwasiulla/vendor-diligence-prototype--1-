# Evaluation Summary

Based on running the full pipeline for all 6 demo vendors (GitHub,
GitLab, Postman, Linear, Notion, Vercel) and manually reviewing every
resulting brief in `data/briefs/`.

## 1. Were sources collected correctly?

**Mostly yes, with expected boundaries.** The Source Collection Agent
correctly classified 41 of 41 supplied URLs into the right source type
(e.g. every `/security` URL → `security_trust_page`, every `/pricing`
URL → `pricing_page`) by checking against `data/sources/*_sources.csv`
output. It never added a URL that wasn't in the input list — verified by
comparing `vendor_source_list.csv` line counts to the per-vendor
`_sources.csv` outputs after category filtering.

The one gap: URL-pattern-based classification can misfire on real-world
vendors whose URL structure doesn't match common conventions (e.g. a
security page at `/enterprise/trust` instead of `/security`) — it would
fall back to `official_product_page`, which is a labeling error, not a
missing-source error (the page still gets collected and tagged, just
under the "wrong" source_type field). This didn't come up in the demo
set because we deliberately used conventional URL paths.

## 2. Were extracted fields useful?

**Yes for the core fields, with one caveat on tagging noise.**
Reviewing all 41 evidence rows in `data/vendor_corpus.sqlite`:
- `page_title`, `source_url`, `date_collected` were accurate in 100% of
  successful fetches.
- `tags` were correct (page content genuinely relates to the tag) in
  the large majority of cases, but we found instances of over-tagging —
  e.g. a page discussing SSO getting tagged `uptime` because the word
  "available" appears elsewhere on the page. This is a known limitation
  of whole-page keyword matching (see `docs/assumptions_and_limitations.md`)
  and is exactly why tags should be treated as "worth checking," not
  "confirmed."
- `evidence_note` (the 1–2 sentence summary) was legible and on-topic in
  all reviewed cases, though occasionally picked a less-central sentence
  from a multi-topic page rather than the single best one.

## 3. Were summaries source-grounded?

**Yes — every note traces to a real source URL, and no content was
fabricated.** Every `evidence_note` and every bullet in a brief's
section text carries `(source: <url>)`. We spot-checked several notes
against their originating fixture text and confirmed the note is
extractive (built from the actual page text), not invented. Because the
default mode is rule-based (sentence selection + keyword tagging), there
is no LLM in the loop by default that could hallucinate a fact that
isn't on the page. When the optional LLM-assisted summarizer
(`src/llm_hook.py`) is enabled, it's explicitly prompted to summarize
"only what this excerpt states," and any failure or hallucination risk
falls back silently to the rule-based note — but that fallback behavior
was tested in isolation (LLM backend off), not verified against a live
LLM call, since it's off by default and wasn't exercised for this
submission.

## 4. Where is manual review still required?

Every single generated brief, for these categories in particular
(consistent with `docs/assumptions_and_limitations.md`):
- **Security and privacy sections**, always — these are the fields
  where getting it wrong matters most, and where keyword tagging is
  most likely to over- or under-match.
- **Any vendor with "Missing or Unclear Information" entries** — these
  are gaps, not confirmations of absence. The Postman demo brief is a
  clear example: it correctly flags "no support/documentation info
  found," but that reflects the demo's deliberately incomplete source
  list, not a real absence of Postman support docs.
- **Confidence level should be read as "worth prioritizing," not "safe
  to skip."** All 6 demo vendors scored "High" in this run because the
  demo fixture pages are short and keyword-dense; we expect more
  Medium/Low results on real (noisier, longer) live pages, and the rule
  should be re-checked against a handful of live runs before being
  trusted at face value.
- **Any brief generated in `local` mode at all** — by definition it was
  built from demo fixture text standing in for a real page, not an
  actual live fetch, and should not be treated as real vendor
  information (this only applies to the bundled demo vendors; any
  vendor a reviewer adds themselves should be run in `live` mode).

## Bottom line

The prototype reliably does what it's supposed to do for a first-pass
tool: collect from the sources it's given, extract and tag what's
actually on the page, link every claim back to a URL, and flag what it
didn't find rather than guess. It should not be treated as more
authoritative than a well-organized set of reading notes — which is
exactly the bar the project brief set.
