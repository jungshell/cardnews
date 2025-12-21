"""
3단계 보조: Slack 이모지 반응 감지 (Events API)
이모지 반응을 감지하여 카드뉴스 생성을 트리거합니다.
"""

import json
import os
from slack_bolt import App
from slack_bolt.adapter.socket_mode import SocketModeHandler
from dotenv import load_dotenv
import config

# 환경변수 로드
load_dotenv()


class SlackEventsHandler:
    """Slack Events API 핸들러"""
    
    def __init__(self):
        self.slack_token = os.getenv('SLACK_BOT_TOKEN')
        self.slack_app_token = os.getenv('SLACK_APP_TOKEN')
        self.reaction_emoji = config.SLACK_REACTION_EMOJI
        
        if not self.slack_token:
            raise ValueError("SLACK_BOT_TOKEN 환경변수가 설정되지 않았습니다.")
        if not self.slack_app_token:
            raise ValueError("SLACK_APP_TOKEN 환경변수가 설정되지 않았습니다.")
        
        # Slack Bolt App 초기화
        self.app = App(token=self.slack_token)
        self._setup_handlers()
    
    def _setup_handlers(self):
        """이벤트 핸들러 설정"""
        
        @self.app.event("reaction_added")
        def handle_reaction_added(event, say, client):
            """이모지 반응 추가 이벤트 처리"""
            reaction = event.get('reaction', '')
            message_ts = event.get('item', {}).get('ts', '')
            channel = event.get('item', {}).get('channel', '')
            
            # 설정된 이모지만 처리
            if reaction == self.reaction_emoji:
                print(f"✅ 카드뉴스 생성 트리거 감지!")
                print(f"   메시지 TS: {message_ts}")
                print(f"   채널: {channel}")
                print(f"   이모지: {reaction}")
                
                # 메시지 정보를 파일에 저장 (4단계에서 사용)
                self._save_triggered_message(channel, message_ts)
                
                # 확인 메시지 전송
                try:
                    client.chat_postMessage(
                        channel=channel,
                        thread_ts=message_ts,
                        text=f"✅ 카드뉴스 생성 요청이 접수되었습니다. 곧 생성됩니다!"
                    )
                except Exception as e:
                    print(f"⚠️ 확인 메시지 전송 실패: {str(e)}")
        
        @self.app.event("app_mention")
        def handle_mention(event, say):
            """봇 멘션 이벤트 처리"""
            text = event.get('text', '')
            channel = event.get('channel', '')
            
            if '도움말' in text or 'help' in text.lower():
                say(
                    channel=channel,
                    text=(
                        "📋 사용 방법:\n"
                        f"1. 요약된 기사 메시지에 :{self.reaction_emoji}: 이모지를 추가하세요\n"
                        "2. 자동으로 카드뉴스가 생성되어 스레드에 업로드됩니다."
                    )
                )
    
    def _save_triggered_message(self, channel: str, message_ts: str):
        """트리거된 메시지 정보 저장"""
        data_dir = config.DATA_DIR
        os.makedirs(data_dir, exist_ok=True)
        
        triggered_file = os.path.join(data_dir, 'triggered_messages.json')
        
        # 기존 데이터 로드
        if os.path.exists(triggered_file):
            with open(triggered_file, 'r', encoding='utf-8') as f:
                triggered = json.load(f)
        else:
            triggered = []
        
        # 중복 체크
        if any(t.get('ts') == message_ts for t in triggered):
            return
        
        # 새 항목 추가
        triggered.append({
            'channel': channel,
            'ts': message_ts,
            'triggered_at': json.dumps({}, default=str)  # ISO 형식으로 변환
        })
        
        # 저장
        with open(triggered_file, 'w', encoding='utf-8') as f:
            json.dump(triggered, f, ensure_ascii=False, indent=2)
    
    def start(self):
        """이벤트 리스너 시작"""
        print("=" * 60)
        print("Slack Events API 리스너 시작")
        print("=" * 60)
        print(f"감지할 이모지: :{self.reaction_emoji}:")
        print("이모지 반응을 감지하면 카드뉴스 생성을 트리거합니다.")
        print("\n⚠️ 이 프로그램은 계속 실행되어야 합니다.")
        print("종료하려면 Ctrl+C를 누르세요.\n")
        
        handler = SocketModeHandler(self.app, self.slack_app_token)
        handler.start()


if __name__ == "__main__":
    try:
        handler = SlackEventsHandler()
        handler.start()
    except ValueError as e:
        print(f"\n❌ 설정 오류: {str(e)}")
        print("\n📋 해결 방법:")
        print("1. .env 파일을 생성하세요")
        print("2. .env 파일에 다음을 추가하세요:")
        print("   SLACK_BOT_TOKEN=xoxb-your-bot-token")
        print("   SLACK_APP_TOKEN=xapp-your-app-token")
    except KeyboardInterrupt:
        print("\n\n👋 리스너를 종료합니다.")
    except Exception as e:
        print(f"\n❌ 오류 발생: {str(e)}")


