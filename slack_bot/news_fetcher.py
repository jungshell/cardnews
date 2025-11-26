"""키워드 기반 뉴스 수집 모듈 (간단 버전)

기존 step1_news_collector.py 의 RSS 수집 로직을 가볍게 재사용합니다.
09시/17시 자동 실행에서 이 모듈만 호출하면 됩니다.
"""

from __future__ import annotations

import feedparser
import requests
from bs4 import BeautifulSoup
from dataclasses import dataclass
from datetime import datetime
from typing import List, Dict
import hashlib
import os

import config  # 기존 config.py 재사용 (RSS_FEEDS, NEWS_KEYWORDS 등)


@dataclass
class Article:
    title: str
    link: str
    published: str
    summary: str
    content: str
    source: str
    hash: str


def _get_article_hash(title: str, link: str) -> str:
    return hashlib.md5(f"{title}{link}".encode("utf-8")).hexdigest()


def _contains_keyword(text: str, keywords: List[str]) -> bool:
    t = (text or "").lower()
    return any(k.lower() in t for k in keywords)


def _fetch_article_content(link: str) -> str:
    """아주 단순한 본문 추출 (기존 로직 축소版)"""
    try:
        headers = {
            "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7)"
        }
        resp = requests.get(link, headers=headers, timeout=10)
        resp.encoding = "utf-8"
        soup = BeautifulSoup(resp.text, "html.parser")

        # 네이버/다음/연합뉴스 케이스 위주로 시도
        for selector in [
            "div#articleBodyContents",
            "div.article_view",
            "article.story-news.article",
            "article",
        ]:
            el = soup.select_one(selector)
            if el:
                # script 제거
                for s in el.find_all("script"):
                    s.decompose()
                text = el.get_text(" ", strip=True)
                if text:
                    return text
        return ""
    except Exception as e:
        print(f"본문 추출 실패: {link} ({e})")
        return ""


def fetch_articles(keywords: List[str] | None = None, max_per_feed: int | None = None) -> List[Article]:
    """RSS_FEEDS 에서 키워드에 맞는 기사만 수집해 Article 리스트로 반환"""
    if keywords is None:
        keywords = config.NEWS_KEYWORDS
    if max_per_feed is None:
        max_per_feed = config.MAX_ARTICLES_PER_FEED

    results: List[Article] = []

    print("=== 뉴스 수집 시작 ===")
    print("키워드:", ", ".join(keywords))

    for feed_name, feed_url in config.RSS_FEEDS.items():
        print(f"[{feed_name}] RSS 읽는 중...")
        try:
            # 일부 RSS 는 xml 헤더가 us-ascii 로 선언되어 있으나 UTF-8 콘텐츠가 섞여 있음
            # requests 로 먼저 받아서 UTF-8 로 강제 디코딩한 뒤 feedparser 에 전달한다.
            resp = requests.get(feed_url, timeout=10)
            resp.encoding = "utf-8"
            feed = feedparser.parse(resp.text)
        except Exception as e:
            print(f"  ❌ RSS 다운로드 실패: {e}")
            continue
        if feed.bozo and feed.bozo_exception:
            print(f"  ⚠️ RSS 파싱 오류: {feed.bozo_exception}")
            continue

        for entry in feed.entries[: max_per_feed]:
            title = entry.get("title", "")
            link = entry.get("link", "")
            published = entry.get("published", "")
            summary = entry.get("summary", "")

            h = _get_article_hash(title, link)
            content = _fetch_article_content(link) or summary

            # 제목/요약/본문 전체를 기준으로 키워드 검사
            full_text = " ".join([title or "", summary or "", content or ""])
            if not _contains_keyword(full_text, keywords):
                continue

            results.append(
                Article(
                    title=title,
                    link=link,
                    published=published,
                    summary=summary,
                    content=content,
                    source=feed_name,
                    hash=h,
                )
            )

        print(f"  ✅ {feed_name} 처리 완료 (수집 {len(results)}건 누적)")

    print(f"총 {len(results)}개 기사 수집")
    return results


if __name__ == "__main__":
    # 단독 실행 테스트용
    arts = fetch_articles()
    for a in arts[:5]:
        print("-", a.title)
