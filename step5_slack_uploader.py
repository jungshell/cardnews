"""
5단계: 카드뉴스 Slack 재전송
생성된 카드뉴스 이미지를 원본 메시지의 스레드에 업로드합니다.
"""

import json
import os
from slack_sdk import WebClient
from slack_sdk.errors import SlackApiError
from dotenv import load_dotenv
import config

# 환경변수 로드
load_dotenv()


class SlackCardNewsUploader:
    """카드뉴스 Slack 업로드 클래스"""
    
    def __init__(self):
        self.data_dir = config.DATA_DIR
        self.generated_file = os.path.join(self.data_dir, 'generated_cardnews.json')
        self.uploaded_file = os.path.join(self.data_dir, 'uploaded_cardnews.json')
        
        # Slack 클라이언트 초기화
        self.slack_token = os.getenv('SLACK_BOT_TOKEN')
        if not self.slack_token:
            raise ValueError(
                "SLACK_BOT_TOKEN 환경변수가 설정되지 않았습니다.\n"
                ".env 파일에 SLACK_BOT_TOKEN을 추가하세요."
            )
        
        self.client = WebClient(token=self.slack_token)
    
    def _load_generated_cardnews(self) -> list:
        """생성된 카드뉴스 로드"""
        if not os.path.exists(self.generated_file):
            print(f"⚠️ 생성된 카드뉴스 파일이 없습니다: {self.generated_file}")
            print("💡 먼저 4단계(step4_cardnews_generator.py)를 실행하세요.")
            return []
        
        with open(self.generated_file, 'r', encoding='utf-8') as f:
            return json.load(f)
    
    def _load_uploaded_cardnews(self) -> set:
        """이미 업로드된 카드뉴스 해시 로드"""
        if not os.path.exists(self.uploaded_file):
            return set()
        
        with open(self.uploaded_file, 'r', encoding='utf-8') as f:
            uploaded = json.load(f)
            return {item.get('hash', '') for item in uploaded}
    
    def _save_uploaded_info(self, cardnews_info: dict):
        """업로드 정보 저장"""
        if not os.path.exists(self.uploaded_file):
            uploaded = []
        else:
            with open(self.uploaded_file, 'r', encoding='utf-8') as f:
                uploaded = json.load(f)
        
        # 중복 제거 후 추가
        uploaded = [u for u in uploaded if u.get('hash') != cardnews_info.get('hash')]
        uploaded.append(cardnews_info)
        
        with open(self.uploaded_file, 'w', encoding='utf-8') as f:
            json.dump(uploaded, f, ensure_ascii=False, indent=2)
    
    def upload_cardnews(self, channel: str, thread_ts: str, filepath: str) -> bool:
        """카드뉴스를 Slack 스레드에 업로드"""
        if not os.path.exists(filepath):
            print(f"  ❌ 파일을 찾을 수 없습니다: {filepath}")
            return False
        
        try:
            print(f"  📤 업로드 중: {os.path.basename(filepath)}")
            
            # 파일 업로드
            with open(filepath, 'rb') as f:
                response = self.client.files_upload_v2(
                    channel=channel,
                    file=f,
                    filename=os.path.basename(filepath),
                    thread_ts=thread_ts,  # 스레드에 업로드
                    title="카드뉴스"
                )
            
            if response.get('ok'):
                print(f"  ✅ 업로드 완료")
                return True
            else:
                print(f"  ❌ 업로드 실패: {response.get('error', 'Unknown error')}")
                return False
        
        except SlackApiError as e:
            print(f"  ❌ Slack API 오류: {e.response['error']}")
            return False
        except Exception as e:
            print(f"  ❌ 업로드 오류: {str(e)}")
            return False
    
    def process_uploads(self):
        """생성된 카드뉴스 업로드 처리"""
        generated = self._load_generated_cardnews()
        
        if not generated:
            return 0
        
        print(f"\n{'=' * 60}")
        print("카드뉴스 Slack 업로드 시작")
        print(f"{'=' * 60}")
        print(f"처리할 카드뉴스: {len(generated)}개\n")
        
        uploaded_hashes = self._load_uploaded_cardnews()
        
        uploaded_count = 0
        skip_count = 0
        error_count = 0
        
        for idx, cardnews in enumerate(generated, 1):
            article_hash = cardnews.get('hash', '')
            channel = cardnews.get('channel', '')
            thread_ts = cardnews.get('ts', '')
            filepath = cardnews.get('filepath', '')
            
            # 이미 업로드된 경우 스킵
            if article_hash in uploaded_hashes:
                print(f"[{idx}/{len(generated)}] ⏭️  스킵: {os.path.basename(filepath)} (이미 업로드됨)")
                skip_count += 1
                continue
            
            print(f"[{idx}/{len(generated)}] 📤 업로드 중: {os.path.basename(filepath)}")
            
            # 업로드
            success = self.upload_cardnews(channel, thread_ts, filepath)
            
            if success:
                self._save_uploaded_info({
                    'hash': article_hash,
                    'channel': channel,
                    'ts': thread_ts,
                    'filepath': filepath
                })
                uploaded_count += 1
            else:
                error_count += 1
        
        print(f"\n{'=' * 60}")
        print(f"✅ 새로 업로드: {uploaded_count}개")
        print(f"⏭️  스킵: {skip_count}개")
        print(f"❌ 오류: {error_count}개")
        print(f"{'=' * 60}\n")
        
        return uploaded_count
    
    def test_connection(self) -> bool:
        """Slack 연결 테스트"""
        try:
            response = self.client.auth_test()
            if response["ok"]:
                print(f"✅ Slack 연결 성공!")
                print(f"   봇 이름: {response['user']}")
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
        uploaded_count = self.process_uploads()
        
        if uploaded_count == 0:
            print("\n⚠️ 업로드할 카드뉴스가 없습니다.")
            print("💡 새로운 카드뉴스가 생성되면 자동으로 업로드됩니다.")


if __name__ == "__main__":
    try:
        uploader = SlackCardNewsUploader()
        uploader.run()
    except ValueError as e:
        print(f"\n❌ 설정 오류: {str(e)}")
        print("\n📋 해결 방법:")
        print("1. .env 파일을 생성하세요")
        print("2. .env 파일에 다음을 추가하세요:")
        print("   SLACK_BOT_TOKEN=xoxb-your-token-here")


