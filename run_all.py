"""
전체 시스템 실행 스크립트
1단계부터 5단계까지 순차적으로 실행합니다.
"""

import subprocess
import sys
import os


def run_step(step_name: str, script_name: str):
    """각 단계 실행"""
    print("\n" + "=" * 60)
    print(f"{step_name} 실행 중...")
    print("=" * 60 + "\n")
    
    try:
        result = subprocess.run(
            [sys.executable, script_name],
            check=False,
            cwd=os.path.dirname(os.path.abspath(__file__))
        )
        
        if result.returncode == 0:
            print(f"\n✅ {step_name} 완료\n")
            return True
        else:
            print(f"\n⚠️ {step_name} 실행 중 오류 발생 (계속 진행)\n")
            return False
    
    except Exception as e:
        print(f"\n❌ {step_name} 실행 오류: {str(e)}\n")
        return False


def main():
    """메인 실행 함수"""
    print("=" * 60)
    print("카드뉴스 자동 제작 시스템 - 전체 실행")
    print("=" * 60)
    
    steps = [
        ("1단계: 뉴스 수집", "step1_news_collector.py"),
        ("2단계: 기사 요약", "step2_news_summarizer.py"),
        ("3단계: Slack 전송", "step3_slack_sender.py"),
        ("4단계: 카드뉴스 생성", "step4_cardnews_generator.py"),
        ("5단계: 카드뉴스 업로드", "step5_slack_uploader.py"),
    ]
    
    results = []
    
    for step_name, script_name in steps:
        success = run_step(step_name, script_name)
        results.append((step_name, success))
    
    # 결과 요약
    print("\n" + "=" * 60)
    print("실행 결과 요약")
    print("=" * 60)
    
    for step_name, success in results:
        status = "✅ 성공" if success else "⚠️ 오류"
        print(f"{step_name}: {status}")
    
    print("=" * 60)
    print("\n💡 참고:")
    print("- 3단계 Events API 리스너는 별도로 실행해야 합니다:")
    print("  python3 step3_slack_events.py")
    print("- 이 스크립트는 1회성 실행용입니다.")
    print("- 자동화를 원하면 cron(리눅스/Mac) 또는 작업 스케줄러(Windows)를 사용하세요.")


if __name__ == "__main__":
    main()


