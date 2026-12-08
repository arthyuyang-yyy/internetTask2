"""Small, polite crawler for the public SHU Undergraduate School notice list."""

from __future__ import annotations

import re
import time
from urllib.parse import urljoin, urlparse

import requests
from bs4 import BeautifulSoup


LIST_URL = "https://bksy.shu.edu.cn/index/tzgg.htm"
ALLOWED_HOST = "bksy.shu.edu.cn"
DATE_PATTERN = re.compile(
    r"(20\d{2})\s*[年./-]\s*(\d{1,2})\s*[月./-]\s*(\d{1,2})\s*日?"
)
EXCLUDED_LABELS = {
    "首页", "上页", "下页", "尾页", "下一页", "上一页", "首页上页", "尾页下页"
}


def categorize(title: str) -> str:
    """Assign a simple, explainable category from title keywords."""
    rules = {
        "课程与教学": ("课程", "选课", "教学", "学分", "培养", "考试", "成绩"),
        "竞赛与活动": ("竞赛", "比赛", "活动", "讲座", "论坛", "报名"),
        "奖助与评优": ("奖学金", "助学", "评优", "荣誉", "资助"),
        "出国与交流": ("出国", "交流", "留学", "交换", "访学"),
    }
    for category, keywords in rules.items():
        if any(keyword in title for keyword in keywords):
            return category
    return "其他通知"


def _to_iso_date(text: str) -> str | None:
    match = DATE_PATTERN.search(text)
    if not match:
        return None
    year, month, day = map(int, match.groups())
    try:
        return f"{year:04d}-{month:02d}-{day:02d}"
    except ValueError:
        return None


def _safe_notice_url(href: str, page_url: str) -> str | None:
    url = urljoin(page_url, href)
    parsed = urlparse(url)
    if parsed.scheme not in {"http", "https"} or parsed.hostname != ALLOWED_HOST:
        return None
    if not parsed.path.lower().endswith((".htm", ".html")):
        return None
    if parsed.path.rstrip("/").lower() in {"/", "/index/tzgg.htm", "/index.htm"}:
        return None
    return url


def _notice_from_anchor(anchor, page_url: str) -> dict | None:
    title = " ".join(anchor.get_text(" ", strip=True).split())
    href = anchor.get("href", "").strip()
    if len(title) < 6 or title in EXCLUDED_LABELS:
        return None
    url = _safe_notice_url(href, page_url)
    if not url:
        return None

    # On the list page, the publication date is usually next to the title.
    parent_text = anchor.parent.get_text(" ", strip=True) if anchor.parent else title
    published_at = _to_iso_date(parent_text)
    return {
        "title": title,
        "url": url,
        "published_at": published_at,
        "category": categorize(title),
    }


def _pagination_urls(soup: BeautifulSoup, current_url: str) -> list[str]:
    """Pick only same-section pages linked by pagination controls."""
    urls = []
    for anchor in soup.find_all("a", href=True):
        label = " ".join(anchor.get_text(" ", strip=True).split())
        parent_class = " ".join(anchor.parent.get("class", [])) if anchor.parent else ""
        looks_like_pager = (
            label.isdigit()
            or label in {"下页", "下一页", "尾页", "上页", "上一页"}
            or "page" in parent_class.lower()
            or "pager" in parent_class.lower()
        )
        if not looks_like_pager:
            continue
        candidate = urljoin(current_url, anchor["href"])
        parsed = urlparse(candidate)
        if parsed.hostname == ALLOWED_HOST and parsed.path.lower().endswith((".htm", ".html")):
            if candidate != current_url and candidate not in urls:
                urls.append(candidate)
    return urls


def crawl_notices(max_pages: int = 1) -> list[dict]:
    """Read up to ``max_pages`` public list pages and return deduplicated notices."""
    max_pages = max(1, min(int(max_pages), 3))
    session = requests.Session()
    session.headers.update(
        {
            "User-Agent": "InternetTask2StudentProject/1.0 (educational, polite crawler)",
            "Accept": "text/html,application/xhtml+xml",
        }
    )

    queue = [LIST_URL]
    visited: set[str] = set()
    results: dict[str, dict] = {}

    while queue and len(visited) < max_pages:
        page_url = queue.pop(0)
        if page_url in visited:
            continue
        response = session.get(page_url, timeout=15)
        response.raise_for_status()
        response.encoding = response.apparent_encoding or response.encoding
        soup = BeautifulSoup(response.text, "html.parser")
        visited.add(page_url)

        for anchor in soup.find_all("a", href=True):
            notice = _notice_from_anchor(anchor, page_url)
            if notice:
                results[notice["url"]] = notice

        for page in _pagination_urls(soup, page_url):
            if page not in visited and page not in queue and len(visited) + len(queue) < max_pages:
                queue.append(page)
        if queue and len(visited) < max_pages:
            time.sleep(1.0)

    return sorted(
        results.values(),
        key=lambda notice: (notice["published_at"] or "", notice["title"]),
        reverse=True,
    )
