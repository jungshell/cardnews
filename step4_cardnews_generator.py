"""
4단계: 카드뉴스 생성 (이미지 + 요약 결합)
요약 텍스트를 바탕으로 이미지를 생성하고 카드뉴스 형태로 조합합니다.
"""

import json
import os
import requests
from typing import Dict, Optional
from PIL import Image, ImageDraw, ImageFont
import io
from dotenv import load_dotenv
import config

# 환경변수 로드
load_dotenv()


class CardNewsGenerator:
    """카드뉴스 생성 클래스"""
    
    def __init__(self):
        self.data_dir = config.DATA_DIR
        self.summaries_file = os.path.join(self.data_dir, config.SUMMARIES_FILE)
        self.triggered_file = os.path.join(self.data_dir, 'triggered_messages.json')
        self.cardnews_dir = os.path.join(self.data_dir, 'cardnews')
        
        os.makedirs(self.cardnews_dir, exist_ok=True)
        
        # 이미지 생성 API 설정
        self.use_huggingface = True  # HuggingFace Inference API 사용
        self.hf_api_key = os.getenv('HUGGINGFACE_API_KEY', '')  # 선택사항
    
    def _generate_image_huggingface(self, prompt: str) -> Optional[Image.Image]:
        """HuggingFace Inference API로 이미지 생성"""
        try:
            # Stable Diffusion 모델 사용
            api_url = "https://api-inference.huggingface.co/models/stabilityai/stable-diffusion-2-1"
            
            headers = {}
            if self.hf_api_key:
                headers["Authorization"] = f"Bearer {self.hf_api_key}"
            
            # 프롬프트 개선 (한국어를 영어로 변환하거나 직접 사용)
            # 실제로는 한국어 프롬프트도 작동하지만, 영어가 더 나은 결과를 제공할 수 있음
            enhanced_prompt = f"professional news illustration, {prompt}, clean design, modern style"
            
            payload = {
                "inputs": enhanced_prompt,
                "parameters": {
                    "num_inference_steps": 30,
                    "guidance_scale": 7.5
                }
            }
            
            print(f"  🎨 이미지 생성 중... (프롬프트: {prompt[:50]}...)")
            
            response = requests.post(api_url, headers=headers, json=payload, timeout=60)
            
            if response.status_code == 200:
                image = Image.open(io.BytesIO(response.content))
                print(f"  ✅ 이미지 생성 완료 ({image.size[0]}x{image.size[1]})")
                return image
            elif response.status_code == 503:
                # 모델 로딩 중이면 재시도
                print(f"  ⏳ 모델 로딩 중... 잠시 후 재시도합니다.")
                import time
                time.sleep(10)
                return self._generate_image_huggingface(prompt)
            else:
                print(f"  ❌ 이미지 생성 실패: {response.status_code} - {response.text[:100]}")
                return None
        
        except Exception as e:
            print(f"  ❌ 이미지 생성 오류: {str(e)}")
            return None
    
    def _generate_placeholder_image(self, text: str) -> Image.Image:
        """플레이스홀더 이미지 생성 (API 실패 시)"""
        # 1:1 비율 이미지 생성 (1080x1080)
        img = Image.new('RGB', (1080, 1080), color=(41, 128, 185))
        draw = ImageDraw.Draw(img)
        
        # 기본 폰트 시도
        try:
            # 시스템 폰트 사용
            font_large = ImageFont.truetype("/System/Library/Fonts/Helvetica.ttc", 60)
            font_small = ImageFont.truetype("/System/Library/Fonts/Helvetica.ttc", 40)
        except:
            try:
                font_large = ImageFont.truetype("arial.ttf", 60)
                font_small = ImageFont.truetype("arial.ttf", 40)
            except:
                font_large = ImageFont.load_default()
                font_small = ImageFont.load_default()
        
        # 텍스트 그리기
        title = "뉴스 카드"
        draw.text((540, 400), title, fill=(255, 255, 255), font=font_large, anchor="mm")
        draw.text((540, 600), text[:100], fill=(255, 255, 255), font=font_small, anchor="mm")
        
        return img
    
    def _create_cardnews_layout(self, image: Image.Image, summary: Dict) -> Image.Image:
        """카드뉴스 레이아웃 생성 (1:1 비율)"""
        # 카드뉴스 크기: 1080x1080 (인스타그램 스퀘어 형식)
        card_width = 1080
        card_height = 1080
        
        # 배경 생성
        card = Image.new('RGB', (card_width, card_height), color=(255, 255, 255))
        
        # 이미지 영역 (상단 60%)
        img_area_height = int(card_height * 0.6)
        
        # 이미지 리사이즈 및 자르기
        img_resized = image.resize((card_width, img_area_height), Image.Resampling.LANCZOS)
        card.paste(img_resized, (0, 0))
        
        # 텍스트 영역 (하단 40%)
        text_area = Image.new('RGB', (card_width, card_height - img_area_height), color=(255, 255, 255))
        draw = ImageDraw.Draw(text_area)
        
        # 폰트 로드 시도
        try:
            font_title = ImageFont.truetype("/System/Library/Fonts/Helvetica.ttc", 48)
            font_body = ImageFont.truetype("/System/Library/Fonts/Helvetica.ttc", 32)
        except:
            try:
                font_title = ImageFont.truetype("arial.ttf", 48)
                font_body = ImageFont.truetype("arial.ttf", 32)
            except:
                font_title = ImageFont.load_default()
                font_body = ImageFont.load_default()
        
        # 제목 그리기
        title = summary.get('title', '제목 없음')
        title_y = 30
        draw.text((40, title_y), title[:40] + ('...' if len(title) > 40 else ''), 
                 fill=(0, 0, 0), font=font_title)
        
        # 요약 텍스트 그리기 (여러 줄)
        summary_text = summary.get('summary', '')
        text_lines = self._wrap_text(summary_text, font_body, card_width - 80, max_lines=4)
        text_y = title_y + 70
        
        for line in text_lines:
            draw.text((40, text_y), line, fill=(50, 50, 50), font=font_body)
            text_y += 50
        
        # 텍스트 영역을 카드에 붙이기
        card.paste(text_area, (0, img_area_height))
        
        return card
    
    def _wrap_text(self, text: str, font, max_width: int, max_lines: int = 4) -> list:
        """텍스트를 여러 줄로 나누기"""
        words = text.split()
        lines = []
        current_line = []
        
        for word in words:
            test_line = ' '.join(current_line + [word])
            # 폰트 크기 대략 계산 (실제로는 더 정확한 방법 필요)
            test_width = len(test_line) * 20  # 대략적인 계산
            
            if test_width > max_width and current_line:
                lines.append(' '.join(current_line))
                current_line = [word]
                if len(lines) >= max_lines:
                    break
            else:
                current_line.append(word)
        
        if current_line and len(lines) < max_lines:
            lines.append(' '.join(current_line))
        
        # 마지막 줄이 너무 길면 자르기
        if lines:
            last_line = lines[-1]
            if len(last_line) > 50:
                lines[-1] = last_line[:47] + '...'
        
        return lines
    
    def _load_triggered_messages(self) -> list:
        """트리거된 메시지 로드"""
        if not os.path.exists(self.triggered_file):
            return []
        
        with open(self.triggered_file, 'r', encoding='utf-8') as f:
            return json.load(f)
    
    def _load_summaries(self) -> list:
        """요약 파일 로드"""
        if not os.path.exists(self.summaries_file):
            return []
        
        with open(self.summaries_file, 'r', encoding='utf-8') as f:
            return json.load(f)
    
    def _find_summary_by_message_ts(self, message_ts: str) -> Optional[Dict]:
        """메시지 TS로 요약 찾기"""
        summaries = self._load_summaries()
        sent_messages_file = os.path.join(self.data_dir, 'sent_messages.json')
        
        if not os.path.exists(sent_messages_file):
            return None
        
        with open(sent_messages_file, 'r', encoding='utf-8') as f:
            sent_messages = json.load(f)
        
        # TS로 해시 찾기
        for msg in sent_messages:
            if msg.get('ts') == message_ts:
                article_hash = msg.get('hash')
                # 해시로 요약 찾기
                for summary in summaries:
                    if summary.get('hash') == article_hash:
                        return summary
        
        return None
    
    def generate_cardnews(self, summary: Dict) -> Optional[str]:
        """카드뉴스 생성"""
        article_hash = summary.get('hash', '')
        title = summary.get('title', '제목 없음')
        summary_text = summary.get('summary', '')
        
        print(f"\n📰 카드뉴스 생성 시작: {title[:50]}...")
        
        # 이미지 생성
        prompt = f"{title}. {summary_text[:100]}"
        image = self._generate_image_huggingface(prompt)
        
        if not image:
            print("  ⚠️ API 이미지 생성 실패, 플레이스홀더 사용")
            image = self._generate_placeholder_image(summary_text)
        
        # 카드뉴스 레이아웃 생성
        cardnews = self._create_cardnews_layout(image, summary)
        
        # 저장
        filename = f"cardnews_{article_hash[:8]}.png"
        filepath = os.path.join(self.cardnews_dir, filename)
        cardnews.save(filepath, 'PNG', quality=95)
        
        print(f"  ✅ 카드뉴스 저장 완료: {filepath}")
        
        return filepath
    
    def process_triggered_messages(self):
        """트리거된 메시지 처리"""
        triggered = self._load_triggered_messages()
        
        if not triggered:
            print("⚠️ 트리거된 메시지가 없습니다.")
            return
        
        print(f"\n{'=' * 60}")
        print("카드뉴스 생성 시작")
        print(f"{'=' * 60}")
        print(f"처리할 메시지: {len(triggered)}개\n")
        
        generated = []
        
        for trigger in triggered:
            message_ts = trigger.get('ts')
            channel = trigger.get('channel')
            
            # 요약 찾기
            summary = self._find_summary_by_message_ts(message_ts)
            
            if not summary:
                print(f"⚠️ 메시지 TS {message_ts}에 해당하는 요약을 찾을 수 없습니다.")
                continue
            
            # 카드뉴스 생성
            filepath = self.generate_cardnews(summary)
            
            if filepath:
                generated.append({
                    'channel': channel,
                    'ts': message_ts,
                    'filepath': filepath,
                    'hash': summary.get('hash')
                })
        
        # 생성된 카드뉴스 정보 저장
        if generated:
            generated_file = os.path.join(self.data_dir, 'generated_cardnews.json')
            with open(generated_file, 'w', encoding='utf-8') as f:
                json.dump(generated, f, ensure_ascii=False, indent=2)
            
            print(f"\n{'=' * 60}")
            print(f"✅ {len(generated)}개 카드뉴스 생성 완료")
            print(f"{'=' * 60}\n")
        
        return generated
    
    def run(self):
        """메인 실행 함수"""
        generated = self.process_triggered_messages()
        
        if not generated:
            print("\n💡 Slack에서 이모지 반응을 추가하면 카드뉴스가 생성됩니다.")
            print("   (step3_slack_events.py를 실행 중이어야 합니다)")


if __name__ == "__main__":
    generator = CardNewsGenerator()
    generator.run()


