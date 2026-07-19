"""
Brief Review Agent
====================
Job: given a vendor's EvidenceRecord list, check coverage against the
fixed TAGS vocabulary, flag gaps, and assemble a single structured
VendorBrief. This agent does not fetch anything and does not add new
facts - it only organizes, checks, and flags what the Evidence
Extraction Agent already found.

Confidence level is a simple, explainable rule (not a model score):
- High   : evidence found for security, privacy, and >=4 of 8 tags total,
           with no fetch failures
- Medium : evidence found for at least 3 of 8 tags, or some fetch failures
- Low    : evidence found for <3 tags, or security/privacy both missing
"""

from datetime import date
from typing import List
from collections import defaultdict

from ..models import EvidenceRecord, VendorBrief, TAGS


CORE_TAGS = ["security", "privacy"]


class BriefReviewAgent:
    name = "brief_review_agent"

    def run(self, vendor_name: str, product_category: str,
            evidence: List[EvidenceRecord]) -> VendorBrief:

        by_tag = defaultdict(list)
        fetch_failures = 0
        sources_used = []

        for ev in evidence:
            if ev.page_title == "[FETCH FAILED]":
                fetch_failures += 1
                continue
            sources_used.append(ev.source_url)
            for tag in ev.tags:
                by_tag[tag].append(ev)

        def section_text(tag: str, empty_msg: str) -> str:
            items = by_tag.get(tag, [])
            if not items:
                return empty_msg
            seen, unique = set(), []
            for i in items:
                if i.source_url not in seen:
                    unique.append(i)
                    seen.add(i.source_url)
            return " ".join(f"- {i.evidence_note} (source: {i.source_url})" for i in unique[:3])

        security_txt = section_text(
            "security", "No security or trust-center information found in the collected sources.")
        privacy_txt = section_text(
            "privacy", "No privacy or data-handling information found in the collected sources.")
        # merge support+documentation for readability, de-duplicating items
        # that were tagged with both (common - a docs page often covers both)
        support_items = by_tag.get("support", [])
        doc_items = by_tag.get("documentation", [])
        merged = []
        seen_urls = set()
        for i in (support_items + doc_items):
            if i.source_url not in seen_urls:
                merged.append(i)
                seen_urls.add(i.source_url)
        if merged:
            support_txt = " ".join(f"- {i.evidence_note} (source: {i.source_url})" for i in merged[:3])
        else:
            support_txt = "No support or documentation availability information found."

        integrations_txt = section_text(
            "integrations", "No integration or API availability information found (may still exist; not confirmed in collected sources).")
        pricing_txt = section_text(
            "pricing", "No public pricing or plan information found in the collected sources.")

        missing = [t for t in TAGS if t not in by_tag]
        review_flags = []
        if fetch_failures:
            review_flags.append(f"{fetch_failures} source page(s) failed to fetch - retry manually.")
        for core in CORE_TAGS:
            if core not in by_tag:
                review_flags.append(f"No {core} information found - manual search recommended before proceeding.")
        if "uptime" in missing:
            review_flags.append("No public status/uptime page identified - confirm one exists if reliability matters for this use case.")
        if not by_tag:
            review_flags.append("No usable evidence extracted at all - re-check source URLs and fetch mode.")

        # --- confidence rule ---
        tags_covered = len(by_tag)
        has_core = all(t in by_tag for t in CORE_TAGS)
        if has_core and tags_covered >= 4 and fetch_failures == 0:
            confidence = "High"
        elif tags_covered >= 3 or fetch_failures > 0:
            confidence = "Medium"
        else:
            confidence = "Low"
        if not has_core:
            # never call it High if core trust info is missing
            confidence = "Low" if tags_covered < 3 else "Medium"

        evidence_snippets = [
            {"tag": tag, "source_url": ev.source_url, "note": ev.evidence_note}
            for tag, evs in by_tag.items() for ev in evs[:2]
        ]

        return VendorBrief(
            vendor_name=vendor_name,
            product_category=product_category,
            sources_used=sorted(set(sources_used)),
            security_and_trust=security_txt,
            privacy_and_data_handling=privacy_txt,
            support_and_documentation=support_txt,
            integrations_and_api=integrations_txt,
            pricing_and_plans=pricing_txt,
            missing_or_unclear=missing,
            review_flags=review_flags,
            evidence_snippets=evidence_snippets,
            confidence_level=confidence,
            generated_date=date.today().isoformat(),
        )
