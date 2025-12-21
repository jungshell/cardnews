"""Slack Web API 래퍼 (DM/채널 메시지 전송)

- SLACK_BOT_TOKEN 사용
- SLACK_USER_ID 에게 DM 보내기
"""

from __future__ import annotations

from typing import List

from slack_sdk import WebClient
from slack_sdk.errors import SlackApiError

from . import config_bot


_client: WebClient | None = None


def get_client() -> WebClient:
    global _client
    if _client is None:
        _client = WebClient(token=config_bot.SLACK_BOT_TOKEN)
    return _client


def send_dm_to_user(text: str, blocks: List[dict] | None = None) -> None:
    """설정된 SLACK_USER_ID 에게 DM 전송"""
    client = get_client()
    if not config_bot.SLACK_USER_ID:
        print("⚠️ SLACK_USER_ID 미설정으로 DM 전송 불가")
        return
    try:
        client.chat_postMessage(
            channel=config_bot.SLACK_USER_ID,
            text=text,
            blocks=blocks,
        )
        print("✅ Slack DM 전송 완료")
    except SlackApiError as e:
        print(f"❌ Slack DM 전송 실패: {e.response['error']}")


def send_message_to_channel(text: str, channel: str | None = None, blocks: List[dict] | None = None) -> None:
    client = get_client()
    ch = channel or config_bot.SLACK_DEFAULT_CHANNEL
    try:
        client.chat_postMessage(
            channel=ch,
            text=text,
            blocks=blocks,
        )
        print(f"✅ 채널 {ch} 로 메시지 전송 완료")
    except SlackApiError as e:
        print(f"❌ 채널 메시지 전송 실패: {e.response['error']}")
