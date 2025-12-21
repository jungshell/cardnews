#!/bin/bash
# 실행 시간 로깅
echo "=== $(date) Slack 알림 스크립트 시작 ===" >> /tmp/slack_notification_cardnews_2.log 2>&1

cd "/Volumes/Samsung USB/cardnews_2" || {
    echo "❌ 디렉토리 이동 실패: /Volumes/Samsung USB/cardnews_2" >> /tmp/slack_notification_cardnews_2.log 2>&1
    exit 1
}

source venv/bin/activate || {
    echo "❌ venv 활성화 실패" >> /tmp/slack_notification_cardnews_2.log 2>&1
    exit 1
}

python daily_fetch.py slack-only >> /tmp/slack_notification_cardnews_2.log 2>&1
EXIT_CODE=$?

echo "=== $(date) Slack 알림 스크립트 종료 (종료 코드: $EXIT_CODE) ===" >> /tmp/slack_notification_cardnews_2.log 2>&1

