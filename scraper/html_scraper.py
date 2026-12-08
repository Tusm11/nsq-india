"""
Scrape the new CDSCO NSQ data endpoint at cdscoonline.gov.in.

Since 2025, CDSCO stopped publishing NSQ data as monthly PDFs and moved to
a filterable table at https://cdsco.gov.in/opencms/opencms/en/Notifications/nsq-drugs/,
which loads data from:

    GET https://cdscoonline.gov.in/CDSCO/filteredNsqDrugTable
        ?month=<Mmm-YYYY>&source=All&tab=nsq

One request per month (e.g. month=Jun-2025). source=All returns both CDSCO
Labs and State Lab rows. tab=nsq excludes spurious drugs.

NSQ data on this endpoint runs 2019-present. Pre-2019 data is still only
available as the old PDFs, so this scraper runs alongside the PDF pipeline
(not replacing it). Rows are written with source_type='cdsco_html_nsq';
the composite UNIQUE (source_type, source_period, s_no) key dedupes within
this source without conflicting with existing PDF rows.

Set NSQ_USE_PROXIES=1 when running from GitHub Actions (geo-blocked).
"""

import os
import re
import sys
from datetime import date, datetime

import psycopg2
from bs4 import BeautifulSoup
from psycopg2.extras import execute_batch

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from proxy_helper import get_working_proxies, fetch_with_retry

DATA_URL = "https://cdscoonline.gov.in/CDSCO/filteredNsqDrugTable"
REFERER  = "https://cdsco.gov.in/opencms/opencms/en/Notifications/nsq-drugs/"
HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                  "AppleWebKit/537.36 (KHTML, like Gecko) "
                  "Chrome/120.0.0.0 Safari/537.36",
    "Accept": "*/*",
    "Accept-Language": "en-US,en;q=0.9",
    "Referer": REFERER,
    "X-Requested-With": "XMLHttpRequest",
}

DB_DSN = os.environ.get(
    "NSQ_DSN", "host=localhost port=5432 dbname=nsq user=nsq password=nsq"
)
USE_PROXIES = os.environ.get("NSQ_USE_PROXIES", "0") == "1"
SOURCE_TYPE = "cdsco_html_nsq"

# Earliest year present on the HTML endpoint (older data stays on PDF side).
MIN_YEAR = 2019
MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun",
          "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]

INSERT_SQL = """
INSERT INTO nsq_alerts (
    source_period, source_url, source_type,
    s_no, product, brand_name, batch,
    mfg_date, exp_date, manufacturer,
    nsq_result, reporting_source, reported_by,
    reporting_month
) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
ON CONFLICT (source_type, source_period, s_no) DO UPDATE SET
    product          = EXCLUDED.product,
    brand_name       = EXCLUDED.brand_name,
    batch            = EXCLUDED.batch,
    mfg_date         = EXCLUDED.mfg_date,
    exp_date         = EXCLUDED.exp_date,
    manufacturer     = EXCLUDED.manufacturer,
    nsq_result       = EXCLUDED.nsq_result,
    reporting_source = EXCLUDED.reporting_source,
    reported_by      = EXCLUDED.reported_by,
    reporting_month  = EXCLUDED.reporting_month;
"""


def parse_reporting_month(s):
    """Parse 'Jun-2025', 'Oct 2026', 'October 2026' -> date (first of month)."""
    if not s:
        return None
    s = s.strip().replace("-", " ")
    for fmt in ("%b %Y", "%B %Y"):
        try:
            return datetime.strptime(s, fmt).date().replace(day=1)
        except ValueError:
            continue
    return None


def months_to_scrape(min_year=MIN_YEAR, until=None):
    """Yield 'Jun-2025' style strings from (min_year, Jan) through `until` (incl)."""
    if until is None:
        until = date.today()
    y = min_year
    m_idx = 0
    while (y, m_idx + 1) <= (until.year, until.month):
        yield f"{MONTHS[m_idx]}-{y}"
        m_idx += 1
        if m_idx == 12:
            m_idx = 0
            y += 1


def _clean(s):
    if s is None:
        return None
    s = re.sub(r"\s+", " ", str(s)).strip()
    return s or None


