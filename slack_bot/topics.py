"\"\"\"기사 토픽 그룹핑 및 대표 기사 선택\"\"\""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from difflib import SequenceMatcher
from typing import List

from .news_fetcher import Article


SIMILARITY_THRESHOLD = 0.75


def _normalize(text: str) -> str:
    text = (text or "").lower()
    text = re.sub(r"[^0-9a-z가-힣\s]", " ", text)
    tokens = [tok for tok in text.split() if len(tok) > 1]
    return " ".join(tokens)


def _similarity(a: str, b: str) -> float:
    if not a or not b:
        return 0.0
    return SequenceMatcher(None, a, b).ratio()


@dataclass
class TopicGroup:
    representative: Article
    articles: List[Article] = field(default_factory=list)
    normalized_title: str = ""

    @property
    def topic_id(self) -> str:
        return self.representative.hash

    def add_article(self, article: Article, normalized_title: str) -> None:
        self.articles.append(article)
        if len(article.content) > len(self.representative.content):
            self.representative = article
            self.normalized_title = normalized_title


def group_articles(articles: List[Article]) -> List[TopicGroup]:
    groups: List[TopicGroup] = []

    for article in articles:
        norm_title = _normalize(article.title)
        matched_group: TopicGroup | None = None
        best_score = 0.0

        for group in groups:
            score = _similarity(norm_title, group.normalized_title)
            if score > best_score:
                best_score = score
                matched_group = group

        if matched_group and best_score >= SIMILARITY_THRESHOLD:
            matched_group.add_article(article, norm_title)
        else:
            groups.append(
                TopicGroup(
                    representative=article,
                    articles=[article],
                    normalized_title=norm_title,
                )
            )

    # 대표 기사가 긴 콘텐츠 순으로 정렬
    groups.sort(key=lambda g: len(g.representative.content), reverse=True)
    return groups


if __name__ == "__main__":
    # 간단한 수동 테스트
    sample = [
        Article(
            title="천안 스타트업타운 개관식 열려",
            link="http://example.com/1",
            published="",
            summary="",
            content="천안 스타트업타운이 정식 개관했다...",
            source="테스트",
            hash="hash1",
        ),
        Article(
            title="스타트업타운 천안에서 문 열어",
            link="http://example.com/2",
            published="",
            summary="",
            content="같은 행사 소식...",
            source="테스트",
            hash="hash2",
        ),
    ]
    grouped = group_articles(sample)
    print("그룹 수:", len(grouped))

