"""
Fetch and test free Indian proxies for use with CDSCO scraping.

GitHub Actions runners are geoblocked from cdsco.gov.in. This module fetches
live Indian HTTP/HTTPS/SOCKS proxies from public sources (Proxifly on jsDelivr
CDN, ProxyScrape API), tests each against CDSCO itself with a short timeout,
and returns a working pool.

Requires PySocks (via requests[socks]) for socks4/socks5 proxies. Normalizes
to socks4a/socks5h so DNS resolution happens at the proxy end, not at the
GitHub runner (otherwise SOCKS proxy is pointless for geo-unblocking).
"""

import random
import urllib3
import requests
from concurrent.futures import ThreadPoolExecutor, as_completed


urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

PROXY_SOURCES = [
    # Proxifly: all protocols, country-filtered, updated every 5 min
    "https://cdn.jsdelivr.net/gh/proxifly/free-proxy-list@main/proxies/countries/IN/data.txt",
    # ProxyScrape: HTTP only, country=IN
    "https://api.proxyscrape.com/v2/?request=displayproxies&protocol=http&country=IN&format=textplain",
]

# Test against CDSCO itself: many Indian proxies can reach AWS (httpbin) but
# fail on government routing / NIC firewall. Only count proxies that actually
# work for our real target.
TEST_URL = "https://cdsco.gov.in"
TEST_TIMEOUT = 10
MAX_WORKERS = 40

DEFAULT_HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/131.0.0.0 Safari/537.36"
    )
}


def normalize_proxy(line):
    """Normalize a raw proxy line into a form `requests` + PySocks accepts."""
    line = line.strip()
    if not line or line.startswith("#"):
        return None
    if "://" not in line:
        return f"http://{line}"
    # Force remote DNS on the proxy side for SOCKS; otherwise GitHub runner
    # resolves cdsco.gov.in locally and the proxy gets an IP that's still
    # geoblocked.
    if line.startswith("socks5://"):
        return line.replace("socks5://", "socks5h://", 1)
    if line.startswith("socks4://"):
        return line.replace("socks4://", "socks4a://", 1)
    return line


def fetch_proxy_candidates():
    """Fetch raw proxy strings from all sources, de-duplicated and normalized."""
    candidates = set()
    for source in PROXY_SOURCES:
        try:
            r = requests.get(source, timeout=10)
            r.raise_for_status()
            for line in r.text.splitlines():
                proxy = normalize_proxy(line)
                if proxy:
                    candidates.add(proxy)
        except Exception as e:
            print(f"  proxy source failed: {source[:60]} ({e})")
    return list(candidates)


def test_proxy(proxy_url):
    """Return proxy_url if it can actually reach cdsco.gov.in, None otherwise."""
    try:
        r = requests.get(
            TEST_URL,
            headers=DEFAULT_HEADERS,
            proxies={"http": proxy_url, "https": proxy_url},
            timeout=TEST_TIMEOUT,
            verify=False,
        )
        # Minimal check: 200 OK with a non-trivial body (avoid blank/redirect pages)
        if r.status_code == 200 and len(r.text) > 500:
            return proxy_url
    except Exception:
        pass
    return None


def get_working_proxies(limit=25, test_max=350):
    """
    Fetch candidates and test them against CDSCO in parallel.
    Returns up to `limit` working proxies; stops early once reached.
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

    print(f"proxy: {len(working)}/{len(candidates)} tested OK against CDSCO")
    return working


def fetch_with_retry(url, headers=None, timeout=25, proxies_list=None,
                     max_attempts=15, stream=False):
    """
    GET `url` rotating through `proxies_list`. Dead proxies are removed from
    the list in place so subsequent calls don't retry them.
    """
    if not proxies_list:
        return requests.get(
            url, headers=headers, timeout=timeout,
            stream=stream, verify=False,
        )

    req_headers = {**DEFAULT_HEADERS, **(headers or {})}
    last_exc = None

    for attempt in range(1, max_attempts + 1):
        if not proxies_list:
            break
        proxy = random.choice(proxies_list)
        try:
            r = requests.get(
                url,
                headers=req_headers,
                timeout=timeout,
                stream=stream,
                verify=False,
                proxies={"http": proxy, "https": proxy},
            )
            r.raise_for_status()
            return r
        except Exception as e:
            last_exc = e
            # Evict dead proxy so other callers don't waste attempts on it
            if proxy in proxies_list:
                proxies_list.remove(proxy)

    raise last_exc or RuntimeError("All proxies failed during fetch")


if __name__ == "__main__":
    # Standalone smoke test
    working = get_working_proxies(limit=10, test_max=100)
    print(f"\n{len(working)} working:")
    for p in working[:5]:
        print(f"  {p}")
