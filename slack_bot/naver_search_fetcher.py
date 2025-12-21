"""네이버 뉴스 검색 Open API 모듈

https://developers.naver.com/docs/serviceapi/search/news/news.md
"""

from __future__ import annotations

from typing import List

import requests

from .news_fetcher import Article, _get_article_hash
from . import config_bot


API_URL = "https://openapi.naver.com/v1/search/news.json"


def fetch_from_search(keyword: str, max_results: int = 20) -> List[Article]:
    """네이버 검색 Open API를 사용하여 뉴스 목록 수집 (최신순)"""
    results: List[Article] = []

    if not config_bot.NAVER_CLIENT_ID or not config_bot.NAVER_CLIENT_SECRET:
        print("  (NAVER_CLIENT_ID / NAVER_CLIENT_SECRET 미설정으로 네이버 검색 생략)")
        return results

    display = min(max_results, 100)  # 네이버 API 단일 호출 최대 100
    params = {
        "query": keyword,
        "display": display,
        "start": 1,
        "sort": "date",  # 최신순
    }
    headers = {
        "X-Naver-Client-Id": config_bot.NAVER_CLIENT_ID,
        "X-Naver-Client-Secret": config_bot.NAVER_CLIENT_SECRET,
    }

    resp = requests.get(API_URL, headers=headers, params=params, timeout=10)
    if resp.status_code != 200:
        print(f"  (네이버 API 오류: {resp.status_code} {resp.text[:100]})")
        return results

    data = resp.json()
    items = data.get("items", [])

    for item in items[:max_results]:
        title = item.get("title", "").replace("<b>", "").replace("</b>", "")
        link = item.get("link", "")
        summary = item.get("description", "").replace("<b>", "").replace("</b>", "")
        pubdate = item.get("pubDate", "")
        source = item.get("originallink") or "네이버뉴스"

        h = _get_article_hash(title, link)
        results.append(
            Article(
                title=title,
                link=link,
                published=pubdate,
                summary=summary,
                content=summary,
                source=f"네이버:{source}",
                hash=h,
            )
        )

    return results


if __name__ == "__main__":
    arts = fetch_from_search("충남콘텐츠진흥원", max_results=10)
    for a in arts:
        print(a.title, a.link)
