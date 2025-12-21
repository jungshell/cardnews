"""09시/17시에 호출되는 메인 잡

- 키워드 기반으로 뉴스 수집
- (지금은) 간단히 제목/요약 리스트를 Slack DM 으로 전송
- 이후 단계에서: 요약/토픽 그룹핑/카드뉴스 연동 추가 예정
"""

from __future__ import annotations

import argparse
from typing import List
from datetime import datetime

import config  # 기존 키워드 목록 사용
from . import config_bot
from . import slack_client
from . import topics
from . import naver_search_fetcher
from . import storage


def build_blocks_for_topics(groups: List[topics.TopicGroup]) -> List[dict]:
    """토픽 그룹 리스트를 Slack Block Kit 형식으로 변환"""
    blocks: List[dict] = []

    for idx, group in enumerate(groups, start=1):
        rep = group.representative
        header = {
            "type": "section",
            "text": {
                "type": "mrkdwn",
                "text": f"*{idx}. {rep.title}*"
                        f"\n<{rep.link}|원문 보기>  |  관련 기사 {len(group.articles)}건"
            }
        }
        summary_text = rep.summary or (rep.content[:200] + "...")
        summary = {
            "type": "section",
            "text": {
                "type": "mrkdwn",
                "text": summary_text
            }
        }
        # 카드뉴스 생성 버튼 (추후 버튼 서버에서 처리)
        actions = {
            "type": "actions",
            "elements": [
                {
                    "type": "button",
                    "text": {"type": "plain_text", "text": "카드뉴스 만들기"},
                    "style": "primary",
                    "value": group.topic_id,
                    "action_id": "create_cardnews",
                }
            ],
        }
        divider = {"type": "divider"}
        blocks.extend([header, summary, actions, divider])

    if blocks and blocks[-1].get("type") == "divider":
        blocks.pop()
    return blocks


def run_digest(time_slot: str) -> None:
    """09 또는 17 타임슬롯용 요약 작업"""
    print(f"=== Slack 뉴스 다이제스트 실행 (time_slot={time_slot}) ===")

    if not config_bot.validate_slack_config():
        return

    # 1. 뉴스 수집 (네이버 검색 Open API 기반)
    articles = []
    for kw in config.NEWS_KEYWORDS:
        print(f"[네이버 검색] '{kw}' 수집 중...")
        before = len(articles)
        articles.extend(naver_search_fetcher.fetch_from_search(kw, max_results=10))
        print(f"  └ 네이버 수집 증가: {len(articles) - before}건")
    if not articles:
        print("⚠️ 수집된 기사가 없습니다.")
        keywords_text = ", ".join(config.NEWS_KEYWORDS)
        slack_client.send_dm_to_user(
            text=f"[{time_slot}시 자동 요약] '{keywords_text}' 키워드로 새 기사를 찾지 못했습니다."
        )
        return

    # 2. 토픽 그룹핑
    grouped = topics.group_articles(articles)
    if not grouped:
        print("⚠️ 토픽 그룹핑 결과가 없습니다.")
        return

    # 3. 오늘 날짜 + 타임슬롯 기준으로 이미 보낸 토픽 필터링
    today = datetime.now().strftime("%Y%m%d")
    time_key = f"{today}-{time_slot}"  # 예: 20251126-09

    new_groups: List[topics.TopicGroup] = []
    for g in grouped:
        if storage.was_shown_at(g.topic_id, time_key):
            continue
        new_groups.append(g)

    if not new_groups:
        print("⚠️ 새로 보낼 토픽이 없습니다 (이미 보낸 토픽만 존재).")
        slack_client.send_dm_to_user(
            text=f"[{time_slot}시 자동 요약] 오늘 기준으로 새로 보낼 토픽이 없습니다."
        )
        return

    # 상위 5개 토픽만 사용
    top_groups = new_groups[:5]

    # 보낸 토픽 상태 저장
    for g in top_groups:
        storage.mark_sent(g.topic_id, g.representative.hash, time_key)

    # 4. Slack DM 전송
    blocks = build_blocks_for_topics(top_groups)
    title_text = f"[{time_slot}시 자동 요약] 새 대표 토픽 {len(top_groups)}건"
    slack_client.send_dm_to_user(text=title_text, blocks=blocks)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--time", choices=["09", "17"], default="09")
    args = parser.parse_args()

    run_digest(time_slot=args.time)


if __name__ == "__main__":
    main()
