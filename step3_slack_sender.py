"""
3단계: Slack 자동 공유
요약된 기사를 Slack 채널에 자동으로 전송합니다.
"""

import json
import os
from typing import List, Dict
from slack_sdk import WebClient
from slack_sdk.errors import SlackApiError
from dotenv import load_dotenv
import config

# 환경변수 로드
load_dotenv()


class SlackSender:
    """Slack 메시지 전송 클래스"""
    
    def __init__(self):
        self.data_dir = config.DATA_DIR
        self.summaries_file = os.path.join(self.data_dir, config.SUMMARIES_FILE)
        self.sent_messages_file = os.path.join(self.data_dir, 'sent_messages.json')
        
        # Slack 클라이언트 초기화
        self.slack_token = os.getenv('SLACK_BOT_TOKEN')
        if not self.slack_token:
            raise ValueError(
                "SLACK_BOT_TOKEN 환경변수가 설정되지 않았습니다.\n"
                ".env 파일에 SLACK_BOT_TOKEN을 추가하세요."
            )
        
        self.client = WebClient(token=self.slack_token)
        self.channel = config.SLACK_CHANNEL
        
        # 전송된 메시지 추적
        self.sent_messages = self._load_sent_messages()
    
    def _load_sent_messages(self) -> Dict[str, str]:
        """전송된 메시지 로드 (중복 전송 방지)"""
        if os.path.exists(self.sent_messages_file):
            with open(self.sent_messages_file, 'r', encoding='utf-8') as f:
                data = json.load(f)
                return {item['hash']: item['ts'] for item in data}
        return {}
    
    def _save_sent_message(self, article_hash: str, message_ts: str):
        """전송된 메시지 저장"""
        if not os.path.exists(self.sent_messages_file):
            messages = []
        else:
            with open(self.sent_messages_file, 'r', encoding='utf-8') as f:
                messages = json.load(f)
        
        # 중복 제거 후 추가
        messages = [m for m in messages if m['hash'] != article_hash]
        messages.append({'hash': article_hash, 'ts': message_ts})
        
        with open(self.sent_messages_file, 'w', encoding='utf-8') as f:
            json.dump(messages, f, ensure_ascii=False, indent=2)
        
        self.sent_messages[article_hash] = message_ts
    
    def _load_summaries(self) -> List[Dict]:
        """요약 파일 로드"""
        if not os.path.exists(self.summaries_file):
            print(f"❌ 요약 파일을 찾을 수 없습니다: {self.summaries_file}")
            print("💡 먼저 2단계(step2_news_summarizer.py)를 실행하세요.")
            return []
        
        with open(self.summaries_file, 'r', encoding='utf-8') as f:
            summaries = json.load(f)
        
        return summaries
    
    def _create_message_block(self, summary: Dict) -> List[Dict]:
        """Slack 메시지 블록 생성"""
        title = summary.get('title', '제목 없음')
        summary_text = summary.get('summary', '요약 없음')
        link = summary.get('link', '')
        source = summary.get('source', '')
        
        blocks = [
            {
                "type": "header",
                "text": {
                    "type": "plain_text",
                    "text": title[:100],  # Slack 제한
                    "emoji": True
                }
            },
            {
                "type": "section",
                "text": {
                    "type": "mrkdwn",
                    "text": f"*📝 요약:*\n{summary_text}"
                }
            },
            {
                "type": "divider"
            },
            {
                "type": "context",
                "elements": [
                    {
                        "type": "mrkdwn",
                        "text": f"출처: {source} | <{link}|원문 보기>"
                    }
                ]
            }
        ]
        
        return blocks
    
    def send_summaries(self) -> int:
        """모든 요약을 Slack에 전송"""
        summaries = self._load_summaries()
        
        if not summaries:
            return 0
        
        print(f"\n{'=' * 60}")
        print("Slack 메시지 전송 시작")
        print(f"{'=' * 60}")
        print(f"채널: {self.channel}")
        print(f"총 {len(summaries)}개 요약 발견\n")
        
        sent_count = 0
        skip_count = 0
        error_count = 0
        
        for idx, summary in enumerate(summaries, 1):
            article_hash = summary.get('hash', '')
            title = summary.get('title', '제목 없음')
            
            # 이미 전송된 메시지는 스킵
            if article_hash in self.sent_messages:
                print(f"[{idx}/{len(summaries)}] ⏭️  스킵: {title[:50]}... (이미 전송됨)")
                skip_count += 1
                continue
            
            # 메시지 블록 생성
            blocks = self._create_message_block(summary)
            
            # Slack에 메시지 전송
            try:
                print(f"[{idx}/{len(summaries)}] 📤 전송 중: {title[:50]}...")
                
                response = self.client.chat_postMessage(
                    channel=self.channel,
                    blocks=blocks,
                    text=title  # 알림용 fallback 텍스트
                )
                
                if response["ok"]:
                    message_ts = response["ts"]
                    self._save_sent_message(article_hash, message_ts)
                    sent_count += 1
                    print(f"  ✅ 전송 완료 (TS: {message_ts})")
                else:
                    print(f"  ❌ 전송 실패: {response.get('error', 'Unknown error')}")
                    error_count += 1
            
            except SlackApiError as e:
                print(f"  ❌ Slack API 오류: {e.response['error']}")
                error_count += 1
            except Exception as e:
                print(f"  ❌ 오류 발생: {str(e)}")
                error_count += 1
        
        print(f"\n{'=' * 60}")
        print(f"✅ 새로 전송: {sent_count}개")
        print(f"⏭️  스킵: {skip_count}개")
        print(f"❌ 오류: {error_count}개")
        print(f"{'=' * 60}\n")
        
        return sent_count
    
    def test_connection(self) -> bool:
        """Slack 연결 테스트"""
        try:
            response = self.client.auth_test()
            if response["ok"]:
                print(f"✅ Slack 연결 성공!")
                print(f"   봇 이름: {response['user']}")
                print(f"   팀 이름: {response['team']}")
                return True
            else:
                print(f"❌ Slack 연결 실패: {response.get('error', 'Unknown error')}")
                return False
        except Exception as e:
            print(f"❌ Slack 연결 오류: {str(e)}")
            return False
    
    def run(self):
        """메인 실행 함수"""
        print("🔗 Slack 연결 테스트 중...")
        if not self.test_connection():
            print("\n💡 .env 파일의 SLACK_BOT_TOKEN을 확인하세요.")
            return
        
        print()
        sent_count = self.send_summaries()
        
        if sent_count == 0:
            print("\n⚠️ 전송할 메시지가 없습니다.")
            print("💡 새로운 요약이 있으면 자동으로 전송됩니다.")


if __name__ == "__main__":
    try:
        sender = SlackSender()
        sender.run()
    except ValueError as e:
        print(f"\n❌ 설정 오류: {str(e)}")
        print("\n📋 해결 방법:")
        print("1. .env 파일을 생성하세요")
        print("2. .env 파일에 다음을 추가하세요:")
        print("   SLACK_BOT_TOKEN=xoxb-your-token-here")
        print("\n💡 .env.example 파일을 참고하세요.")


