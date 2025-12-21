"""다음 뉴스 검색 결과 크롤링 모듈

검색 URL 예:
https://search.daum.net/search?w=news&q=충남콘텐츠진흥원
"""

from __future__ import annotations

import time
import urllib.parse
from typing import List

import requests
from bs4 import BeautifulSoup

from .news_fetcher import Article, _get_article_hash


BASE_URL = "https://search.daum.net/search"
HEADERS = {
    "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7)"
}


def _build_url(query: str, page: int = 1) -> str:
    params = {
        "w": "news",
        "q": query,
        "p": str(page),
    }
    return f"{BASE_URL}?{urllib.parse.urlencode(params)}"


def fetch_from_search(keyword: str, max_results: int = 20) -> List[Article]:
    """다음 뉴스 검색에서 해당 키워드로 기사 목록 수집"""
    results: List[Article] = []
    page = 1

    while len(results) < max_results:
        url = _build_url(keyword, page=page)
        resp = requests.get(url, headers=HEADERS, timeout=10)
        resp.encoding = "utf-8"
        soup = BeautifulSoup(resp.text, "html.parser")

        # 기본 구조: ul.list_news > li
        items = soup.select("ul.list_news > li")
        # 구조 변경 대비: wrap_cont 기준으로 재시도
        if not items:
            items = soup.select("div.wrap_cont")

        if not items:
            print(f"  (다음 검색 결과 블록을 찾지 못했습니다: keyword={keyword}, page={page})")
            break

        for item in items:
            # 제목 링크 후보들
            a_tag = (
                item.select_one("a.tit_main")
                or item.select_one("a.f_link_b")
                or item.select_one("a.link_txt")
            )
            if not a_tag:
                continue
            title = a_tag.get_text(strip=True)
            link = a_tag.get("href")

            desc_tag = (
                item.select_one("div.cont_desc")
                or item.select_one("p.f_eb")
                or item.select_one("p.desc")
            )
            summary = desc_tag.get_text(" ", strip=True) if desc_tag else ""

            press_tag = item.select_one("a.cmt_info") or item.select_one("span.f_nb")
            source = press_tag.get_text(strip=True) if press_tag else "다음뉴스"

            h = _get_article_hash(title, link)

            results.append(
                Article(
                    title=title,
                    link=link,
                    published="",
                    summary=summary,
                    content=summary,
                    source=f"다음:{source}",
                    hash=h,
                )
            )

            if len(results) >= max_results:
                break

        page += 1
        time.sleep(1)

    return results


if __name__ == "__main__":
    arts = fetch_from_search("충남콘텐츠진흥원", max_results=10)
    for a in arts:
        print(a.title, a.link)
