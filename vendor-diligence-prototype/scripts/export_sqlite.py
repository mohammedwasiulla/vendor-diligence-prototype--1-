"""
Builds a single SQLite database consolidating the structured vendor
corpus (all evidence rows + all briefs across every vendor that has been
run). This satisfies the "CSV/JSON/SQLite" structured storage requirement
as one queryable file, in addition to the per-vendor CSV/JSON already
written by the pipeline.

Run after `python run_pipeline.py --all`:
    python scripts/export_sqlite.py

Produces: data/vendor_corpus.sqlite with two tables:
    evidence(vendor_name, source_url, source_type, page_title,
             collected_text, date_collected, tags, evidence_note,
             extraction_method, char_count)
    briefs(vendor_name, product_category, confidence_level,
           generated_date, missing_or_unclear, review_flags, brief_json)
"""

import json
import os
import sqlite3
import sys

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, BASE_DIR)
from src import storage

DATA_DIR = os.path.join(BASE_DIR, "data")
DB_PATH = os.path.join(DATA_DIR, "vendor_corpus.sqlite")


def main():
    if os.path.exists(DB_PATH):
        os.remove(DB_PATH)
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()

    cur.execute("""
        CREATE TABLE evidence (
            vendor_name TEXT,
            source_url TEXT,
            source_type TEXT,
            page_title TEXT,
            collected_text TEXT,
            date_collected TEXT,
            tags TEXT,
            evidence_note TEXT,
            extraction_method TEXT,
            char_count INTEGER
        )
    """)
    cur.execute("""
        CREATE TABLE briefs (
            vendor_name TEXT,
            product_category TEXT,
            confidence_level TEXT,
            generated_date TEXT,
            missing_or_unclear TEXT,
            review_flags TEXT,
            sources_used TEXT,
            brief_json TEXT
        )
    """)

    collected_dir = os.path.join(DATA_DIR, "collected")
    briefs_dir = os.path.join(DATA_DIR, "briefs")

    n_evidence, n_briefs = 0, 0

    for fname in sorted(os.listdir(collected_dir)):
        if not fname.endswith(".json"):
            continue
        rows = storage.read_json(os.path.join(collected_dir, fname)) or []
        for r in rows:
            cur.execute(
                "INSERT INTO evidence VALUES (?,?,?,?,?,?,?,?,?,?)",
                (r["vendor_name"], r["source_url"], r["source_type"], r["page_title"],
                 r["collected_text"], r["date_collected"], json.dumps(r["tags"]),
                 r["evidence_note"], r["extraction_method"], r["char_count"])
            )
            n_evidence += 1

    for fname in sorted(os.listdir(briefs_dir)):
        if not fname.endswith(".json"):
            continue
        b = storage.read_json(os.path.join(briefs_dir, fname))
        if not b:
            continue
        cur.execute(
            "INSERT INTO briefs VALUES (?,?,?,?,?,?,?,?)",
            (b["vendor_name"], b["product_category"], b["confidence_level"],
             b["generated_date"], json.dumps(b["missing_or_unclear"]),
             json.dumps(b["review_flags"]), json.dumps(b["sources_used"]),
             json.dumps(b))
        )
        n_briefs += 1

    conn.commit()
    conn.close()
    print(f"Wrote {n_evidence} evidence rows and {n_briefs} briefs to {DB_PATH}")


if __name__ == "__main__":
    main()
