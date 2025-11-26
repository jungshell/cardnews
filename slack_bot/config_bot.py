"""슬랙 봇 및 키워드 설정"""

import os
from dotenv import load_dotenv

# .env 로드
load_dotenv()

# Slack 토큰 및 사용자/채널 설정
SLACK_BOT_TOKEN = os.getenv("SLACK_BOT_TOKEN", "")
SLACK_APP_TOKEN = os.getenv("SLACK_APP_TOKEN", "")  # 나중에 Socket Mode에 사용 가능
SLACK_USER_ID = os.getenv("SLACK_USER_ID", "")      # 요약 리스트를 DM으로 보낼 대상

# Naver 검색 Open API
NAVER_CLIENT_ID = os.getenv("NAVER_CLIENT_ID", "")
NAVER_CLIENT_SECRET = os.getenv("NAVER_CLIENT_SECRET", "")

# 기본 채널 (카드뉴스 업로드용)
SLACK_DEFAULT_CHANNEL = os.getenv("SLACK_DEFAULT_CHANNEL", "#경영혁신본부 카드뉴스")

# 기사 검색 키워드: 기존 config.py의 NEWS_KEYWORDS를 그대로 가져다 써도 되지만
# 여기서는 별도로 관리할 수 있도록 기본값만 지정
DEFAULT_KEYWORDS = [
    "경영",
    "예산",
    "리스크",
    "경영기획",
    "재무",
    "예산안",
]

# 하루 스케줄 설정 (나중에 클라우드 크론에서 사용)
MORNING_HOUR = 9   # 09시
EVENING_HOUR = 17  # 17시

# 데이터/상태 파일 경로
DATA_DIR = "data"
TOPIC_STATE_FILE = os.path.join(DATA_DIR, "topic_state.json")


def validate_slack_config() -> bool:
    """필수 Slack 설정이 되어 있는지 간단히 검사"""
    ok = True
    if not SLACK_BOT_TOKEN:
        print("❌ SLACK_BOT_TOKEN 이(가) 설정되지 않았습니다 (.env 확인)")
        ok = False
    if not SLACK_USER_ID:
        print("❌ SLACK_USER_ID 이(가) 설정되지 않았습니다 (.env 에 Slack 사용자 ID 추가)")
        ok = False
    if not NAVER_CLIENT_ID or not NAVER_CLIENT_SECRET:
        print("⚠️ NAVER_CLIENT_ID / NAVER_CLIENT_SECRET 이 설정되지 않았습니다.")
        print("   네이버 검색 Open API를 사용하려면 .env 에 두 값을 추가해야 합니다.")
    return ok
