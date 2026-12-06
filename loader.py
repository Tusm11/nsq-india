"""
NSQ loader — extracts rows from a CDSCO NSQ PDF and inserts into Postgres.

Usage:
    python loader.py <pdf_path> <source_period YYYY-MM-DD> [--source-url URL] [--source-type TYPE]

Minimal cleanup only: collapses whitespace and strips. No entity resolution,
no char-spacing fixes. ON CONFLICT DO NOTHING on (source_type, source_period, s_no).
"""

import argparse
import os
import re
import sys
from datetime import date

import pdfplumber
import psycopg2
from psycopg2.extras import execute_batch


# Expected column order in CDSCO NSQ tables.
COLUMNS = [
    "s_no",
    "product",
    "batch",
    "mfg_date",
    "exp_date",
    "manufacturer",
    "nsq_result",
    "reported_by",
]


def clean(value):
    """Collapse all whitespace to single spaces and strip. Return None for empty."""
    if value is None:
        return None
    s = re.sub(r"\s+", " ", str(value)).strip()
    return s or None


def parse_int(value):
    """Parse an integer from a possibly-messy cell. Return None if not parseable."""
    s = clean(value)
    if s is None:
        return None
    m = re.search(r"\d+", s)
    return int(m.group(0)) if m else None


def extract_rows(pdf_path):
    """Yield dicts of row data from the PDF."""
    with pdfplumber.open(pdf_path) as pdf:
        for page_num, page in enumerate(pdf.pages, start=1):
            tables = page.extract_tables() or []
            for table in tables:
                if not table:
                    continue
                for raw_row in table:
                    if not raw_row:
                        continue
                    # Skip header rows: first cell is not an integer.
                    s_no = parse_int(raw_row[0])
                    if s_no is None:
                        continue
                    # Pad/truncate to expected column count.
                    cells = list(raw_row) + [None] * (len(COLUMNS) - len(raw_row))
                    cells = cells[: len(COLUMNS)]
                    row = {col: clean(cell) for col, cell in zip(COLUMNS, cells)}
                    row["s_no"] = s_no
                    row["page"] = page_num
                    # Skip rows with no product (page-split artifacts, stray header fragments).
                    if not row.get("product"):
                        continue
                    yield row


def load(pdf_path, source_period, source_url, source_type, dsn):
    rows = list(extract_rows(pdf_path))
    if not rows:
        print("No rows extracted.", file=sys.stderr)
        return 0

    insert_sql = """
        INSERT INTO nsq_alerts (
            source_period, source_url, source_type,
            s_no, page, product, batch, mfg_date, exp_date,
            manufacturer, nsq_result, reported_by
        ) VALUES (
            %(source_period)s, %(source_url)s, %(source_type)s,
            %(s_no)s, %(page)s, %(product)s, %(batch)s, %(mfg_date)s, %(exp_date)s,
            %(manufacturer)s, %(nsq_result)s, %(reported_by)s
        )
        ON CONFLICT (source_type, source_period, s_no) DO NOTHING
    """

    params = [
        {
            "source_period": source_period,
            "source_url": source_url,
            "source_type": source_type,
            **row,
        }
        for row in rows
    ]

    with psycopg2.connect(dsn) as conn:
        with conn.cursor() as cur:
            execute_batch(cur, insert_sql, params, page_size=100)
            # rowcount on execute_batch isn't reliable; re-query inserted count.
            cur.execute(
                "SELECT COUNT(*) FROM nsq_alerts WHERE source_type = %s AND source_period = %s",
                (source_type, source_period),
            )
            total_for_period = cur.fetchone()[0]
    return len(rows), total_for_period


def parse_args():
    p = argparse.ArgumentParser(description="Load a CDSCO NSQ PDF into Postgres.")
    p.add_argument("pdf_path", help="Path to the NSQ PDF.")
    p.add_argument(
        "source_period",
        help="Period the PDF covers, as YYYY-MM-DD (use the first of the month).",
    )
    p.add_argument("--source-url", default=None, help="Original URL of the PDF, if known.")
    p.add_argument(
        "--source-type",
        default="cdsco_central",
        help="Source type label (default: cdsco_central).",
    )
    p.add_argument(
        "--dsn",
        default=os.environ.get(
            "NSQ_DSN", "host=localhost port=5432 dbname=nsq user=nsq password=nsq"
        ),
        help="Postgres DSN (or set NSQ_DSN env var).",
    )
    return p.parse_args()


def main():
    args = parse_args()
    # Validate source_period.
    try:
        date.fromisoformat(args.source_period)
    except ValueError:
        sys.exit(f"source_period must be YYYY-MM-DD, got: {args.source_period}")

    if not os.path.isfile(args.pdf_path):
        sys.exit(f"PDF not found: {args.pdf_path}")

    extracted, total = load(
        args.pdf_path,
        args.source_period,
        args.source_url,
        args.source_type,
        args.dsn,
    )
    print(
        f"Extracted {extracted} rows from {args.pdf_path}. "
        f"Total in DB for ({args.source_type}, {args.source_period}): {total}."
    )


if __name__ == "__main__":
    main()
