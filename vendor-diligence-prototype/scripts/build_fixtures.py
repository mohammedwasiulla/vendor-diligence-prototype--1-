"""
Builds local HTML fixture files under /fixtures used by the demo run in
"local" mode (see README - the sandbox this prototype was built in has
restricted outbound network access, so live scraping of real vendor
sites cannot be demonstrated end-to-end here).

All page text below is ORIGINAL wording written for this demo, describing
publicly known, general facts about each tool's category and offerings.
It is not copied from any vendor's actual site copy. In a real deployment,
the Evidence Extraction Agent's "live" mode replaces this fixture read
with an actual single HTTP GET + trafilatura/BeautifulSoup extraction of
the real page (see extraction_utils.fetch_live).

Run: python scripts/build_fixtures.py
"""

import os

FIXTURES_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "fixtures")
os.makedirs(FIXTURES_DIR, exist_ok=True)


def page(title, body):
    return f"<html><head><title>{title}</title></head><body>{body}</body></html>"


VENDORS = {
    "github": {
        "product_category": "Developer / DevOps productivity platform",
        "official_product_page": page(
            "GitHub - Code hosting and collaboration",
            "<h1>GitHub</h1><p>GitHub is a cloud-based platform for hosting Git repositories, "
            "reviewing code through pull requests, and automating software delivery. Core "
            "features include repositories, issues, pull requests, GitHub Actions for CI/CD, "
            "and Copilot for AI-assisted coding. Used by individual developers and large "
            "engineering organizations alike."),
        "pricing_page": page(
            "GitHub Pricing",
            "<h1>Plans</h1><p>GitHub offers a Free plan for individuals and open source projects, "
            "a Team plan billed per user per month, and an Enterprise plan with additional admin, "
            "security, and compliance controls billed annually per user. A free trial is available "
            "for paid tiers.</p>"),
        "security_trust_page": page(
            "GitHub Trust Center",
            "<h1>Security</h1><p>GitHub maintains a security program covering encryption of data "
            "in transit and at rest, regular third-party penetration testing, and a public bug "
            "bounty program. Enterprise customers can request SOC 2 Type II reports and review "
            "GitHub's compliance documentation. Two-factor authentication (2FA) and SSO via SAML "
            "are supported for account access control.</p>"),
        "privacy_policy": page(
            "GitHub Privacy Statement",
            "<h1>Privacy</h1><p>GitHub's privacy statement describes what personal data is "
            "collected (account information, usage data), how it is used, and user rights under "
            "frameworks such as GDPR and CCPA, including the ability to request data access, "
            "correction, or deletion. Data retention periods vary by data category.</p>"),
        "help_center": page(
            "GitHub Docs",
            "<h1>Documentation</h1><p>GitHub Docs provides getting-started guides, an API "
            "reference, and troubleshooting articles. Support channels include community "
            "discussions and a support ticket system for paid plans; response time targets "
            "differ by plan tier.</p>"),
        "integration_page": page(
            "GitHub Marketplace",
            "<h1>Integrations</h1><p>GitHub provides a REST API and GraphQL API, along with "
            "webhooks for event notifications. GitHub Marketplace lists third-party apps and "
            "GitHub Actions that connect with CI/CD, project management, and monitoring tools.</p>"),
        "status_page": page(
            "GitHub Status",
            "<h1>Status</h1><p>The GitHub status page reports real-time operational status "
            "across services (Git operations, Actions, Pages, API requests) and publishes "
            "incident history with post-incident summaries.</p>"),
    },
    "gitlab": {
        "product_category": "DevOps platform (source control, CI/CD)",
        "official_product_page": page(
            "GitLab - The DevOps Platform",
            "<h1>GitLab</h1><p>GitLab is a single application covering the software development "
            "lifecycle: source control, CI/CD pipelines, container registry, and security "
            "scanning. Available as a SaaS offering or self-managed on customer infrastructure.</p>"),
        "pricing_page": page(
            "GitLab Pricing",
            "<h1>Plans</h1><p>GitLab offers Free, Premium, and Ultimate tiers, priced per user "
            "per month, with differences in CI/CD minutes, advanced security scanning, and "
            "compliance features. Self-managed licensing is also available.</p>"),
        "security_trust_page": page(
            "GitLab Trust Center",
            "<h1>Security</h1><p>GitLab publishes information on its security program including "
            "SOC 2 Type II attestation, ISO 27001 certification, and a coordinated vulnerability "
            "disclosure / bug bounty program. Access control features include SSO and SAML "
            "for group-level authentication.</p>"),
        "privacy_policy": page(
            "GitLab Privacy Statement",
            "<h1>Privacy</h1><p>GitLab's privacy statement outlines categories of personal data "
            "processed, legal bases under GDPR, and data subject rights including access and "
            "erasure requests. A data processing addendum is available for enterprise customers.</p>"),
        "help_center": page(
            "GitLab Docs",
            "<h1>Documentation</h1><p>GitLab documentation includes user guides, an API "
            "reference, and administrator handbooks. Support is available through community "
            "forums for all users and a ticketed support portal for paid tiers.</p>"),
        "integration_page": page(
            "GitLab Integrations",
            "<h1>Integrations</h1><p>GitLab exposes a REST and GraphQL API and supports "
            "webhooks. Integrations exist for issue trackers, chat tools, and external CI/CD "
            "or security scanning tools.</p>"),
        "status_page": page(
            "GitLab Status",
            "<h1>Status</h1><p>GitLab.com publishes a public status page tracking uptime for "
            "core services and archives past incidents with root-cause summaries.</p>"),
    },
    "postman": {
        "product_category": "API development and testing platform",
        "official_product_page": page(
            "Postman - API Platform",
            "<h1>Postman</h1><p>Postman is a platform for designing, testing, and documenting "
            "APIs, used by individual developers and teams to build collections of API requests, "
            "run automated test suites, and mock API responses during development.</p>"),
        "pricing_page": page(
            "Postman Pricing",
            "<h1>Plans</h1><p>Postman offers a Free plan with usage limits, and paid Basic, "
            "Professional, and Enterprise plans billed per user per month with added "
            "collaboration, governance, and admin controls.</p>"),
        "security_trust_page": page(
            "Postman Trust Center",
            "<h1>Security</h1><p>Postman's trust center describes encryption practices, SOC 2 "
            "Type II reporting availability, and role-based access control. SSO is available on "
            "higher-tier plans for centralized authentication.</p>"),
        "privacy_policy": page(
            "Postman Privacy Policy",
            "<h1>Privacy</h1><p>Postman's privacy policy describes data collected through use "
            "of the platform, retention practices, and rights available to users under "
            "applicable privacy laws such as GDPR.</p>"),
        "help_center": page(
            "Postman Learning Center",
            "<h1>Documentation</h1><p>The Postman Learning Center provides tutorials, an API "
            "reference for the Postman API itself, and community Q&A. Support tickets are "
            "available for paying customers.</p>"),
        "integration_page": page(
            "Postman Integrations",
            "<h1>Integrations</h1><p>Postman integrates with CI/CD systems, API gateways, and "
            "offers its own public API along with webhooks for monitor and collection run "
            "notifications.</p>"),
        # deliberately no status page fixture for postman -> demonstrates a "missing" gap
    },
    "linear": {
        "product_category": "Software project / issue tracking tool",
        "official_product_page": page(
            "Linear - Issue tracking for software teams",
            "<h1>Linear</h1><p>Linear is an issue tracking and project management tool built "
            "for software teams, emphasizing speed, keyboard-driven workflows, and structured "
            "cycles for planning work.</p>"),
        "pricing_page": page(
            "Linear Pricing",
            "<h1>Plans</h1><p>Linear offers a Free plan for small teams, and paid Business and "
            "Enterprise plans billed per user per month, with Enterprise adding advanced "
            "security and admin controls.</p>"),
        "security_trust_page": page(
            "Linear Trust",
            "<h1>Security</h1><p>Linear's trust page states that data is encrypted in transit "
            "and at rest, and that the company undergoes regular third-party security "
            "assessments. SAML SSO is offered on the Enterprise plan.</p>"),
        "privacy_policy": page(
            "Linear Privacy Policy",
            "<h1>Privacy</h1><p>Linear's privacy policy describes what personal data is "
            "collected from users and workspace members and how long it is retained, along "
            "with data subject rights under GDPR for EU users.</p>"),
        "help_center": page(
            "Linear Docs",
            "<h1>Documentation</h1><p>Linear's documentation covers workspace setup, workflow "
            "configuration, and its API. Support is primarily through in-app chat and email; "
            "no formal SLA response times are published for lower tiers.</p>"),
        "integration_page": page(
            "Linear Integrations",
            "<h1>Integrations</h1><p>Linear provides a GraphQL API and webhooks, with built-in "
            "integrations for source control platforms, chat tools, and design tools.</p>"),
        "status_page": page(
            "Linear Status",
            "<h1>Status</h1><p>Linear publishes a status page showing current operational "
            "status and a history of past incidents.</p>"),
    },
    "notion": {
        "product_category": "Productivity / workspace and documentation tool",
        "official_product_page": page(
            "Notion - All-in-one workspace",
            "<h1>Notion</h1><p>Notion is a workspace application combining notes, documents, "
            "wikis, and lightweight project tracking in a single, flexible interface built "
            "around nested pages and databases.</p>"),
        "pricing_page": page(
            "Notion Pricing",
            "<h1>Plans</h1><p>Notion offers a Free plan for individuals, and paid Plus, "
            "Business, and Enterprise plans billed per member per month, with higher tiers "
            "adding advanced permissions and admin tools.</p>"),
        "security_trust_page": page(
            "Notion Security",
            "<h1>Security</h1><p>Notion's security page describes encryption of data at rest "
            "and in transit, SOC 2 Type II reporting availability for business customers, and "
            "support for SSO/SAML on higher-tier plans.</p>"),
        "privacy_policy": page(
            "Notion Privacy Policy",
            "<h1>Privacy</h1><p>Notion's privacy policy describes categories of personal data "
            "collected, use of that data, and user rights, including data export and deletion "
            "requests, under applicable privacy regulations.</p>"),
        "help_center": page(
            "Notion Help Center",
            "<h1>Documentation</h1><p>The Notion Help Center offers setup guides, template "
            "galleries, and an API reference. Community forums supplement official support; "
            "paid plans include access to priority support channels.</p>"),
        "integration_page": page(
            "Notion Integrations",
            "<h1>Integrations</h1><p>Notion offers a public API and a directory of third-party "
            "integrations for calendar, chat, and automation tools, along with webhooooks-style "
            "automations for connected apps.</p>"),
        "status_page": page(
            "Notion Status",
            "<h1>Status</h1><p>Notion maintains a public status page tracking uptime for its "
            "web, desktop, and API services with an incident history log.</p>"),
    },
    "vercel": {
        "product_category": "Cloud hosting / frontend deployment platform",
        "official_product_page": page(
            "Vercel - Frontend cloud platform",
            "<h1>Vercel</h1><p>Vercel provides hosting and deployment infrastructure for "
            "frontend web applications, with built-in CI/CD from Git, edge network delivery, "
            "and serverless function support.</p>"),
        "pricing_page": page(
            "Vercel Pricing",
            "<h1>Plans</h1><p>Vercel offers a Hobby plan free for personal projects, and paid "
            "Pro and Enterprise plans billed per member per month or via custom contract, with "
            "Enterprise adding SLAs and dedicated support.</p>"),
        "security_trust_page": page(
            "Vercel Trust Center",
            "<h1>Security</h1><p>Vercel's trust center references SOC 2 Type II reporting, "
            "encryption in transit and at rest, and a responsible disclosure / bug bounty "
            "program for reporting vulnerabilities.</p>"),
        "privacy_policy": page(
            "Vercel Privacy Policy",
            "<h1>Privacy</h1><p>Vercel's privacy policy describes personal data collected "
            "through the platform, sub-processor disclosures, and data subject rights under "
            "GDPR and CCPA.</p>"),
        "help_center": page(
            "Vercel Docs",
            "<h1>Documentation</h1><p>Vercel's documentation covers deployment guides, "
            "framework-specific configuration, and a CLI/API reference. Support is available "
            "via community Discord and a ticketed system for paid plans.</p>"),
        "integration_page": page(
            "Vercel Integrations",
            "<h1>Integrations</h1><p>Vercel offers a REST API and an integrations marketplace "
            "connecting CMS, analytics, and monitoring tools to deployed projects.</p>"),
        "status_page": page(
            "Vercel Status",
            "<h1>Status</h1><p>Vercel publishes a real-time status page for its build system, "
            "edge network, and API, along with historical incident reports.</p>"),
    },
}


def main():
    count = 0
    for vendor, pages in VENDORS.items():
        meta_keys = {"product_category"}
        for source_type, html in pages.items():
            if source_type in meta_keys:
                continue
            fname = f"{vendor}__{source_type}.html"
            with open(os.path.join(FIXTURES_DIR, fname), "w", encoding="utf-8") as f:
                f.write(html)
            count += 1
    print(f"Wrote {count} fixture files to {FIXTURES_DIR}")


if __name__ == "__main__":
    main()
