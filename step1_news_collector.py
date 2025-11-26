"""
1단계: 뉴스 기사 자동 수집
RSS 피드를 통해 뉴스 기사를 수집하고 JSON 형식으로 저장합니다.
"""

import feedparser
import requests
from bs4 import BeautifulSoup
import json
import os
import hashlib
from datetime import datetime
from typing import List, Dict
import config


class NewsCollector:
    """뉴스 기사 수집 클래스"""
    
    def __init__(self):
        self.data_dir = config.DATA_DIR
        self.articles_file = os.path.join(self.data_dir, config.ARTICLES_FILE)
        self.hash_file = os.path.join(self.data_dir, config.HASH_FILE)
        self.keywords = config.NEWS_KEYWORDS
        self.rss_feeds = config.RSS_FEEDS
        self.max_articles = config.MAX_ARTICLES_PER_FEED
        
        # 디렉토리 생성
        os.makedirs(self.data_dir, exist_ok=True)
        
        # 기존 해시 로드
        self.existing_hashes = self._load_hashes()
    
    def _load_hashes(self) -> set:
        """기존 기사 해시 로드 (중복 체크용)"""
        if os.path.exists(self.hash_file):
            with open(self.hash_file, 'r', encoding='utf-8') as f:
                return set(line.strip() for line in f if line.strip())
        return set()
    
    def _save_hash(self, article_hash: str):
        """기사 해시 저장"""
        with open(self.hash_file, 'a', encoding='utf-8') as f:
            f.write(article_hash + '\n')
        self.existing_hashes.add(article_hash)
    
    def _get_article_hash(self, title: str, link: str) -> str:
        """기사 고유 해시 생성"""
        content = f"{title}{link}"
        return hashlib.md5(content.encode('utf-8')).hexdigest()
    
    def _fetch_article_content(self, link: str) -> str:
        """기사 본문 추출"""
        try:
            headers = {
                'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
            }
            response = requests.get(link, headers=headers, timeout=10)
            response.encoding = 'utf-8'
            
            soup = BeautifulSoup(response.text, 'html.parser')
            
            # 네이버 뉴스 본문 추출
            article_body = soup.find('div', {'id': 'articleBodyContents'})
            if article_body:
                # 스크립트 태그 제거
                for script in article_body.find_all('script'):
                    script.decompose()
                return article_body.get_text(strip=True)
            
            # 다음 뉴스 본문 추출
            article_body = soup.find('div', {'class': 'article_view'})
            if article_body:
                return article_body.get_text(strip=True)
            
            # 연합뉴스 본문 추출
            article_body = soup.find('article', {'class': 'story-news article'})
            if article_body:
                return article_body.get_text(strip=True)
            
            # 일반적인 본문 추출 시도
            article_body = soup.find('article') or soup.find('div', {'class': 'article'})
            if article_body:
                return article_body.get_text(strip=True)
            
            return ""
        except Exception as e:
            print(f"본문 추출 실패 ({link}): {str(e)}")
            return ""
    
    def _contains_keyword(self, text: str) -> bool:
        """텍스트에 키워드가 포함되어 있는지 확인"""
        text_lower = text.lower()
        return any(keyword.lower() in text_lower for keyword in self.keywords)
    
    def _parse_rss_feed(self, feed_name: str, feed_url: str) -> List[Dict]:
        """RSS 피드 파싱"""
        articles = []
        print(f"\n[{feed_name}] 피드 수집 중...")
        
        try:
            feed = feedparser.parse(feed_url)
            
            if feed.bozo and feed.bozo_exception:
                print(f"  ⚠️ RSS 파싱 오류: {feed.bozo_exception}")
                return articles
            
            count = 0
            for entry in feed.entries[:self.max_articles]:
                title = entry.get('title', '')
                link = entry.get('link', '')
                published = entry.get('published', '')
                summary = entry.get('summary', '')
                
                # 키워드 필터링
                if not (self._contains_keyword(title) or self._contains_keyword(summary)):
                    continue
                
                # 중복 체크
                article_hash = self._get_article_hash(title, link)
                if article_hash in self.existing_hashes:
                    continue
                
                # 본문 추출
                print(f"  📰 기사 수집 중: {title[:50]}...")
                content = self._fetch_article_content(link)
                
                if not content:
                    content = summary  # 본문 추출 실패 시 요약 사용
                
                article = {
                    'title': title,
                    'link': link,
                    'published': published,
                    'summary': summary,
                    'content': content,
                    'source': feed_name,
                    'collected_at': datetime.now().isoformat(),
                    'hash': article_hash
                }
                
                articles.append(article)
                self._save_hash(article_hash)
                count += 1
            
            print(f"  ✅ {count}개 기사 수집 완료")
            
        except Exception as e:
            print(f"  ❌ 피드 수집 실패: {str(e)}")
        
        return articles
    
    def collect_news(self) -> List[Dict]:
        """모든 RSS 피드에서 뉴스 수집"""
        all_articles = []
        
        print("=" * 60)
        print("뉴스 기사 자동 수집 시작")
        print("=" * 60)
        print(f"검색 키워드: {', '.join(self.keywords)}")
        print(f"RSS 피드 수: {len(self.rss_feeds)}개\n")
        
        for feed_name, feed_url in self.rss_feeds.items():
            articles = self._parse_rss_feed(feed_name, feed_url)
            all_articles.extend(articles)
        
        return all_articles
    
    def save_articles(self, articles: List[Dict]):
        """기사 리스트를 JSON 파일로 저장"""
        # 기존 기사 로드
        existing_articles = []
        if os.path.exists(self.articles_file):
            with open(self.articles_file, 'r', encoding='utf-8') as f:
                existing_articles = json.load(f)
        
        # 새 기사 추가 (중복 제거)
        existing_hashes = {article.get('hash') for article in existing_articles}
        new_articles = [
            article for article in articles 
            if article.get('hash') not in existing_hashes
        ]
        
        # 기존 기사와 새 기사 합치기
        all_articles = existing_articles + new_articles
        
        # 최신순으로 정렬 (published 기준)
        all_articles.sort(
            key=lambda x: x.get('published', ''),
            reverse=True
        )
        
        # 저장
        with open(self.articles_file, 'w', encoding='utf-8') as f:
            json.dump(all_articles, f, ensure_ascii=False, indent=2)
        
        print(f"\n{'=' * 60}")
        print(f"✅ 총 {len(new_articles)}개 새 기사 추가")
        print(f"✅ 전체 {len(all_articles)}개 기사 저장 완료")
        print(f"📁 저장 위치: {self.articles_file}")
        print(f"{'=' * 60}\n")
    
    def run(self):
        """메인 실행 함수"""
        articles = self.collect_news()
        
        if articles:
            self.save_articles(articles)
        else:
            print("\n⚠️ 수집된 기사가 없습니다.")


if __name__ == "__main__":
    collector = NewsCollector()
    collector.run()


