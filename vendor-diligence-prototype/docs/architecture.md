# Architecture Note — Agent Roles

## Design principle

Three agents, one direction of data flow, no manager/planner agent, no
shared long-term memory, no autonomous loop. Each agent is a plain
Python class with one `run()` method: a list of typed records goes in,
a list of typed records comes out. This was a deliberate choice over
LangGraph/CrewAI-style graphs — for a 3-step linear pipeline, a custom
orchestrator (`src/orchestrator.py`, ~90 lines) is easier for a
non-technical reviewer to trust than a framework they'd have to learn to
audit.

```
 vendor name + URLs
        │
        ▼
┌────────────────────────┐
│ 1. Source Collection    │   in:  vendor name, list of URLs, optional category filter
│    Agent                │   out: SourceRecord[] (url, guessed source_type)
└────────────────────────┘
        │
        ▼
┌────────────────────────┐
│ 2. Evidence Extraction  │   in:  SourceRecord[]
│    Agent                │   out: EvidenceRecord[] (excerpt, tags, note, source_url)
└────────────────────────┘
        │
        ▼
┌────────────────────────┐
│ 3. Brief Review Agent   │   in:  EvidenceRecord[] for one vendor
│                          │   out: one VendorBrief
└────────────────────────┘
        │
        ▼
   structured brief (JSON / MD / CSV)
```

Every step also appends a plain-English line to a `trace` list
(`WorkflowRun.log()` in `orchestrator.py`), which is what powers the
**Agent Trace** tab in the Streamlit UI — a non-technical reviewer can
read exactly what happened without opening any code.

## Agent 1 — Source Collection Agent
`src/agents/source_collection_agent.py`

**Job:** turn a human-supplied list of public URLs into classified,
optionally-filtered `SourceRecord` rows.

- **Input:** vendor name, `List[str]` of URLs (from the sidebar text box
  or `data/sources/vendor_source_list.csv`), optional `category_filter`.
- **Output:** `SourceRecord` per URL, with a `source_type` guessed from
  the URL pattern (`/pricing` → `pricing_page`, `/security` →
  `security_trust_page`, etc. — see `guess_source_type()` in
  `extraction_utils.py`).
- **What it deliberately does not do:** it never crawls the web or adds
  a URL to a run that wasn't explicitly given to it. It has a
  `suggest_candidate_urls()` helper that proposes likely page paths for
  a domain (e.g. `example.com/security`), but those are **suggestions
  only** — a human has to add them to the approved list before they
  become part of a real run. This keeps the "public-source only, no
  aggressive scraping" boundary enforced at the code level, not just by
  policy.

## Agent 2 — Evidence Extraction Agent
`src/agents/evidence_extraction_agent.py`

**Job:** fetch each source page exactly once, extract clean text, tag
it, and produce one `EvidenceRecord` per source.

- **Input:** `SourceRecord[]`.
- **Output:** `EvidenceRecord` per source — vendor, URL, source type,
  page title, cleaned excerpt (capped at 1200 chars), date collected,
  matched tags, a 1–2 sentence evidence note, and which extraction
  method was used.
- **Fetch modes:** `local` (reads a bundled HTML fixture — used for the
  offline demo) or `live` (one real `requests.get()`, see
  `extraction_utils.fetch_live`).
- **Extraction chain:** trafilatura → BeautifulSoup → crude regex strip.
  Each step only runs if the previous one is unavailable or returns too
  little text, so a missing optional dependency never crashes the
  pipeline.
- **Tagging:** a fixed keyword dictionary (`TAG_KEYWORDS`, 8 tags:
  security, privacy, pricing, support, integrations, uptime,
  documentation, product) — not a machine-learning classifier. This is
  intentional: an ops lead can open the dict and see exactly why a page
  got tagged `security`.
- **Failure handling:** if a page can't be fetched, that produces an
  `EvidenceRecord` with `page_title = "[FETCH FAILED]"` — it is recorded
  and surfaced downstream as a review flag, never silently dropped.

## Agent 3 — Brief Review Agent
`src/agents/brief_review_agent.py`

**Job:** organize one vendor's evidence into the final structured brief,
check for coverage gaps, and assign a confidence level. This agent adds
zero new facts — it only reorganizes and flags what Agent 2 already
found.

- **Input:** `EvidenceRecord[]` for one vendor.
- **Output:** one `VendorBrief` — overview, category, sources used,
  security/privacy/support/integrations/pricing sections (each built
  from the evidence notes for that tag, with source URLs attached),
  `missing_or_unclear` (tags with zero evidence), `review_flags`
  (human-readable follow-ups), `evidence_snippets` (tag + note + source
  URL, for the "source-backed evidence" requirement), and
  `confidence_level`.
- **Confidence rule (fixed, not learned):**
  - **High** — security AND privacy both have evidence, plus ≥4 of 8
    tags covered overall, and zero fetch failures.
  - **Medium** — ≥3 tags covered, or some fetch failures occurred.
  - **Low** — <3 tags covered, or security/privacy is missing (a brief
    can never be rated High without both core trust categories present).
  A reviewer can read this rule in about ten seconds and know exactly
  why a given vendor got its rating — that was the design goal over a
  more "accurate" but opaque scoring model.

## Why not more agents (e.g. a manager/planner)?

The spec explicitly asks to avoid an over-complex hierarchy. With only
three sequential steps and no branching decisions that need arbitration
between agents, a manager agent would add an LLM call and a failure mode
without adding real capability. The orchestrator function *is* the
"manager" — it's just deterministic Python instead of an agent, which
makes it free to run and trivial to debug (step through it in a
debugger, or read the trace).
