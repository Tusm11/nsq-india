"""
Download every discovered/failed NSQ PDF. Verifies response is a PDF (CDSCO
sometimes returns HTML iframe wrappers). Flips row to 'downloaded' on success,
'failed' with error_message otherwise.

Uses Indian HTTP proxies when NSQ_USE_PROXIES=1 (set on GitHub Actions where
the runner is geo-blocked). Rotates through proxies on per-PDF failure.
"""

import hashlib
import os
import re
import sys
from pathlib import Path
from urllib.parse import urljoin

import requests
import psycopg2

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from proxy_helper import get_working_proxies, fetch_with_retry

DB_DSN = os.environ.get(
    "NSQ_DSN", "host=localhost port=5432 dbname=nsq user=nsq password=nsq"
)
USE_PROXIES = os.environ.get("NSQ_USE_PROXIES", "0") == "1"

PDF_DIR = Path("pdfs")
TIMEOUT = 60
REFERER = "https://cdsco.gov.in/opencms/opencms/en/Latest-Alerts/"

BROWSER_HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/131.0.0.0 Safari/537.36"
    ),
    "Accept": "application/pdf,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    "Accept-Language": "en-IN,en-GB;q=0.9,en;q=0.8",
    "Accept-Encoding": "gzip, deflate, br",
    "Referer": REFERER,
    "Upgrade-Insecure-Requests": "1",
    "Sec-Fetch-Dest": "document",
    "Sec-Fetch-Mode": "navigate",
    "Sec-Fetch-Site": "same-origin",
    "Sec-Fetch-User": "?1",
}


def target_path(source_type, source_period, url):
    folder = PDF_DIR / source_type
    folder.mkdir(parents=True, exist_ok=True)
    if source_period:
        name = f"{source_period.strftime('%Y-%m')}.pdf"
    else:
        name = f"{hashlib.sha256(url.encode()).hexdigest()[:12]}.pdf"
    return folder / name


def download_one(doc, proxies_list):
    r = fetch_with_retry(
        doc["url"],
        headers=BROWSER_HEADERS,
        timeout=TIMEOUT,
        proxies_list=proxies_list,
        max_attempts=5 if proxies_list else 1,
    )
    ct = r.headers.get("Content-Type", "").lower()
    # CDSCO's download_file_division.jsp returns an HTML iframe wrapper.
    if "pdf" not in ct:
        body = r.text
        if "html" in ct and "<iframe" in body.lower():
            m = re.search(r"""<iframe[^>]+src=['"]([^'"]+)['"]""", body, re.I)
            if not m:
                raise RuntimeError("iframe wrapper present but no src found")
            inner = urljoin(doc["url"], m.group(1))
            r = fetch_with_retry(
                inner,
                headers=BROWSER_HEADERS,
                timeout=TIMEOUT,
                proxies_list=proxies_list,
                max_attempts=5 if proxies_list else 1,
                stream=True,
            )
            ct = r.headers.get("Content-Type", "").lower()
            if "pdf" not in ct:
                raise RuntimeError(f"iframe target returned content-type: {ct}")
        else:
            raise RuntimeError(f"unexpected content-type: {ct}")

    path = target_path(doc["source_type"], doc["source_period"], doc["url"])
    hasher = hashlib.sha256()
    size = 0
    with path.open("wb") as f:
        for chunk in r.iter_content(chunk_size=8192):
            if not chunk:
                continue
            f.write(chunk)
            hasher.update(chunk)
            size += len(chunk)
    return path, hasher.hexdigest(), size


def main():
    conn = psycopg2.connect(DB_DSN)
    cur = conn.cursor()
    cur.execute("""
        SELECT id, source_type, title, url, source_period
        FROM source_documents
        WHERE status IN ('discovered', 'failed')
        ORDER BY source_period DESC NULLS LAST
    """)
    rows = cur.fetchall()
    print(f"download: {len(rows)} to fetch")

    proxies_list = None
    if USE_PROXIES and rows:
        proxies_list = get_working_proxies(limit=50, test_max=200)
        if not proxies_list:
            raise RuntimeError("No working Indian proxies found")

    for id_, source_type, title, url, period in rows:
        doc = {"source_type": source_type, "url": url, "source_period": period}
        try:
            path, sha, size = download_one(doc, proxies_list)
            cur.execute("""
                UPDATE source_documents
                SET status='downloaded', downloaded_at=now(),
                    local_path=%s, sha256=%s, file_size_bytes=%s,
                    error_message=NULL
                WHERE id=%s
            """, (str(path), sha, size, id_))
            print(f"  + {source_type:<14} {period}  {size/1024:>6.1f} KB")
        except Exception as e:
            cur.execute("""
                UPDATE source_documents
                SET status='failed', error_message=%s
                WHERE id=%s
            """, (str(e), id_))
            print(f"  ! {source_type:<14} {period}  FAIL: {str(e)[:60]}")
        conn.commit()
    conn.close()


if __name__ == "__main__":
    main()
