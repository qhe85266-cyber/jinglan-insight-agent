"""Discover candidate URLs using live search, independent of the fallback list."""

from concurrent.futures import ThreadPoolExecutor
from urllib.parse import urlsplit

from comparison import safe_url

PREFERRED_DOMAINS = {
    "dify": ("dify.ai",),
    "fastgpt": ("fastgpt.io", "fastgpt.cn"),
}
SEARCH_BACKENDS = "bing"


def search_urls(query):
    from ddgs import DDGS
    from ddgs.exceptions import DDGSException

    try:
        results = DDGS(timeout=7).text(query, max_results=7, backend=SEARCH_BACKENDS)
    except DDGSException:
        return []
    return [item["href"] for item in results if safe_url(item.get("href"))]


def belongs_to(url, domains):
    host = (urlsplit(url).hostname or "").lower()
    return any(host == domain or host.endswith("." + domain) for domain in domains)


def discover_sources(topic, name):
    domains = PREFERRED_DOMAINS.get(name.casefold(), ())
    queries = [f"{name} {topic} 产品 功能 工作流", f"{name} pricing 定价 商业模式"]
    for domain in domains:
        queries.extend((f"site:{domain} {name} 平台 工作流", f"site:{domain} {name} 定价 pricing"))
    with ThreadPoolExecutor(max_workers=4) as pool:
        results = list(pool.map(search_urls, queries))
    found = list(dict.fromkeys(url for group in results for url in group))
    if domains:
        found = [url for url in found if belongs_to(url, domains)]
    if not found:
        raise RuntimeError("NO_SEARCH_SOURCES")
    pricing = [url for url in found if any(term in urlsplit(url).path.lower()
                                           for term in ("pricing", "price", "plans"))]
    other = [url for url in found if url not in pricing]
    return pricing[:2] + other[:4]
