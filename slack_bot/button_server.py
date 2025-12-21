"""Slack 버튼 이벤트 처리 서버 (Socket Mode)

- DM에 있는 '카드뉴스 만들기' 버튼(action_id='create_cardnews') 클릭 이벤트를 처리
- 아직은 카드뉴스 이미지를 실제로 만들지 않고,
  선택 표시 + 간단한 확인 메시지만 보내는 1차 버전입니다.
"""

from __future__ import annotations

import logging

from slack_bolt import App
from slack_bolt.adapter.socket_mode import SocketModeHandler

from . import config_bot
from . import storage


logging.basicConfig(level=logging.INFO)


def create_app() -> App:
    if not config_bot.SLACK_BOT_TOKEN or not config_bot.SLACK_APP_TOKEN:
        print("❌ SLACK_BOT_TOKEN 또는 SLACK_APP_TOKEN 이 설정되지 않았습니다 (.env 확인)")
    app = App(token=config_bot.SLACK_BOT_TOKEN)

    @app.action("create_cardnews")
    def handle_create_cardnews(ack, body, logger, client):
        """카드뉴스 만들기 버튼 클릭 시 호출"""
        ack()  # 응답 지연 방지

        user_id = body.get("user", {}).get("id")
        action = body.get("actions", [{}])[0]
        topic_id = action.get("value")
        channel_id = body.get("channel", {}).get("id")
        message_ts = body.get("message", {}).get("ts")

        logger.info(f"카드뉴스 요청: user={user_id}, topic_id={topic_id}")

        if not topic_id:
            client.chat_postMessage(
                channel=channel_id,
                thread_ts=message_ts,
                text="⚠️ 카드뉴스를 만들 토픽 정보를 찾지 못했습니다.",
            )
            return

        # 선택 상태 저장 (나중에 카드뉴스 생성 파이프라인에서 활용)
        storage.mark_selected(topic_id)

        # TODO: 여기서 실제 카드뉴스 생성 + 이미지 업로드 연동
        client.chat_postMessage(
            channel=channel_id,
            thread_ts=message_ts,
            text="✅ 카드뉴스 생성 요청이 접수되었습니다. (이미지 생성 기능은 다음 단계에서 연결됩니다.)",
        )

    return app


def main():
    app = create_app()
    handler = SocketModeHandler(app, config_bot.SLACK_APP_TOKEN)
    print("=== Slack 버튼 서버 시작 (Socket Mode) ===")
    print("카드뉴스 만들기 버튼 클릭 이벤트를 대기합니다...")
    handler.start()


if __name__ == "__main__":
    main()


