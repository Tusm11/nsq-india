"""
Orchestrator for both scraper pipelines.

Modes:
  --mode pdf   : discover -> download -> process (old monthly PDF alerts,
                 still used for pre-2019 backfill or CDSCO rollback)
  --mode html  : scrape the new /Notifications/nsq-drugs/ HTML endpoint
                 (2019-present, the primary source going forward)
  --mode all   : run html then pdf (default)

After scrapers, runs lab normalization (idempotent).
"""

import argparse
import os
import subprocess
import sys
from pathlib import Path

import psycopg2

HERE = Path(__file__).parent
PYTHON = sys.executable
DB_DSN = os.environ.get(
    "NSQ_DSN", "host=localhost port=5432 dbname=nsq user=nsq password=nsq"
)

PDF_STEPS = [
    HERE / "discover.py",
    HERE / "download.py",
    HERE / "process.py",
]

HTML_STEP = HERE / "html_scraper.py"

# Idempotent: re-matches every unresolved row against lab.aliases on every run.
# Uses whitespace-collapsed, alphanumeric-only comparison so character-spaced
# PDF extractions ("T e l a n g a n a") match canonical aliases.
# Kept in sync with sql/004_normalize_labs.sql.
NORMALIZE_SQL = """
UPDATE nsq_alerts a
SET lab_id = l.id
FROM lab l
CROSS JOIN LATERAL unnest(l.aliases) AS alias
WHERE a.lab_id IS NULL
  AND a.reported_by IS NOT NULL
  AND REGEXP_REPLACE(LOWER(a.reported_by), '[^a-z0-9]+', '', 'g')
      LIKE
      '%' || REGEXP_REPLACE(LOWER(alias), '[^a-z0-9]+', '', 'g') || '%';
"""


def normalize_labs():
    with psycopg2.connect(DB_DSN) as conn:
        with conn.cursor() as cur:
            cur.execute(NORMALIZE_SQL)
            print(f"normalize: {cur.rowcount} row(s) resolved")


def run_pdf():
    for script in PDF_STEPS:
        result = subprocess.run([PYTHON, str(script)])
        if result.returncode != 0:
            sys.exit(result.returncode)


def run_html():
    result = subprocess.run([PYTHON, str(HTML_STEP)])
    if result.returncode != 0:
        sys.exit(result.returncode)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--mode",
        choices=["pdf", "html", "all"],
        default="all",
        help="Which scraper(s) to run (default: all)",
    )
    args = parser.parse_args()

    if args.mode in ("html", "all"):
        run_html()
    if args.mode in ("pdf", "all"):
        run_pdf()

    normalize_labs()


if __name__ == "__main__":
    main()
