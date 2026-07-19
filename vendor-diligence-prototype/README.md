# Vendor Due-Diligence Research Workflow — Prototype

A controlled internal experiment that uses a small, 3-agent workflow to
collect, structure, and summarize **public** vendor due-diligence
information into a consistent first-pass research brief — for a human
operations reviewer to verify, not to replace them.

> ⚠️ **This is a first-pass internal research aid, not a decision tool.**
> It does not assign vendor risk scores, make procurement decisions, or
> represent legal, compliance, or security approval. Every brief this
> tool produces says so explicitly, and every fact it states is linked
> back to the public page it came from.

---

## 1. Why this exists

Vendor onboarding currently does this research by hand: someone opens
6–10 browser tabs per vendor, reads pricing/security/privacy/support
pages, and writes up notes in whatever format they personally prefer.
That's slow, inconsistent between reviewers, and security/privacy/support
details get missed. This prototype tests whether a small, transparent
agent workflow can make that first pass faster and more consistent —
while keeping every output traceable to a real public source and clearly
labeled as needing manual review.

## 2. Architecture — exactly 3 agents, no more

```
 ┌───────────────────────┐     ┌───────────────────────────┐     ┌────────────────────┐
 │ Source Collection      │     │ Evidence Extraction        │     │ Brief Review        │
 │ Agent                  │ --> │ Agent                      │ --> │ Agent                │
 │                        │     │                            │     │                     │
 │ classifies/filters the │     │ fetches each page ONCE,    │     │ checks coverage,    │
 │ URLs it's given; never │     │ extracts clean text, tags  │     │ flags gaps, assigns │
 │ crawls or invents URLs │     │ it against a fixed         │     │ explainable          │
 │ on its own              │     │ vocabulary                 │     │ confidence, writes   │
 │                        │     │                            │     │ the final brief      │
 └───────────────────────┘     └───────────────────────────┘     └────────────────────┘
```

This is deliberately **linear, custom Python orchestration** (see
`src/orchestrator.py`) — no manager/planner agent, no shared long-term
memory, no autonomous browsing loop. Each agent takes an explicit list
of records in, and returns an explicit list of records out. Every step
is logged in plain English into a `trace` so a non-technical reviewer
can see (and debug) exactly what happened, in the Streamlit UI's
**Agent Trace** tab.

| Agent | Input | Output | What it does NOT do |
|---|---|---|---|
| **Source Collection** | vendor name + a list of public URLs (human-supplied or from `data/sources/vendor_source_list.csv`) | `SourceRecord` rows (URL, guessed source type) | Never auto-adds a guessed URL to a run — `suggest_candidate_urls()` only proposes candidates for a human to confirm |
| **Evidence Extraction** | `SourceRecord` rows | `EvidenceRecord` rows (clean excerpt, tags, 1–2 sentence note, source URL) | Never fetches a page more than once; no JS rendering, no login bypass, no crawling beyond the given URL |
| **Brief Review** | `EvidenceRecord` rows for one vendor | one `VendorBrief` (per the required output schema) | Never adds facts the extraction agent didn't find; confidence is a fixed, readable rule — not a black-box score |

## 3. Repository layout

```
vendor-diligence-prototype/
├── app.py                       # Streamlit review interface
├── run_pipeline.py               # CLI runner (batch or single vendor)
├── requirements.txt
├── README.md                     # this file
│
├── src/
│   ├── models.py                 # SourceRecord / EvidenceRecord / VendorBrief schemas
│   ├── storage.py                # tiny CSV/JSON read-write helpers
│   ├── extraction_utils.py       # fetch (live/local), clean text, keyword tagging
│   ├── llm_hook.py               # OPTIONAL, OFF by default — see §6
│   ├── orchestrator.py           # wires the 3 agents together + trace logging
│   └── agents/
│       ├── source_collection_agent.py
│       ├── evidence_extraction_agent.py
│       └── brief_review_agent.py
│
├── scripts/
│   ├── build_fixtures.py         # generates the offline demo HTML fixtures
│   └── capture_screenshots.py    # Playwright script used to capture screenshots/*.png
│
├── fixtures/                     # local HTML "pages" for the 6 demo vendors (offline mode)
├── data/
│   ├── sources/vendor_source_list.csv   # pre-prepared vendor + public URL list (expected input)
│   ├── sources/<vendor>_sources.csv     # per-run: classified sources
│   ├── collected/<vendor>_evidence.{csv,json}   # per-run: structured evidence
│   └── briefs/<vendor>_brief.{json,md,csv}      # per-run: final brief, 3 export formats
│
├── sample_outputs/                # pre-generated example outputs (see §7)
├── screenshots/                   # real screenshots of the running app (see §8)
└── tests/test_workflow.py         # 9 unit/integration tests, offline, pytest
```

## 4. Quick start

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt

# CLI: run the whole workflow for every demo vendor, offline
python run_pipeline.py --all

