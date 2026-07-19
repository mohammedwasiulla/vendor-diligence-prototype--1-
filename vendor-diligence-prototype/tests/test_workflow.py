"""
Basic tests for the vendor due-diligence workflow.

Run with:  pytest -v
These use the bundled local HTML fixtures, so they run fully offline.
"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.agents.source_collection_agent import SourceCollectionAgent
from src.agents.evidence_extraction_agent import EvidenceExtractionAgent
from src.agents.brief_review_agent import BriefReviewAgent
from src.orchestrator import run_workflow, FIXTURES_DIR
from src.extraction_utils import guess_source_type, tag_text


def test_source_collection_classifies_types():
    agent = SourceCollectionAgent()
    urls = [
        "https://example.com/pricing",
        "https://example.com/security",
        "https://example.com",
    ]
    records = agent.run("Example Co", urls)
    types = {r.source_url: r.source_type for r in records}
    assert types["https://example.com/pricing"] == "pricing_page"
    assert types["https://example.com/security"] == "security_trust_page"
    assert types["https://example.com"] == "official_product_page"


def test_source_collection_category_filter():
    agent = SourceCollectionAgent()
    urls = ["https://example.com/pricing", "https://example.com/security"]
    records = agent.run("Example Co", urls, category_filter="security")
    assert len(records) == 1
    assert records[0].source_type == "security_trust_page"


def test_guess_source_type_defaults_to_product_page():
    assert guess_source_type("https://example.com/about") == "official_product_page"


def test_tag_text_matches_keywords():
    text = "This page describes our SOC 2 report and encryption practices."
    tags = tag_text(text)
    assert "security" in tags


def test_evidence_extraction_local_fixture_success():
    agent = SourceCollectionAgent()
    sources = agent.run("Linear", ["https://linear.app/trust"])
    extractor = EvidenceExtractionAgent(mode="local", fixtures_dir=FIXTURES_DIR)
    evidence = extractor.run(sources)
    assert len(evidence) == 1
    assert evidence[0].page_title != "[FETCH FAILED]"
    assert len(evidence[0].collected_text) > 0


def test_evidence_extraction_missing_fixture_flagged_not_dropped():
    agent = SourceCollectionAgent()
    sources = agent.run("NoSuchVendor", ["https://nosuchvendor.example.com/security"])
    extractor = EvidenceExtractionAgent(mode="local", fixtures_dir=FIXTURES_DIR)
    evidence = extractor.run(sources)
    assert len(evidence) == 1
    assert evidence[0].page_title == "[FETCH FAILED]"


def test_brief_review_flags_missing_core_categories():
    reviewer = BriefReviewAgent()
    brief = reviewer.run("Example Co", "Test category", evidence=[])
    assert brief.confidence_level == "Low"
    assert "security" in brief.missing_or_unclear
    assert any("security" in f for f in brief.review_flags)


def test_full_workflow_end_to_end_for_linear():
    urls = [
        "https://linear.app",
        "https://linear.app/pricing",
        "https://linear.app/trust",
        "https://linear.app/privacy",
        "https://linear.app/docs",
        "https://linear.app/integrations",
        "https://linearstatus.com",
    ]
    run = run_workflow("Linear", urls, product_category="Issue tracking", mode="local")
    assert run.brief is not None
    assert run.brief.confidence_level in ("High", "Medium", "Low")
    assert len(run.evidence) == len(urls)
    assert len(run.trace) > 0
    # every source-collection and evidence-extraction step should be logged
    agents_seen = {step["agent"] for step in run.trace}
    assert "source_collection_agent" in agents_seen
    assert "evidence_extraction_agent" in agents_seen
    assert "brief_review_agent" in agents_seen


def test_workflow_category_filter_reduces_sources():
    urls = ["https://linear.app/pricing", "https://linear.app/trust"]
    run = run_workflow("Linear", urls, product_category="Issue tracking",
                        category_filter="security", mode="local")
    assert len(run.sources) == 1
    assert run.sources[0].source_type == "security_trust_page"


if __name__ == "__main__":
    import pytest
    raise SystemExit(pytest.main([__file__, "-v"]))
