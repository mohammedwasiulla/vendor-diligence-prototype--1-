"""
Evidence Extraction Agent
==========================
Job: given a list of SourceRecord rows, fetch each page ONCE (either a
real single GET request, or a local fixture file for demo/offline
mode), extract clean text, tag it against the fixed TAGS vocabulary,
and produce an EvidenceRecord per source.

No page is fetched more than once per run. No JS rendering. No login
walls. If a page fails to fetch, that is recorded as a gap for the
Brief Review Agent to flag - it is never silently skipped.
"""

from datetime import date
from typing import List, Optional

from ..models import SourceRecord, EvidenceRecord
from ..extraction_utils import (
    fetch_live, fetch_local_fixture, html_to_clean_text,
    truncate_excerpt, tag_text, make_evidence_note,
)
from ..llm_hook import summarize_evidence, llm_available


class EvidenceExtractionAgent:
    name = "evidence_extraction_agent"

    def __init__(self, mode: str = "local", fixtures_dir: Optional[str] = None):
        """
        mode : "live"  -> real HTTP fetch via requests
               "local" -> read matching fixture file from fixtures_dir
        fixtures_dir : required if mode == "local"
        """
        assert mode in ("live", "local")
        self.mode = mode
        self.fixtures_dir = fixtures_dir

    def _fixture_path(self, source: SourceRecord) -> str:
        import re, os
        safe_vendor = re.sub(r"[^a-z0-9]+", "_", source.vendor_name.lower()).strip("_")
        safe_type = source.source_type
        return os.path.join(self.fixtures_dir, f"{safe_vendor}__{safe_type}.html")

    def run(self, sources: List[SourceRecord]) -> List[EvidenceRecord]:
        evidence = []
        for source in sources:
            if self.mode == "live":
                result = fetch_live(source.source_url)
            else:
                result = fetch_local_fixture(self._fixture_path(source))

            if not result.fetched_ok:
                evidence.append(EvidenceRecord(
                    vendor_name=source.vendor_name,
                    source_url=source.source_url,
                    source_type=source.source_type,
                    page_title="[FETCH FAILED]",
                    collected_text="",
                    date_collected=date.today().isoformat(),
                    tags=[],
                    evidence_note=f"Could not retrieve this page ({result.error}). "
                                   f"Flag for manual follow-up.",
                    extraction_method="none",
                    char_count=0,
                ))
                continue

            clean_text = html_to_clean_text(result.html)
            excerpt = truncate_excerpt(clean_text, max_chars=1200)
            tags = tag_text(excerpt)

            rule_based_note = make_evidence_note(excerpt, tags)
            method = "llm_assisted" if llm_available() else "rule_based"
            note = summarize_evidence(source.vendor_name, tags, excerpt, rule_based_note)

            evidence.append(EvidenceRecord(
                vendor_name=source.vendor_name,
                source_url=source.source_url,
                source_type=source.source_type,
                page_title=result.title or source.source_type,
                collected_text=excerpt,
                date_collected=date.today().isoformat(),
                tags=tags,
                evidence_note=note,
                extraction_method=method,
                char_count=len(excerpt),
            ))
        return evidence