def parse_response(text, month_label):
    """
    CDSCO's filteredNsqDrugTable endpoint has returned an HTML table fragment
    in past captures. If they switch to JSON later, add that branch here.
    Returns list of row dicts.
    """
    text = text.strip()
    if not text:
        return []

    # JSON branch — DataTables shape: {"aaData": [...], "iTotalRecords": N}
    if text.startswith("[") or text.startswith("{"):
        import json
        data = json.loads(text)
        rows = data.get("aaData", data) if isinstance(data, dict) else data
        out = []
        for i, r in enumerate(rows, start=1):
            brand = _clean(r.get("str_brand_name"))
            # CDSCO uses the literal string "NA" to mean no brand
            if brand and brand.upper() == "NA":
                brand = None
            out.append({
                "s_no": i,                                    # positional (no s_no in payload)
                "product":          _clean(r.get("str_product_name")),
                "brand_name":       brand,
                "batch":            _clean(r.get("str_batch_no")),
                "mfg_date":         _clean(r.get("dt_manufacturing_date")),
                "exp_date":         _clean(r.get("dt_expiry_date")),
                "manufacturer":     _clean(r.get("str_manufactured_by")),
                "nsq_result":       _clean(r.get("str_nsq_result")),
                "reporting_source": _clean(r.get("str_reporting_source")),
                "reported_by":      _clean(r.get("str_reported_by_lab_or_state")),
                "reporting_month":  _clean(r.get("dt_reporting_month_year") or month_label),
            })
        return out

    # HTML branch — parse a <table> with the 10 known columns
    soup = BeautifulSoup(text, "html.parser")
    trs = soup.find_all("tr")
    out = []
    for tr in trs:
        cells = [_clean(td.get_text(" ", strip=True)) for td in tr.find_all("td")]
        if len(cells) < 10:
            continue  # header or malformed
        # Column order observed on the page:
        # S.No | Name of Product | Brand Name | Batch No | Mfg Date | Exp Date
        # | Manufactured By | NSQ Result | Reporting Source | Reporting by Lab/State
        # Some captures also show Reporting Month & Year as column 11.
        out.append({
            "s_no": _coerce_int(cells[0]),
            "product": cells[1],
            "brand_name": cells[2],
            "batch": cells[3],
            "mfg_date": cells[4],
            "exp_date": cells[5],
            "manufacturer": cells[6],
            "nsq_result": cells[7],
            "reporting_source": cells[8],
            "reported_by": cells[9],
            "reporting_month": cells[10] if len(cells) > 10 else month_label,
        })
    return out


def _coerce_int(v):
    if v is None:
        return None
    try:
        return int(re.sub(r"[^\d]", "", str(v)))
    except (ValueError, TypeError):
        return None


def row_to_tuple(row):
    period = parse_reporting_month(row.get("reporting_month"))
    return (
        period,
        REFERER,                           # source_url points at the viewable page
        SOURCE_TYPE,
        row.get("s_no"),
        row.get("product"),
        row.get("brand_name"),
        row.get("batch"),
        row.get("mfg_date"),
        row.get("exp_date"),
        row.get("manufacturer"),
        row.get("nsq_result"),
        row.get("reporting_source"),
        row.get("reported_by"),
        row.get("reporting_month"),
    )


def fetch_month(proxies, month_label):
    url = f"{DATA_URL}?month={month_label}&source=All&tab=nsq"
    r = fetch_with_retry(url, headers=HEADERS, proxies_list=proxies)
    if r is None or r.status_code != 200:
        print(f"html_scraper: {month_label} HTTP {getattr(r, 'status_code', '?')} — skip")
        return []
    return parse_response(r.text, month_label)


def run():
    proxies = get_working_proxies() if USE_PROXIES else None
    if USE_PROXIES:
        print(f"html_scraper: {len(proxies or [])} proxy candidate(s)", flush=True)

    all_tuples = []
    seen_months = 0
    for month_label in months_to_scrape():
        rows = fetch_month(proxies, month_label)
        seen_months += 1
        if not rows:
            continue
        tuples = [row_to_tuple(r) for r in rows if r.get("s_no") is not None]
        # Drop rows where we couldn't parse a period — they'd violate NOT NULL
        tuples = [t for t in tuples if t[0] is not None]
        all_tuples.extend(tuples)
        print(f"html_scraper: {month_label} -> {len(tuples)} row(s) "
              f"(running total {len(all_tuples)})", flush=True)

    if not all_tuples:
        print(f"html_scraper: no rows fetched across {seen_months} month(s)")
        return

    with psycopg2.connect(DB_DSN) as conn:
        with conn.cursor() as cur:
            execute_batch(cur, INSERT_SQL, all_tuples, page_size=200)
        conn.commit()

    print(f"html_scraper: upserted {len(all_tuples)} row(s) "
          f"across {seen_months} month(s) into nsq_alerts")


if __name__ == "__main__":
    run()