# CLI: run one vendor, filtered to just security-related sources
python run_pipeline.py --vendor "Linear" --category security

# Streamlit review UI
streamlit run app.py
```

Outputs land under `data/sources/`, `data/collected/`, and `data/briefs/`
(JSON + CSV + Markdown per vendor). Nothing here requires an API key or
paid service — see §6.

## 5. Data mode: how "public-source research" actually runs here

**Expected input**, per the spec: a vendor name/list, plus either
pre-collected public URLs or a pre-prepared vendor source file. This repo
ships `data/sources/vendor_source_list.csv` — 6 vendors from the
**developer productivity tools** category (GitHub, GitLab, Postman,
Linear, Notion, Vercel), each with 5–7 real, public URL patterns
(product page, pricing, security/trust, privacy policy, help
center/docs, integrations, status page).

**Two fetch modes** (`--mode` flag / sidebar toggle):

- **`local` (default, used for all sample/demo output in this repo)** —
  reads a bundled local HTML fixture instead of making a real HTTP
  request. **This is a sandboxing/demo constraint, not a design
  choice**: the environment this prototype was built in has an
  outbound-network allowlist that does not include arbitrary vendor
  domains, so a real end-to-end scrape of github.com, notion.so, etc.
  could not be demonstrated live in that build environment. The fixture
  files (`fixtures/*.html`) contain **original text written for this
  demo**, describing general, publicly-known facts about each tool's
  category and offerings — not copied from any vendor's real site copy.
- **`live`** — a real, single `requests.get()` per URL, cleaned with
  `trafilatura` (falls back to BeautifulSoup, falls back to a crude
  regex strip if neither package is installed — the pipeline never
  hard-fails on a missing optional dependency). This is what you'd use
  once this is deployed somewhere with normal internet access, against
  a human-approved URL list. It still does exactly one GET per page —
  no crawling, no pagination-following, no JS rendering, no bypassing
  of access restrictions.

Switching to `live` mode requires no code changes — `python
run_pipeline.py --all --mode live` or the "live (real HTTP request)"
radio button in the Streamlit sidebar.

### Structured storage fields (per evidence row)

`vendor_name, source_url, source_type, page_title, collected_text,
date_collected, tags, evidence_note, extraction_method, char_count` —
matches the "vendor name / source URL / source type / page title /
collected text / date collected / key tags / evidence note" fields
requested in the spec. Tags are drawn from a fixed 8-item vocabulary:
`security, privacy, pricing, support, integrations, uptime,
documentation, product`.

### Vendor brief fields (per the required output schema)

Vendor overview & category · key public sources used · security & trust
info · privacy & data-handling references · support & documentation
availability · integrations/API availability · pricing/plan
availability · missing/unclear info · review flags · source-backed
evidence snippets · confidence level (High/Medium/Low) — plus a
standing disclaimer that this is a first-pass aid requiring manual
review.

**Confidence level** is a fixed, readable rule (not a model score), so a
reviewer can audit *why* a brief got its rating:
- **High** — evidence found for both security and privacy, plus ≥4 of
  the 8 tags overall, with zero fetch failures.
- **Medium** — evidence found for ≥3 tags, or some fetch failures
  occurred.
- **Low** — evidence found for <3 tags, or **both** security and
  privacy are missing (a brief is never rated High if core trust
  information wasn't found).

## 6. Cost-conscious by default — no API key required

The pipeline is **fully functional with zero external API calls**:
keyword-based tagging (`src/extraction_utils.py::TAG_KEYWORDS` — a
small, human-readable dict, easy for an ops lead to edit) and an
extractive "pick the most relevant sentence" evidence note.

`src/llm_hook.py` adds an **optional, off-by-default** LLM-assisted
summarizer for nicer prose, toggled with one environment variable:

```bash
export LLM_BACKEND=openai            # or: ollama (fully local, no API cost)
export OPENAI_API_KEY=sk-...         # only needed for the openai backend
python run_pipeline.py --all
```

If the call fails for any reason (no key set, network error, rate
limit), it silently falls back to the rule-based note that was already
computed — the pipeline never depends on this succeeding. Calls are
capped at ~1500 input characters and used only for short
summarization/structuring, never bulk page dumps.

## 7. Sample outputs

`sample_outputs/` contains real output from an actual run of this
pipeline (not hand-written):
- `linear_brief.json` / `.md` / `.csv` — a clean "High confidence" brief
- `linear_evidence_sample.json` — the structured evidence rows behind it
- `postman_brief_with_gaps_example.md` — deliberately demonstrates the
  gap-flagging behavior: the Postman demo source list has no status
  page and no help-center page, so the brief correctly lists
  `support` / `documentation` under **Missing or Unclear Information**.

Full output for all 6 demo vendors is also in `data/briefs/` after
running `python run_pipeline.py --all`.

## 8. Streamlit interface

`screenshots/` contains real screenshots (captured with Playwright
against the actual running app, not mockups) of:

1. `01_overview_sources_tab.png` — vendor picker + collected sources, before running
2. `02_after_run_sources_tab.png` — after clicking "Run workflow"
3. `03_agent_trace_tab.png` — the plain-English, per-agent step trace
4. `04_extracted_evidence_tab.png` — inspectable, source-linked evidence
5. `05_vendor_brief_tab.png` — final brief with High/Medium/Low badge, flags, and JSON/CSV/Markdown export buttons

The UI supports everything requested in the spec: select a vendor, view
collected sources, run or replay the workflow, see each agent's step,
inspect extracted evidence, view the final brief, export as
JSON/CSV/Markdown.

## 9. Known limitations (honest, on purpose)

- **Keyword tagging is simple by design.** It's a fixed, auditable
  dict — not an ML classifier — so a non-technical reviewer can open
  `TAG_KEYWORDS` and see exactly why something got tagged `security`.
  This means occasional over-tagging (e.g. a word like "available"
  triggering an `uptime` tag elsewhere on the same page) is possible.
  It's a first-pass aid, not a certified extraction system — this is
  exactly why every brief carries the "must be manually verified"
  disclaimer and links every claim back to its source URL.
- **Tagging happens per-page, not per-sentence**, so the evidence note
  shown for a tag is "a representative sentence from a page that
  matched that tag's keywords somewhere," not guaranteed to be the
  exact sentence that triggered the match.
- **The demo dataset uses local fixtures**, not live scrapes, for the
  reason explained in §5. The `live` mode code path is real and tested
  against `requests`, but wasn't exercised against real vendor domains
  in this build environment.
- **No retrieval/embeddings layer is wired in.** `requirements.txt`
  documents `sentence-transformers` / `faiss-cpu` / `chromadb` as
  optional additions if a team wants semantic search over a larger
  evidence corpus later — not needed for 5–8 vendors and a fixed tag
  vocabulary.

## 10. Explicit scope boundaries

This prototype does **not**, and is not intended to:
- make final procurement decisions
- assign an official vendor risk score
- claim legal, compliance, or security approval
- access private vendor portals or any non-public information
- crawl aggressively, follow pagination, or bypass access restrictions
- require any paid database or enterprise intelligence tool
- serve as a production procurement platform

Every generated brief restates this in its own disclaimer field.

## 11. Full documentation set (deliverables map)

| Deliverable requested | Where it is |
|---|---|
| Working Streamlit prototype | `app.py` — see §8 for screenshots |
| Python orchestration code | `src/orchestrator.py` + `src/agents/*.py` |
| Structured public-source vendor corpus (CSV/JSON/SQLite) | `data/sources/`, `data/collected/` (CSV+JSON per vendor); run `python scripts/export_sqlite.py` after `run_pipeline.py --all` to also get one queryable `data/vendor_corpus.sqlite` file with `evidence` and `briefs` tables |
| Sample outputs for ≥5 vendors | `sample_outputs/` — all 6 demo vendors (GitHub, GitLab, Postman, Linear, Notion, Vercel) in JSON + CSV + Markdown |
| README with setup/run instructions | this file |
| Architecture note (agent roles) | [`docs/architecture.md`](docs/architecture.md) |
| Assumptions & limitations note | [`docs/assumptions_and_limitations.md`](docs/assumptions_and_limitations.md) (§9/§10 below are the short version) |
| Sample test queries / test cases | [`docs/test_queries.md`](docs/test_queries.md) (plain-language) + `tests/test_workflow.py` (9 automated pytest cases) |
| Evaluation summary | [`docs/evaluation_summary.md`](docs/evaluation_summary.md) — sources collected correctly? fields useful? summaries source-grounded? where is manual review still required? |
| Screenshots / demo notes | `screenshots/*.png` (real, captured from the running app — see §8) |

## 12. Success criteria — how this prototype addresses each one

- **Runs locally on a standard laptop** — pure Python + Streamlit, no GPU, no external services required by default (§4, §6).
- **Simple, controlled, understandable agent structure** — exactly 3 agents, linear hand-off, no manager agent, no autonomous loop (§2, `docs/architecture.md`).
- **Public-source data from credible sources** — official product/pricing/security/privacy/docs/status pages only (§5); no scraping of private portals.
- **Structured, easy-to-review outputs** — fixed schemas in `src/models.py`, exported as CSV/JSON/Markdown/SQLite (§11).
- **Briefs include source references** — every section and every evidence snippet carries its source URL (§5, §7).
- **Missing/unclear info is flagged, not guessed** — `missing_or_unclear` + `review_flags` fields; the Postman sample deliberately demonstrates this (§7).
- **Streamlit interface usable by a non-technical reviewer** — plain-English agent trace, expandable evidence, one-click export (§8).
- **Low-cost, no heavy infrastructure** — zero API calls by default; optional LLM assist is off unless explicitly enabled (§6).
- **Assumptions/limitations/manual-review boundaries documented** — §9, §10, and `docs/assumptions_and_limitations.md` in full.
