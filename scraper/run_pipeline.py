"""
Single-command orchestrator: discover -> download -> process -> normalize.
Fast/cheap stages first. Any stage that exits non-zero stops the pipeline.
"""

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

STEPS = [
    HERE / "discover.py",
    HERE / "download.py",
    HERE / "process.py",
]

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


def main():
    # Child scripts inherit NSQ_DSN from this process's env.
    for script in STEPS:
        result = subprocess.run([PYTHON, str(script)])
        if result.returncode != 0:
            sys.exit(result.returncode)
    normalize_labs()


if __name__ == "__main__":
    main()
