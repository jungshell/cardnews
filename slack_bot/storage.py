"""토픽/기사 상태 저장용 간단 스토리지 (JSON 기반)

- 어떤 기사/토픽을 언제(09/17시)에 보냈는지
- 선택/미선택 여부
를 저장해서, 17시에 중복 추천을 막는 데 사용합니다.
"""

from __future__ import annotations

import json
import os
from dataclasses import dataclass, asdict
from datetime import datetime
from typing import List, Dict, Optional

from . import config_bot


@dataclass
class TopicState:
    topic_id: str       # 토픽을 대표하는 해시 (예: 대표 기사 hash)
    article_hash: str   # 대표 기사 hash
    sent_times: List[str]  # ["09", "17"] 등 문자열 리스트
    selected: bool      # 사용자가 카드뉴스 생성 버튼을 눌렀는지
    created_at: str     # 최초 생성 시각 (ISO)


def _load_all() -> Dict[str, TopicState]:
    path = config_bot.TOPIC_STATE_FILE
    if not os.path.exists(path):
        return {}
    with open(path, "r", encoding="utf-8") as f:
        raw = json.load(f)
    result: Dict[str, TopicState] = {}
    for k, v in raw.items():
        result[k] = TopicState(**v)
    return result


def _save_all(data: Dict[str, TopicState]) -> None:
    os.makedirs(os.path.dirname(config_bot.TOPIC_STATE_FILE), exist_ok=True)
    raw = {k: asdict(v) for k, v in data.items()}
    with open(config_bot.TOPIC_STATE_FILE, "w", encoding="utf-8") as f:
        json.dump(raw, f, ensure_ascii=False, indent=2)


def mark_sent(topic_id: str, article_hash: str, time_slot: str) -> None:
    """특정 토픽이 09/17시 어느 타임슬롯에 보내졌는지 기록"""
    all_state = _load_all()
    now_iso = datetime.now().isoformat(timespec="seconds")
    st = all_state.get(topic_id)
    if not st:
        st = TopicState(
            topic_id=topic_id,
            article_hash=article_hash,
            sent_times=[time_slot],
            selected=False,
            created_at=now_iso,
        )
    else:
        if time_slot not in st.sent_times:
            st.sent_times.append(time_slot)
    all_state[topic_id] = st
    _save_all(all_state)


def mark_selected(topic_id: str) -> None:
    all_state = _load_all()
    st = all_state.get(topic_id)
    if not st:
        return
    st.selected = True
    all_state[topic_id] = st
    _save_all(all_state)


def was_shown_at(topic_id: str, time_slot: str) -> bool:
    st = _load_all().get(topic_id)
    if not st:
        return False
    return time_slot in st.sent_times


def was_selected(topic_id: str) -> bool:
    st = _load_all().get(topic_id)
    return bool(st and st.selected)


def reset_all() -> None:
    """디버그/테스트용 전체 초기화"""
    if os.path.exists(config_bot.TOPIC_STATE_FILE):
        os.remove(config_bot.TOPIC_STATE_FILE)


if __name__ == "__main__":
    # 간단 테스트
    reset_all()
    mark_sent("topic1", "hash1", "09")
    print("topic1 @09?", was_shown_at("topic1", "09"))
    print("topic1 선택?", was_selected("topic1"))
    mark_selected("topic1")
    print("topic1 선택(이후)?", was_selected("topic1"))
