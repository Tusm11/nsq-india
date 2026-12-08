"""
Discover CDSCO NSQ PDFs: scrape the alerts page, classify central vs state,
parse the period from each title, and insert new URLs into source_documents.
Already-seen URLs are skipped silently via ON CONFLICT (url) DO NOTHING.

Uses Indian HTTP proxies when NSQ_USE_PROXIES=1 (set on GitHub Actions where
the runner is geo-blocked from cdsco.gov.in).
"""

import os
import re
import sys
from datetime import datetime
from urllib.parse import urljoin

import requests
import psycopg2
from bs4 import BeautifulSoup

# Local import: proxy_helper lives next to this file
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from proxy_helper import get_working_proxies, fetch_with_retry

CDSCO_ALERTS_URL = "https://cdsco.gov.in/opencms/opencms/en/Alerts/"
DB_DSN = os.environ.get(
    "NSQ_DSN", "host=localhost port=5432 dbname=nsq user=nsq password=nsq"
)
USE_PROXIES = os.environ.get("NSQ_USE_PROXIES", "0") == "1"

NSQ_CENTRAL = re.compile(r"CDSCO\s+NSQ\s+ALERT.*?MONTH\s+OF\s+(\w+)[\s-]?(\d{4})", re.I)
NSQ_STATE = re.compile(r"STATE\s+NSQ\s+ALERT.*?MONTH\s+OF\s+(\w+)[\s-]?(\d{4})", re.I)
NSQ_OLD_DRUG_ALERT = re.compile(r"Drug\s+Alert\s+list\s+for\s+month\s+of\s+(\w+)[\s-]?(\d{4})", re.I)
NSQ_SPURIOUS = re.compile(r"(?:List\s+of\s+)?[Ss]purious\s+Drugs?.*?[Mm]onth\s+of\s+(\w+)[\s-]?(\d{4})", re.I)


def parse_month_year(month, year):
    for fmt in ("%B %Y", "%b %Y"):
        try:
            return datetime.strptime(f"{month} {year}", fmt).date()
        except ValueError:
            continue
    return None


def classify(title):
    if m := NSQ_CENTRAL.search(title):
        return "cdsco_central", parse_month_year(m.group(1), m.group(2))
    if m := NSQ_STATE.search(title):
        return "cdsco_state", parse_month_year(m.group(1), m.group(2))
    if m := NSQ_OLD_DRUG_ALERT.search(title):
        return "cdsco_historical", parse_month_year(m.group(1), m.group(2))
    if m := NSQ_SPURIOUS.search(title):
        return "cdsco_spurious", parse_month_year(m.group(1), m.group(2))
    return None, None


def parse_release_date(s):
    try:
        return datetime.strptime(s.strip(), "%Y-%b-%d").date()
    except (ValueError, AttributeError):
        return None


def iter_rows(html):
    soup = BeautifulSoup(html, "lxml")
    for row in soup.select("table tr"):
        cells = row.find_all("td")
        if len(cells) < 4:
            continue
        title = cells[1].get_text(" ", strip=True)
        source_type, source_period = classify(title)
        if not source_type:
            continue
        link = cells[3].find("a", href=True)
        if not link:
            continue
        yield {
            "title": title,
            "url": urljoin(CDSCO_ALERTS_URL, link["href"]),
            "release_date": parse_release_date(cells[2].get_text(strip=True)),
            "source_type": source_type,
            "source_period": source_period,
        }


def main():
    headers = {"User-Agent": "nsq-india-bot/0.1"}
    proxies_list = None

    if USE_PROXIES:
        # Over-sample: only need 1 working proxy for discover, but test 150 so
        # download.py (which runs next) has a pre-warmed pool.
        proxies_list = get_working_proxies(limit=50, test_max=150)
        if not proxies_list:
            raise RuntimeError("No working Indian proxies found")

    r = fetch_with_retry(
        CDSCO_ALERTS_URL,
        headers=headers,
        timeout=30,
        proxies_list=proxies_list,
        max_attempts=10 if proxies_list else 1,
    )

    conn = psycopg2.connect(DB_DSN)
    seen, new = 0, 0
    for doc in iter_rows(r.text):
        seen += 1
        cur = conn.cursor()
        cur.execute(
            """
            INSERT INTO source_documents
              (source_type, title, url, release_date, source_period, status)
            VALUES (%(source_type)s, %(title)s, %(url)s,
                    %(release_date)s, %(source_period)s, 'discovered')
            ON CONFLICT (url) DO NOTHING
            """,
            doc,
        )
        if cur.rowcount:
            new += 1
            print(f"  + {doc['source_type']:<14} {doc['source_period']}")
    conn.commit()
    conn.close()
    print(f"discover: {seen} seen, {new} new")


if __name__ == "__main__":
    main()
