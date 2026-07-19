"""
Utilities for turning a raw web page into a clean text excerpt plus tags.

Two fetch modes:
- "live"  : real HTTP GET via requests, cleaned with trafilatura
            (falls back to BeautifulSoup text extraction if trafilatura
            is not installed or returns nothing useful).
- "local" : reads a pre-saved HTML fixture from disk. Used for the demo
            data in this repo and useful in any environment (like this
            sandbox) with restricted outbound network access.

No page is ever fetched more aggressively than a single GET request.
There is no crawling, no JS rendering, and no bypassing of robots.txt /
paywalls / login screens - this is intentionally a "read the public page
once" tool, not a scraper.
"""

import os
import re
import time
from dataclasses import dataclass
from typing import Optional

from .models import TAGS

USER_AGENT = "VendorDueDiligenceResearchBot/0.1 (+internal-prototype; contact=ops-team)"
REQUEST_TIMEOUT = 15

# Simple, transparent keyword rules. This is intentionally NOT an ML
# classifier: for a first-pass ops tool, an auditable keyword map that a
# non-technical reviewer can read and edit beats a black-box model.
TAG_KEYWORDS = {
    "security": [
        "security", "encryption", "encrypted", "soc 2", "soc2", "iso 27001",
        "penetration test", "pen test", "vulnerability", "trust center",
        "data breach", "access control", "mfa", "2fa", "sso",
    ],
    "privacy": [
        "privacy policy", "personal data", "gdpr", "ccpa", "data subject",
        "data retention", "opt out", "opt-out", "do not sell",
        "personal information", "data processing",
    ],
    "pricing": [
        "pricing", "plan", "per month", "per user", "free tier", "billing",
        "subscription", "$", "/mo", "annual", "enterprise plan",
    ],
    "support": [
        "support", "help center", "contact us", "live chat", "ticket",
        "response time", "sla", "customer success",
    ],
    "integrations": [
        "integration", "api", "webhook", "connect", "zapier", "sdk",
        "marketplace", "plugin",
    ],
    "uptime": [
        "uptime", "status page", "incident", "downtime", "availability",
        "operational", "outage",
    ],
    "documentation": [
        "documentation", "docs", "developer guide", "api reference",
        "getting started", "tutorial", "changelog",
    ],
    "product": [
        "overview", "features", "product", "platform", "solution",
        "use case",
    ],
}

SOURCE_TYPE_HINTS = [
    ("security", "security_trust_page"),
    ("trust", "security_trust_page"),
    ("privacy", "privacy_policy"),
    ("terms", "terms_of_service"),
    ("pricing", "pricing_page"),
    ("plans", "pricing_page"),
    ("help", "help_center"),
    ("support", "help_center"),
    ("docs", "help_center"),
    ("integration", "integration_page"),
    ("status", "status_page"),
    ("blog", "blog_release_notes"),
    ("changelog", "blog_release_notes"),
]


def guess_source_type(url: str) -> str:
    low = url.lower()
    for hint, source_type in SOURCE_TYPE_HINTS:
        if hint in low:
            return source_type
    return "official_product_page"


def tag_text(text: str) -> list:
    """Return the list of TAGS whose keywords appear in the text."""
    low = text.lower()
    found = []
    for tag, keywords in TAG_KEYWORDS.items():
        if any(kw in low for kw in keywords):
            found.append(tag)
    return found or []


def clean_whitespace(text: str) -> str:
    text = re.sub(r"\r\n", "\n", text)
    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


def normalize_to_sentences(text: str) -> str:
    """Turn a line-broken extraction (titles/headers on their own line,
    no trailing punctuation) into proper sentence-punctuated prose, so
    downstream sentence-splitting (make_evidence_note) doesn't glue a
    page title/header onto the first real sentence.
    """
    lines = [ln.strip() for ln in text.split("\n") if ln.strip()]
    out = []
    for ln in lines:
        if not re.search(r"[.!?]\s*$", ln):
            ln = ln + "."
        out.append(ln)
    return " ".join(out)


def make_evidence_note(text: str, tags: list, max_len: int = 220) -> str:
    """Plain-language 1-2 sentence note. Rule-based by default.

    This picks the first sentence that contains a matched tag keyword
    (falls back to the first sentence overall) - a cheap, explainable
    stand-in for an LLM summary. See llm_hook.py for the optional
    LLM-assisted version.
    """
    sentences = re.split(r"(?<=[.!?])\s+", text)
    if not sentences:
        return text[:max_len]
    chosen = sentences[0]
    for s in sentences:
        low = s.lower()
        for tag in tags:
            if any(kw in low for kw in TAG_KEYWORDS.get(tag, [])):
                chosen = s
                break
    chosen = chosen.strip()
    if len(chosen) > max_len:
        chosen = chosen[:max_len].rsplit(" ", 1)[0] + "..."
    return chosen


@dataclass
class FetchResult:
    html: str
    title: str
    fetched_ok: bool
    method: str  # "live" or "local_fixture"
    error: Optional[str] = None


def fetch_local_fixture(fixture_path: str) -> FetchResult:
    if not os.path.exists(fixture_path):
        return FetchResult(html="", title="", fetched_ok=False,
                            method="local_fixture",
                            error=f"fixture not found: {fixture_path}")
    with open(fixture_path, encoding="utf-8") as f:
        html = f.read()
    title = _extract_title(html)
    return FetchResult(html=html, title=title, fetched_ok=True, method="local_fixture")


def fetch_live(url: str) -> FetchResult:
    try:
        import requests
    except ImportError:
        return FetchResult(html="", title="", fetched_ok=False, method="live",
                            error="requests not installed")
    try:
        resp = requests.get(url, headers={"User-Agent": USER_AGENT}, timeout=REQUEST_TIMEOUT)
        resp.raise_for_status()
        html = resp.text
        title = _extract_title(html)
        return FetchResult(html=html, title=title, fetched_ok=True, method="live")
    except Exception as e:
        return FetchResult(html="", title="", fetched_ok=False, method="live", error=str(e))


def _extract_title(html: str) -> str:
    m = re.search(r"<title[^>]*>(.*?)</title>", html, re.IGNORECASE | re.DOTALL)
    if m:
        return clean_whitespace(re.sub(r"<[^>]+>", "", m.group(1)))
    return ""


def html_to_clean_text(html: str) -> str:
    """Best-effort clean text extraction.

    Tries trafilatura first (better boilerplate removal), falls back to
    BeautifulSoup, falls back to a crude regex tag-strip so the pipeline
    never hard-fails just because an optional dependency is missing.
    """
    # 1. trafilatura
    try:
        import trafilatura
        extracted = trafilatura.extract(html, include_comments=False, include_tables=False)
        if extracted and len(extracted.strip()) > 40:
            return clean_whitespace(extracted)
    except ImportError:
        pass
    except Exception:
        pass

    # 2. BeautifulSoup
    try:
        from bs4 import BeautifulSoup
        soup = BeautifulSoup(html, "html.parser")
        for tag in soup(["script", "style", "nav", "footer", "header", "noscript", "title", "head"]):
            tag.decompose()
        text = soup.get_text(separator="\n")
        return normalize_to_sentences(clean_whitespace(text))
    except ImportError:
        pass
    except Exception:
        pass

    # 3. crude fallback
    text = re.sub(r"<[^>]+>", " ", html)
    return clean_whitespace(text)


def truncate_excerpt(text: str, max_chars: int = 1200) -> str:
    if len(text) <= max_chars:
        return text
    return text[:max_chars].rsplit(" ", 1)[0] + " [...]"
