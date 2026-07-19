#!/usr/bin/env python3
"""
CLI runner for the Vendor Due-Diligence Research Workflow prototype.

Usage:
    python run_pipeline.py --all
    python run_pipeline.py --vendor "Linear"
    python run_pipeline.py --vendor "Linear" --category security
    python run_pipeline.py --all --mode live      # real fetch, needs internet + approved URLs

Reads data/sources/vendor_source_list.csv by default (override with --source-file).
Writes:
    data/sources/<vendor>_sources.csv
    data/collected/<vendor>_evidence.csv / .json
    data/briefs/<vendor>_brief.json / .md / .csv
"""

import argparse
import csv
import os
import sys
from collections import defaultdict

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from src.orchestrator import run_workflow, persist_run, brief_to_markdown, DATA_DIR
from src import storage


def load_source_file(path):
    vendors = defaultdict(list)
    categories = {}
    with open(path, newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for row in reader:
            vendors[row["vendor_name"]].append(row["source_url"])
            categories[row["vendor_name"]] = row.get("product_category", "Unknown")
    return vendors, categories


def main():
    parser = argparse.ArgumentParser(description="Run the vendor due-diligence research workflow.")
    parser.add_argument("--vendor", help="Run for a single vendor name (must exist in the source file).")
    parser.add_argument("--all", action="store_true", help="Run for every vendor in the source file.")
    parser.add_argument("--category", default=None,
                         help="Optional category filter: security, privacy, pricing, support, product, integrations, uptime")
    parser.add_argument("--mode", default="local", choices=["local", "live"],
                         help="local = read bundled fixtures (offline demo); live = real HTTP fetch of the URLs")
    parser.add_argument("--source-file", default=os.path.join(DATA_DIR, "sources", "vendor_source_list.csv"))
    args = parser.parse_args()

    if not args.vendor and not args.all:
        parser.error("pass --vendor NAME or --all")

    vendors, categories = load_source_file(args.source_file)

    targets = list(vendors.keys()) if args.all else [args.vendor]
    for name in targets:
        if name not in vendors:
            print(f"[skip] '{name}' not found in {args.source_file}")
            continue
        print(f"\n=== Running workflow for {name} ===")
        run = run_workflow(
            vendor_name=name,
            urls=vendors[name],
            product_category=categories[name],
            category_filter=args.category,
            mode=args.mode,
        )
        for step in run.trace:
            print(f"  [{step['timestamp']}] {step['agent']}: {step['message']}")

        persist_run(run)

        # also write a markdown brief and a flat CSV brief next to the JSON
        safe = name.lower().replace(" ", "_")
        md_path = os.path.join(DATA_DIR, "briefs", f"{safe}_brief.md")
        with open(md_path, "w", encoding="utf-8") as f:
            f.write(brief_to_markdown(run.brief))

        csv_path = os.path.join(DATA_DIR, "briefs", f"{safe}_brief.csv")
        storage.write_csv([run.brief.to_dict()], csv_path)

        print(f"  -> brief confidence: {run.brief.confidence_level}")
        print(f"  -> outputs written under data/sources, data/collected, data/briefs")


if __name__ == "__main__":
    main()
