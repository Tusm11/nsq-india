"""
Fetch and test free Indian proxies for use with CDSCO scraping.

GitHub Actions runners are geoblocked from cdsco.gov.in. This module
fetches live Indian HTTP proxies from public sources (Proxifly on jsDelivr
CDN, ProxyScrape API), tests each with a short timeout against a neutral
IP-echo endpoint, and returns a working pool.

Over-samples the fetch because free proxies are mostly dead. Expect
~5-15% success rate.
"""

import random
import requests
from concurrent.futures import ThreadPoolExecutor, as_completed


PROXY_SOURCES = [
    # Proxifly: updates every 5 min, served via jsDelivr CDN (fast, no rate limit)
    "https://cdn.jsdelivr.net/gh/proxifly/free-proxy-list@main/proxies/countries/IN/data.txt",
    # ProxyScrape: public API, country=IN filter, plain text IP:PORT
    "https://api.proxyscrape.com/v2/?request=displayproxies&protocol=http&country=IN&format=textplain",
]

TEST_URL = "https://httpbin.org/ip"
TEST_TIMEOUT = 5
MAX_WORKERS = 30


def fetch_proxy_candidates():
    """Fetch raw proxy strings from all sources, de-duplicated."""
    candidates = set()
    for source in PROXY_SOURCES:
        try:
            r = requests.get(source, timeout=10)
            r.raise_for_status()
            for line in r.text.splitlines():
                line = line.strip()
                if not line or line.startswith("#"):
                    continue
                # Normalize: ProxyScrape gives "ip:port", Proxifly gives "http://ip:port"
                if "://" not in line:
                    line = f"http://{line}"
                candidates.add(line)
        except Exception as e:
            print(f"  proxy source failed: {source[:60]} ({e})")
    return list(candidates)


def test_proxy(proxy_url):
    """Return proxy_url if working against TEST_URL, None if dead."""
    try:
        r = requests.get(
            TEST_URL,
            proxies={"http": proxy_url, "https": proxy_url},
            timeout=TEST_TIMEOUT,
        )
        if r.status_code == 200:
            return proxy_url
    except Exception:
        pass
    return None


def get_working_proxies(limit=50, test_max=150):
    """
    Fetch candidates, test them in parallel, return up to `limit` working proxies.
    Stops early once limit is reached.
    """
    candidates = fetch_proxy_candidates()
    print(f"proxy: {len(candidates)} candidates fetched")

    if not candidates:
        return []

    random.shuffle(candidates)
    candidates = candidates[:test_max]

    working = []
    with ThreadPoolExecutor(max_workers=MAX_WORKERS) as executor:
        futures = {executor.submit(test_proxy, p): p for p in candidates}
        for future in as_completed(futures):
            result = future.result()
            if result:
                working.append(result)
                if len(working) >= limit:
                    break

    print(f"proxy: {len(working)}/{len(candidates)} tested OK")
    return working


def fetch_with_retry(url, headers=None, timeout=30, proxies_list=None,
                    max_attempts=10, stream=False):
    """
    GET `url` trying up to `max_attempts` different proxies from `proxies_list`.
    If proxies_list is None or empty, falls back to direct connection.
    Returns the successful Response, or raises the last exception.
    """
    if not proxies_list:
        return requests.get(url, headers=headers, timeout=timeout, stream=stream)

    random.shuffle(proxies_list)
    last_exc = None
    for attempt, proxy in enumerate(proxies_list[:max_attempts], 1):
        try:
            r = requests.get(
                url,
                headers=headers,
                timeout=timeout,
                stream=stream,
                proxies={"http": proxy, "https": proxy},
            )
            r.raise_for_status()
            return r
        except Exception as e:
            last_exc = e
            if attempt < max_attempts:
                continue
    raise last_exc


if __name__ == "__main__":
    # Standalone smoke test
    working = get_working_proxies(limit=20, test_max=100)
    print(f"\nTop {min(5, len(working))} working proxies:")
    for p in working[:5]:
        print(f"  {p}")
