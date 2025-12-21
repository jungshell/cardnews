"""
Railway에서 사용할 스케줄러
매일 자동으로 크롤링과 알림을 실행합니다.
"""
import schedule
import time
import subprocess
import os
import sys
from datetime import datetime

def run_daily_fetch():
    """크롤링 실행"""
    print(f"[{datetime.now()}] 📰 크롤링 시작...")
    try:
        result = subprocess.run(
            [sys.executable, "daily_fetch.py"],
            cwd=os.path.dirname(__file__),
            capture_output=True,
            text=True
        )
        if result.returncode == 0:
            print(f"[{datetime.now()}] ✅ 크롤링 완료")
        else:
            print(f"[{datetime.now()}] ❌ 크롤링 실패: {result.stderr}")
    except Exception as e:
        print(f"[{datetime.now()}] ❌ 크롤링 오류: {e}")

def run_slack_notification():
    """알림 전송"""
    print(f"[{datetime.now()}] 📢 알림 전송 시작...")
    try:
        result = subprocess.run(
            [sys.executable, "daily_fetch.py", "slack-only"],
            cwd=os.path.dirname(__file__),
            capture_output=True,
            text=True
        )
        if result.returncode == 0:
            print(f"[{datetime.now()}] ✅ 알림 전송 완료")
        else:
            print(f"[{datetime.now()}] ❌ 알림 전송 실패: {result.stderr}")
    except Exception as e:
        print(f"[{datetime.now()}] ❌ 알림 전송 오류: {e}")

if __name__ == "__main__":
    print("=" * 50)
    print("🚀 카드뉴스 스케줄러 시작")
    print("=" * 50)
    print(f"현재 시간: {datetime.now()}")
    print("스케줄:")
    print("  - 매일 08:55: 크롤링")
    print("  - 매일 09:00: 알림 전송")
    print("=" * 50)
    
    # 스케줄 설정 (한국 시간 기준)
    # Railway는 UTC 시간을 사용하므로 한국 시간(UTC+9)으로 조정
    # 한국 08:55 = UTC 23:55 (전날)
    # 한국 09:00 = UTC 00:00
    schedule.every().day.at("23:55").do(run_daily_fetch)  # 한국 시간 08:55
    schedule.every().day.at("00:00").do(run_slack_notification)  # 한국 시간 09:00
    
    # 또는 한국 시간을 직접 사용하려면:
    # schedule.every().day.at("08:55").do(run_daily_fetch)
    # schedule.every().day.at("09:00").do(run_slack_notification)
    # (Railway의 타임존 설정에 따라 조정 필요)
    
    print("스케줄러 실행 중... (Ctrl+C로 종료)")
    
    # 스케줄 실행 루프
    while True:
        schedule.run_pending()
        time.sleep(60)  # 1분마다 확인

