"""
Run loader.py on every status='downloaded' NSQ PDF and flip its row to 'processed'.
Failures are captured in error_message. Closes the discover -> download -> process chain.
"""

import os
import subprocess
import sys
import psycopg2
from pathlib import Path

DB_DSN = os.environ.get(
    "NSQ_DSN", "host=localhost port=5432 dbname=nsq user=nsq password=nsq"
)


def mark_failed(cur, id_, msg):
    cur.execute(
        "UPDATE source_documents SET status='failed', error_message=%s WHERE id=%s",
        (msg, id_),
    )


def main():
    conn = psycopg2.connect(DB_DSN)
    cur = conn.cursor()
    cur.execute("""
        SELECT id, source_type, source_period, local_path, title, url
        FROM source_documents
        WHERE status = 'downloaded'
        ORDER BY source_period ASC NULLS LAST
    """)
    rows = cur.fetchall()
    print(f"process:  {len(rows)} to process")

    for id_, source_type, period, local_path, title, url in rows:

        if not period:
            mark_failed(cur, id_, "missing source_period")
            conn.commit()
            print(f"  ! {source_type:<14} --        missing source_period")
            continue

        if not local_path or not Path(local_path).exists():
            mark_failed(cur, id_, f"local_path missing or deleted: {local_path}")
            conn.commit()
            print(f"  ! {source_type:<14} {period}  missing file")
            continue

        try:
            # Subprocess isolates loader crashes (bad PDF, OOM in pdfplumber)
            # from the orchestrator. The ~300ms per-PDF startup overhead is
            # irrelevant at this scale.
            # NSQ_DSN env var is inherited by the child, so loader.py uses the
            # same DB as we do.
            result = subprocess.run(
                [
                    sys.executable, "loader.py",
                    local_path,
                    period.strftime("%Y-%m-%d"),
                    "--source-type", source_type,
                    "--source-url", url,
                ],
                capture_output=True, text=True, timeout=120,
            )
            if result.returncode != 0:
                err = result.stderr.strip() or f"exit code {result.returncode}"
                raise RuntimeError(err)
            cur.execute("""
                UPDATE source_documents
                SET status='processed', processed_at=now(), error_message=NULL
                WHERE id=%s
            """, (id_,))
            # Try to pull the row count out of the loader's own message.
            import re as _re
            m = _re.search(r"Extracted (\d+) rows", result.stdout)
            n = m.group(1) if m else "?"
            print(f"  + {source_type:<14} {period}  {n:>4} rows")
        except Exception as e:
            mark_failed(cur, id_, str(e))
            print(f"  ! {source_type:<14} {period}  FAIL: {str(e)[:60]}")
        conn.commit()
    conn.close()


if __name__ == "__main__":
    main()
