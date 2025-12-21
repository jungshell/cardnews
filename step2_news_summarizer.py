"""
2단계: 기사 요약 자동화
KoBART 모델을 사용하여 수집된 기사를 자동으로 요약합니다.
"""

import json
import os
from typing import List, Dict
import torch
from transformers import PreTrainedTokenizerFast, BartForConditionalGeneration
import config


class NewsSummarizer:
    """뉴스 기사 요약 클래스"""
    
    def __init__(self):
        self.data_dir = config.DATA_DIR
        self.articles_file = os.path.join(self.data_dir, config.ARTICLES_FILE)
        self.summaries_file = os.path.join(self.data_dir, config.SUMMARIES_FILE)
        
        # 모델 및 토크나이저 초기화
        print("🤖 KoBART 모델 로딩 중... (처음 실행 시 다운로드 시간이 걸릴 수 있습니다)")
        self.model_name = "gogamza/kobart-summarization"
        self.tokenizer = None
        self.model = None
        self._load_model()
    
    def _load_model(self):
        """KoBART 모델 및 토크나이저 로드"""
        try:
            self.tokenizer = PreTrainedTokenizerFast.from_pretrained(self.model_name)
            self.model = BartForConditionalGeneration.from_pretrained(self.model_name)
            
            # GPU 사용 가능하면 GPU 사용, 아니면 CPU
            self.device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
            self.model.to(self.device)
            self.model.eval()
            
            print(f"✅ 모델 로딩 완료 (사용 장치: {self.device})")
        except Exception as e:
            print(f"❌ 모델 로딩 실패: {str(e)}")
            print("💡 해결 방법: 인터넷 연결을 확인하고 다시 시도하세요.")
            raise
    
    def _preprocess_text(self, text: str, max_length: int = 1024) -> str:
        """텍스트 전처리"""
        # 불필요한 공백 제거
        text = ' '.join(text.split())
        
        # 너무 긴 텍스트는 자르기
        if len(text) > max_length * 3:  # 토큰 기준으로 대략 계산
            text = text[:max_length * 3]
        
        return text
    
    def _summarize_text(self, text: str, max_length: int = 128, min_length: int = 32) -> str:
        """텍스트 요약"""
        if not text or len(text.strip()) < 50:
            return "요약할 내용이 부족합니다."
        
        try:
            # 텍스트 전처리
            preprocessed_text = self._preprocess_text(text)
            
            # 토크나이징
            inputs = self.tokenizer(
                preprocessed_text,
                max_length=1024,
                padding="max_length",
                truncation=True,
                return_tensors="pt"
            ).to(self.device)
            
            # 요약 생성
            with torch.no_grad():
                summary_ids = self.model.generate(
                    inputs['input_ids'],
                    max_length=max_length,
                    min_length=min_length,
                    num_beams=4,
                    length_penalty=2.0,
                    early_stopping=True,
                    no_repeat_ngram_size=3
                )
            
            # 디코딩
            summary = self.tokenizer.decode(summary_ids[0], skip_special_tokens=True)
            
            return summary.strip()
        
        except Exception as e:
            print(f"⚠️ 요약 생성 오류: {str(e)}")
            return f"요약 생성 실패: {str(e)}"
    
    def _load_articles(self) -> List[Dict]:
        """기사 파일 로드"""
        if not os.path.exists(self.articles_file):
            print(f"❌ 기사 파일을 찾을 수 없습니다: {self.articles_file}")
            print("💡 먼저 1단계(step1_news_collector.py)를 실행하세요.")
            return []
        
        with open(self.articles_file, 'r', encoding='utf-8') as f:
            articles = json.load(f)
        
        return articles
    
    def _load_existing_summaries(self) -> Dict[str, Dict]:
        """기존 요약 결과 로드 (중복 요약 방지)"""
        if not os.path.exists(self.summaries_file):
            return {}
        
        with open(self.summaries_file, 'r', encoding='utf-8') as f:
            summaries_list = json.load(f)
        
        # 해시를 키로 하는 딕셔너리로 변환
        return {s.get('hash', ''): s for s in summaries_list}
    
    def _save_summaries(self, summaries: List[Dict]):
        """요약 결과 저장"""
        with open(self.summaries_file, 'w', encoding='utf-8') as f:
            json.dump(summaries, f, ensure_ascii=False, indent=2)
        
        print(f"\n✅ 요약 결과 저장 완료: {self.summaries_file}")
    
    def summarize_articles(self) -> List[Dict]:
        """모든 기사 요약"""
        articles = self._load_articles()
        
        if not articles:
            return []
        
        print(f"\n{'=' * 60}")
        print("기사 요약 시작")
        print(f"{'=' * 60}")
        print(f"총 {len(articles)}개 기사 발견\n")
        
        # 기존 요약 로드
        existing_summaries = self._load_existing_summaries()
        
        summaries = []
        new_count = 0
        skip_count = 0
        
        for idx, article in enumerate(articles, 1):
            article_hash = article.get('hash', '')
            title = article.get('title', '제목 없음')
            
            # 이미 요약된 기사는 스킵
            if article_hash in existing_summaries:
                print(f"[{idx}/{len(articles)}] ⏭️  스킵: {title[:50]}... (이미 요약됨)")
                summaries.append(existing_summaries[article_hash])
                skip_count += 1
                continue
            
            # 본문 추출
            content = article.get('content', '')
            if not content:
                content = article.get('summary', '')
            
            if not content or len(content.strip()) < 50:
                print(f"[{idx}/{len(articles)}] ⚠️  스킵: {title[:50]}... (본문 없음)")
                continue
            
            # 요약 생성
            print(f"[{idx}/{len(articles)}] 📝 요약 중: {title[:50]}...")
            summary_text = self._summarize_text(content)
            
            # 요약 결과 저장
            summary_data = {
                'hash': article_hash,
                'title': article.get('title', ''),
                'link': article.get('link', ''),
                'source': article.get('source', ''),
                'published': article.get('published', ''),
                'original_content': content[:500] + '...' if len(content) > 500 else content,  # 원본 일부만 저장
                'summary': summary_text,
                'summarized_at': article.get('collected_at', '')
            }
            
            summaries.append(summary_data)
            new_count += 1
        
        print(f"\n{'=' * 60}")
        print(f"✅ 새로 요약: {new_count}개")
        print(f"⏭️  스킵: {skip_count}개")
        print(f"📊 전체 요약: {len(summaries)}개")
        print(f"{'=' * 60}\n")
        
        return summaries
    
    def run(self):
        """메인 실행 함수"""
        summaries = self.summarize_articles()
        
        if summaries:
            self._save_summaries(summaries)
        else:
            print("\n⚠️ 요약할 기사가 없습니다.")
            print("💡 먼저 1단계(step1_news_collector.py)를 실행하여 기사를 수집하세요.")


if __name__ == "__main__":
    summarizer = NewsSummarizer()
    summarizer.run()


