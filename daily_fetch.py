"""
일일 자동 크롤링 스크립트
매일 실행하여 추천 기사를 수집하고 저장합니다.
"""

import os
import json
import re
from datetime import datetime, timedelta
from typing import List, Dict, Optional
from email.utils import parsedate_to_datetime
from difflib import SequenceMatcher
from dotenv import load_dotenv
import requests
import history_manager
import google.generativeai as genai

BASE_DIR = os.path.dirname(__file__)
env_path = os.path.join(BASE_DIR, ".env")
load_dotenv(env_path)

# 환경 변수
NAVER_CLIENT_ID = os.getenv("NAVER_CLIENT_ID", "")
NAVER_CLIENT_SECRET = os.getenv("NAVER_CLIENT_SECRET", "")
GROQ_API_KEY = os.getenv("GROQ_API_KEY", "").strip()
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "").strip()
SLACK_WEBHOOK_URL = os.getenv("SLACK_WEBHOOK_URL", "")

if GEMINI_API_KEY:
    try:
        genai.configure(api_key=GEMINI_API_KEY)
        print("✅ [daily_fetch] Gemini API 키가 로드되었습니다.")
    except Exception as e:
        print(f"Gemini 구성 오류(daily_fetch): {e}")

# 검색 키워드
SEARCH_KEYWORDS = [
    "충남콘텐츠진흥원", 
    "충콘진", 
    "천안그린스타트업타운", 
    "김곡미", 
    "충남콘텐츠코리아랩", 
    "충남콘텐츠기업지원센터", 
    "충남글로벌게임센터", 
    "충남음악창작소", 
    "충남 e스포츠"
]

DAILY_REC_PATH = os.path.join(BASE_DIR, "data", "daily_recommendations.json")


def remove_html_tags(text: str) -> str:
    """HTML 태그 및 중략 표시 제거."""
    if not text:
        return ""
    text = re.sub(r'<[^>]+>', '', text)
    text = re.sub(r'&[a-z]+;', '', text)
    # 중략 표시 제거 (..., … 등)
    text = re.sub(r'\.{2,}', '', text)  # ... 제거
    text = re.sub(r'…+', '', text)  # … 제거
    text = re.sub(r'\s+', ' ', text)
    return text.strip()


def calculate_similarity(text1: str, text2: str) -> float:
    """두 텍스트의 유사도 계산 (0.0 ~ 1.0)."""
    return SequenceMatcher(None, text1.lower(), text2.lower()).ratio()


def extract_key_phrases(text: str) -> set:
    """텍스트에서 핵심 키워드 추출 (숫자, 주요 단어)."""
    import re
    # 숫자 패턴 (133.78%, 20주년 등)
    numbers = set(re.findall(r'\d+\.?\d*%?', text))
    # 주요 키워드 (2글자 이상)
    words = set(re.findall(r'[가-힣]{2,}', text))
    # 중요한 단어만 필터링
    important_words = {w for w in words if len(w) >= 2 and w not in ['년', '월', '일', '시', '분']}
    return numbers | important_words


def remove_duplicate_articles(articles: List[Dict], similarity_threshold: float = 0.90) -> List[Dict]:
    """중복 기사 제거 (제목 유사도 + 본문 키워드 오버랩 조합)."""
    if not articles:
        return []
    
    filtered = []
    seen_articles = []  # 제목과 키워드 저장
    
    for article in articles:
        title = remove_html_tags(article.get("title", ""))
        description = remove_html_tags(article.get("description", ""))
        link = article.get("link", "")
        
        # 링크 중복 체크
        if link in [a.get("link", "") for a in filtered]:
            print(f"🔗 링크 중복 제거: {title[:50]}...")
            continue
        
        # 본문에서 키워드 추출
        article_keywords = extract_key_phrases(f"{title} {description}")
        
        is_duplicate = False
        duplicate_reason = ""
        
        for seen_article in seen_articles:
            seen_title = seen_article["title"]
            seen_keywords = seen_article["keywords"]
            
            # 1. 제목 유사도 체크
            title_sim = calculate_similarity(title, seen_title)
            
            # 2. 키워드 오버랩 체크
            keyword_overlap = 0
            if article_keywords and seen_keywords:
                overlap_count = len(article_keywords & seen_keywords)
                total_unique = len(article_keywords | seen_keywords)
                if total_unique > 0:
                    keyword_overlap = overlap_count / total_unique
            
            # 중복 판단: 제목 유사도가 매우 높거나 (0.90 이상)
            # 제목 유사도가 높고(0.75 이상) 키워드 오버랩도 높은 경우(0.5 이상)
            if title_sim >= similarity_threshold:
                is_duplicate = True
                duplicate_reason = f"제목 유사도 {title_sim:.2f}"
            elif title_sim >= 0.75 and keyword_overlap >= 0.5:
                is_duplicate = True
                duplicate_reason = f"제목 유사도 {title_sim:.2f}, 키워드 오버랩 {keyword_overlap:.2f}"
        
        if is_duplicate:
            print(f"🔄 중복 기사 제거 ({duplicate_reason}): {title[:50]}...")
        else:
            filtered.append(article)
            seen_articles.append({
                "title": title,
                "keywords": article_keywords,
            })
    
    print(f"✅ 중복 제거 완료: {len(articles)}개 → {len(filtered)}개")
    return filtered


def parse_pubdate_to_datetime(pubdate: str) -> Optional[datetime]:
    """RFC 2822 형식의 pubDate를 datetime 객체로 변환."""
    try:
        return parsedate_to_datetime(pubdate)
    except Exception:
        return None


def filter_articles_by_date(articles: List[Dict], days: int = 3) -> List[Dict]:
    """크롤링 시점 기준 N일 이내 기사만 필터링."""
    if not articles:
        return []
    
    cutoff_date = datetime.now() - timedelta(days=days)
    filtered = []
    
    for article in articles:
        pubdate = article.get("pubDate", "")
        if not pubdate:
            continue
        
        article_date = parse_pubdate_to_datetime(pubdate)
        if article_date:
            # timezone-aware datetime을 naive datetime으로 변환
            if article_date.tzinfo is not None:
                article_date = article_date.replace(tzinfo=None)
            
            if article_date >= cutoff_date:
                filtered.append(article)
    
    return filtered


def search_naver_news(keyword: str, display: int = 10):
    """네이버 뉴스 검색."""
    if not NAVER_CLIENT_ID or not NAVER_CLIENT_SECRET:
        return []
    
    url = "https://openapi.naver.com/v1/search/news.json"
    headers = {
        "X-Naver-Client-Id": NAVER_CLIENT_ID,
        "X-Naver-Client-Secret": NAVER_CLIENT_SECRET,
    }
    params = {
        "query": keyword,
        "display": display,
        "sort": "date",
    }
    
    try:
        response = requests.get(url, headers=headers, params=params, timeout=10)
        response.raise_for_status()
        data = response.json()
        return data.get("items", [])
    except Exception:
        return []


def analyze_relevance_with_groq(article):
    """(이름 유지) Gemini API를 사용한 기사 관련도 분석."""
    if not GEMINI_API_KEY:
        return None
    
    title = article.get("title", "")
    description = article.get("description", "")
    
    prompt = f"""다음 뉴스 기사가 충남콘텐츠진흥원과 관련이 있는지 분석해주세요.

중요: 다음 키워드 중 하나라도 정확히 일치하는 경우만 관련이 있다고 판단하세요:
- 충남콘텐츠진흥원
- 충콘진
- 천안그린스타트업타운
- 김곡미
- 충남콘텐츠코리아랩
- 충남콘텐츠기업지원센터
- 충남글로벌게임센터
- 충남음악창작소
- 충남 e스포츠

주의: "충남대학교", "충남경제진흥원", "단국대", "충청남도" 등은 허용된 키워드가 아니므로 관련이 없습니다.

제목: {title}
내용: {description}

다음 형식으로 JSON만 출력하세요:
{{
    "score": 0-100,
    "level": "직접_언급" | "간접_언급" | "언급_없음",
    "reason": "분석 이유",
    "sentences": ["관련 문장1", "관련 문장2"]
}}"""
    try:
        # test_gemini_detailed.py 기준, 안정적으로 동작하는 모델
        model = genai.GenerativeModel("models/gemini-flash-latest")
        response = model.generate_content(
            prompt,
            generation_config={"max_output_tokens": 256, "temperature": 0.3},
        )
        text = (response.text or "").strip()
        if not text:
            return None
        json_match = re.search(r"\{.*\}", text, re.DOTALL)
        if json_match:
            return json.loads(json_match.group())
    except Exception as e:
        print(f"Gemini 관련도 분석 API 오류: {e}")
        return None
    
    return None


def check_exact_keyword_match(content: str, keyword: str) -> bool:
    """정확한 키워드 매칭 (부분 일치 제외)."""
    import re
    # 단어 경계를 고려한 정확한 매칭
    pattern = re.escape(keyword)
    # 단어 경계 또는 공백/구두점으로 구분된 경우만 매칭
    match_pattern = rf'(?:^|[^\w가-힣]){pattern}(?:[^\w가-힣]|$)'
    return bool(re.search(match_pattern, content, re.IGNORECASE))


def analyze_relevance_simple_keyword(article):
    """키워드 기반 관련도 분석 - 정확한 키워드만 허용."""
    title = article.get("title", "")
    description = article.get("description", "")
    content = f"{title} {description}"
    
    # 허용된 키워드 목록 (정확히 일치하는 경우만)
    main_keywords = ["충남콘텐츠진흥원", "충콘진"]
    
    sub_keywords = [
        "천안그린스타트업타운",
        "김곡미",
        "충남콘텐츠코리아랩",
        "충남콘텐츠기업지원센터",
        "충남글로벌게임센터",
        "충남음악창작소",
        "충남 e스포츠",
        "충남e스포츠",
    ]
    
    score = 0
    level = "언급_없음"
    reason = ""
    
    # 정확한 키워드 매칭만 확인
    main_match = any(check_exact_keyword_match(content, keyword) for keyword in main_keywords)
    sub_match = any(check_exact_keyword_match(content, keyword) for keyword in sub_keywords)
    
    if not main_match and not sub_match:
        score = 0
        level = "제외"
        reason = "허용된 키워드가 정확히 일치하지 않음"
    elif main_match and sub_match:
        score = 80
        level = "직접_언급"
        reason = "충남콘텐츠진흥원이 직접 언급되고 하부기관 또는 원장이 언급됨"
    elif main_match:
        score = 60
        level = "간접_언급"
        reason = "충남콘텐츠진흥원이 직접 언급됨"
    elif sub_match:
        score = 40
        level = "간접_언급"
        reason = "하부기관 또는 원장이 언급됨"
    else:
        score = 0
        level = "제외"
        reason = "허용된 키워드가 정확히 일치하지 않음"
    
    return {
        "score": score,
        "level": level,
        "reason": f"[키워드 기반 분석] {reason}",
        "sentences": [],
    }


def analyze_relevance_live(article):
    """기사 관련도 분석 (Groq API)."""
    # 먼저 정확한 키워드 매칭으로 필터링 (필수)
    result = analyze_relevance_simple_keyword(article)
    # 허용된 키워드가 없으면 무조건 제외 (Groq API 호출하지 않음)
    if result.get("score", 0) == 0 or result.get("level") == "제외":
        return result
    
    # 허용된 키워드가 있는 경우에만 Groq API 사용 (선택사항)
    groq_result = analyze_relevance_with_groq(article)
    if groq_result:
        # Groq API 결과가 키워드 필터링 결과와 다르면 키워드 필터링 결과를 우선시
        # (키워드 필터링이 더 정확함)
        if groq_result.get("score", 0) > 0 and result.get("score", 0) == 0:
            # Groq이 관련 있다고 했지만 키워드 필터링에서 제외된 경우
            return result
        return groq_result
    
    return result


def summarize_with_groq(news_content: str, news_title: str = "") -> str | None:
    """(이름 유지) Gemini API를 사용한 자연스러운 문단 형식 요약 생성 (300자 내외)."""
    if not GEMINI_API_KEY:
        return None
    
    # 내용이 너무 길면 핵심 부분만 사용 (3000자까지)
    content_preview = news_content[:3000] if len(news_content) > 3000 else news_content
    
    # 프롬프트: Gemini 웹 인터페이스와 동일한 형식
    prompt = f"""이 기사 한번에 간단히 검토하기 위해 자연어로 400자 내외로 요약해줘. 문장형식으로 알려줘. 별도로 구분할 필요는 없어. 단, 충남콘텐츠진흥원이 포함되어있으면 포함된 내용도 포함해줘.

기사 내용:
{content_preview}"""
    try:
        model = genai.GenerativeModel("models/gemini-flash-latest")
        response = model.generate_content(
            prompt,
            generation_config={"max_output_tokens": 700, "temperature": 0.3},
        )
        content = (response.text or "").strip()
        if not content:
            return None
        
        # HTML 태그만 제거하고 나머지는 Gemini가 생성한 그대로 사용 (후처리 제거)
        content = remove_html_tags(content).strip()
        
        # 최소 길이 확인 (100자 미만이면 너무 짧음)
        if len(content) < 100:
            print(f"⚠️ 요약이 너무 짧습니다 ({len(content)}자).")
            return None
        
        return content.strip()
    except Exception as e:
        print(f"Gemini 요약 API 오류: {e}")
        return None


def check_title_repetition(summary: str, title: str) -> bool:
    """요약이 제목을 반복하는지 확인."""
    if not summary or not title:
        return False
    
    # 제목 정리 (HTML 태그 제거, 공백 정리)
    clean_title = remove_html_tags(title).strip()
    clean_summary = summary.strip()
    
    # 제목이 너무 짧으면 체크하지 않음
    if len(clean_title) < 5:
        return False
    
    # 요약의 첫 50자에 제목의 70% 이상이 포함되어 있으면 반복으로 간주
    title_words = set(clean_title.split())
    if len(title_words) < 2:
        # 단어가 1개면 부분 문자열로 체크
        if clean_title in clean_summary[:100]:
            return True
    else:
        # 첫 50자에서 제목 단어가 70% 이상 포함되면 반복
        summary_first_50 = clean_summary[:50]
        summary_words = set(summary_first_50.split())
        overlap = len(title_words & summary_words)
        if overlap >= len(title_words) * 0.7:
            return True
    
    return False

def summarize_article_overview_live(news_content: str, news_title: str = ""):
    """기사 요약 생성 - Gemini API만 사용 (fallback 없음)."""
    clean_title = remove_html_tags(news_title)
    clean_content = remove_html_tags(news_content)
    
    if not clean_content:
        return "요약할 내용이 없습니다."
    
    # Gemini API만 사용 (fallback 없음 - 실제 요약만 반환)
    groq_result = summarize_with_groq(clean_content, clean_title)
    if groq_result and len(groq_result.strip()) > 0:
        # 제목 반복 체크
        if check_title_repetition(groq_result, clean_title):
            print(f"⚠️ 요약이 제목을 반복하고 있습니다. 재시도합니다.")
            return None
        return groq_result
    
    # 요약 생성 실패 시 None 반환 (fallback으로 본문 일부 반환하지 않음)
    return None


def generate_cardnews_script(news_content: str, news_title: str = "") -> str | None:
    """
    Gemini API를 사용해 카드뉴스용 문구(8장)를 생성.
    - Streamlit 앱에서 사용하는 프롬프트와 동일한 형식으로 생성해서
      Slack 알림에 함께 포함한다.
    """
    if not GEMINI_API_KEY:
        return None
    
    prompt = f"""당신은 충남콘텐츠진흥원의 젊고 센스 있는 SNS 홍보 담당자야. 
아래 뉴스 기사 내용을 바탕으로, 일반 시민(진흥원이 뭘 하는지 잘 모르는 사람)에게 친근하게 다가가는 카드뉴스 문구를 만들어줘. 
독자가 끝까지 스크롤하게 스토리처럼 재미있고 궁금증 유발하는 흐름으로 구성해.

기사 제목: {news_title}

기사 내용: {news_content}

(기사 내용만 사용하고, 기사에 없는 수치·예산·미래 계획은 절대 만들지 마)

규칙 (반드시 지켜):
- 기사에 없는 내용 절대 추가하지 마
- '주도' 대신 '지원', '참여', '협력' 등 사실 기반 동사만 써
- 전문 용어는 일반인도 이해하게 쉽게 풀어 설명해 (예: 송캠프 → 뮤지션들이 함께 곡 쓰는 캠프)
- 숫자·예산 같은 건 최소화하고, 성과의 의미·재미·영향력을 강조해
- 같은 내용 중복 금지, 각 카드는 서로 다른 포인트 담아
- HEAD와 BODY 모두 완전한 문장으로, "..." 줄임표 절대 금지

카드 구성 (총 8장 고정):
1. cover - 가장 큰 성과로 강렬하게 후크
2~6. program / impact / result 등 - 과정·이유·구체 성과 순으로 스토리 풀어가기
7. closing - 앞으로 기대되는 부분 (기사에 언급된 것만!)
8. closing - 홈페이지 유도

HEAD (12~20자 내외):
- 완전한 문장, 후크 필수

BODY (15~30자 내외로 짧게):
- 완전한 구어체 문장, 다음 카드가 기대되게 연결

출력 형식 (번호 1부터, 한국어만):
1. TYPE=cover | HEAD=문구 | IMAGE_KEY=영어 키워드 3~5단어
2. TYPE=program | HEAD=문구 | BODY=문구 | IMAGE_KEY=영어 키워드
3. TYPE=impact | HEAD=문구 | BODY=문구 | IMAGE_KEY=영어 키워드
4. TYPE=result | HEAD=문구 | BODY=문구 | IMAGE_KEY=영어 키워드
5. TYPE=program | HEAD=문구 | BODY=문구 | IMAGE_KEY=영어 키워드
6. TYPE=impact | HEAD=문구 | BODY=문구 | IMAGE_KEY=영어 키워드
7. TYPE=closing | HEAD=문구 | BODY=문구 | IMAGE_KEY=영어 키워드
8. TYPE=closing | HEAD=문구 | BODY=더 자세한 내용은 충남콘텐츠진흥원 홈페이지(www.ccon.kr) 봐! | IMAGE_KEY=website homepage visit

위 형식에 맞게 8줄만 정확히 출력해."""
    try:
        model = genai.GenerativeModel("models/gemini-flash-latest")
        response = model.generate_content(
            prompt,
            generation_config={"max_output_tokens": 2000, "temperature": 0.7},
        )
        content = (response.text or "").strip()
        if not content:
            return None
        return content.strip()
    except Exception as e:
        print(f"Gemini 카드뉴스 API 오류(daily_fetch): {e}")
        return None


def send_slack_notification_with_blocks(blocks: list) -> bool:
    """Slack Webhook으로 Block Kit 형식 알림 전송."""
    if not SLACK_WEBHOOK_URL:
        print("⚠️ SLACK_WEBHOOK_URL이 설정되지 않았습니다.")
        return False
    
    try:
        payload = {"blocks": blocks}
        resp = requests.post(SLACK_WEBHOOK_URL, json=payload, timeout=10)
        if resp.status_code == 200:
            return True
        else:
            print(f"⚠️ Slack 전송 실패: HTTP {resp.status_code}")
            print(f"   응답 내용: {resp.text[:200]}")
            return False
    except Exception as e:
        print(f"⚠️ Slack 알림 전송 오류: {e}")
        return False


def send_slack_notification(message: str) -> bool:
    """Slack Webhook으로 알림 전송 (기존 방식, 호환성 유지)."""
    if not SLACK_WEBHOOK_URL:
        return False
    
    try:
        payload = {"text": message}
        resp = requests.post(SLACK_WEBHOOK_URL, json=payload, timeout=5)
        return resp.status_code == 200
    except Exception as e:
        print(f"Slack 알림 전송 오류: {e}")
        return False


def main():
    """메인 크롤링 함수."""
    print("=" * 50)
    print("충남콘텐츠진흥원 일일 뉴스 크롤링 시작")
    print("=" * 50)
    
    if not NAVER_CLIENT_ID or not NAVER_CLIENT_SECRET:
        print("❌ 네이버 API 키가 설정되지 않았습니다.")
        return
    
    # 모든 키워드로 뉴스 수집
    all_articles = []
    seen_links = set()
    
    for keyword in SEARCH_KEYWORDS:
        print(f"\n🔍 키워드 검색 중: {keyword}")
        articles = search_naver_news(keyword, display=50)
        
        for article in articles:
            link = article.get("link", "")
            if link and link not in seen_links:
                all_articles.append(article)
                seen_links.add(link)
        
        print(f"   → {len(articles)}개 기사 발견 (중복 제외: {len([a for a in articles if a.get('link', '') not in seen_links])}개)")
    
    print(f"\n📊 총 {len(all_articles)}개의 고유 기사 수집 완료")
    
    if not all_articles:
        print("⚠️ 수집된 기사가 없습니다.")
        return
    
    # HTML 태그 제거
    for article in all_articles:
        article["title"] = remove_html_tags(article.get("title", ""))
        article["description"] = remove_html_tags(article.get("description", ""))
    
    # 중복 제거 및 날짜 필터링
    all_articles = remove_duplicate_articles(all_articles)
    all_articles = filter_articles_by_date(all_articles, days=3)
    
    print(f"📅 3일 이내 기사: {len(all_articles)}개")
    
    if not all_articles:
        print("⚠️ 3일 이내 기사가 없습니다.")
        return
    
    # 관련도 분석
    print("\n🤖 관련도 분석 중...")
    analyzed_articles = []
    
    for i, article in enumerate(all_articles, 1):
        print(f"   [{i}/{len(all_articles)}] 분석 중: {article.get('title', '')[:50]}...")
        relevance = analyze_relevance_live(article)
        article["relevance"] = relevance
        article["relevance_score"] = relevance.get("score", 0)
        
        # 관련도가 높은 기사만 요약 생성
        if article["relevance_score"] >= 40:
            print(f"      → 관련도 {article['relevance_score']}점, 요약 생성 중...")
            title = article.get("title", "")
            description = article.get("description", "")
            # 제목을 제외하고 본문(description)만 전달
            overview = summarize_article_overview_live(description, title)
            if overview:
                article["article_overview"] = overview
            else:
                # 요약 생성 실패 시 빈 문자열로 저장 (나중에 재시도 가능하도록)
                article["article_overview"] = ""
                print(f"      ⚠️ 요약 생성 실패 (제목 반복 또는 API 오류)")
        
        analyzed_articles.append(article)
    
    # 같은 내용의 기사들 그룹화하여 관련도 점수 통일
    print("\n🔄 중복 기사 그룹화 및 관련도 점수 통일 중...")
    article_groups = []
    used_indices = set()
    
    for i, article in enumerate(analyzed_articles):
        if i in used_indices:
            continue
        
        # 같은 내용의 기사 찾기
        group = [article]
        title = remove_html_tags(article.get("title", ""))
        desc = remove_html_tags(article.get("description", ""))
        keywords = extract_key_phrases(title) | extract_key_phrases(desc)
        
        for j, other in enumerate(analyzed_articles[i+1:], i+1):
            if j in used_indices:
                continue
            
            other_title = remove_html_tags(other.get("title", ""))
            other_desc = remove_html_tags(other.get("description", ""))
            other_keywords = extract_key_phrases(other_title) | extract_key_phrases(other_desc)
            
            # 핵심 키워드가 많이 겹치고, 제목/내용도 매우 유사하면 같은 그룹
            overlap = len(keywords & other_keywords)
            title_sim = calculate_similarity(title, other_title)
            desc_sim = calculate_similarity(desc, other_desc)
            
            # 같은 기사로 간주하는 조건: 제목 유사도만 체크 (0.95 이상으로 매우 높게 설정)
            if title_sim >= 0.95:
                group.append(other)
                used_indices.add(j)
        
        if len(group) > 1:
            # 그룹 내 최고 점수로 통일
            max_score = max(a.get("relevance_score", 0) for a in group)
            for a in group:
                a["relevance_score"] = max_score
                if a.get("relevance"):
                    a["relevance"]["score"] = max_score
            print(f"   → {len(group)}개 중복 기사 그룹화, 관련도 {max_score}점으로 통일")
        
        article_groups.append(group)
        used_indices.add(i)
    
    # 그룹에서 대표 기사만 선택 (가장 최신 기사 또는 점수가 높은 기사)
    final_articles = []
    for group in article_groups:
        if len(group) == 1:
            final_articles.append(group[0])
        else:
            # 그룹 내에서 가장 최신 기사 선택
            group.sort(key=lambda x: x.get("pubDate", ""), reverse=True)
            final_articles.append(group[0])
            print(f"   → 중복 그룹에서 대표 기사 선택: {group[0].get('title', '')[:50]}...")
    
    analyzed_articles = final_articles
    
    # 관련도 순으로 정렬
    analyzed_articles.sort(key=lambda x: x.get("relevance_score", 0), reverse=True)
    
    # 상위 20개만 저장
    top_articles = analyzed_articles[:20]
    
    # 결과 저장
    now = datetime.now()
    result = {
        "date": now.strftime("%Y-%m-%d"),
        "crawled_at": now.strftime("%Y-%m-%d %H:%M:%S"),  # 크롤링 시각 추가
        "total_found": len(all_articles),
        "total_analyzed": len(analyzed_articles),
        "items": top_articles,
    }
    
    os.makedirs(os.path.dirname(DAILY_REC_PATH), exist_ok=True)
    with open(DAILY_REC_PATH, "w", encoding="utf-8") as f:
        json.dump(result, f, ensure_ascii=False, indent=2)
    
    # Slack 알림은 별도 함수로 분리 (9시에 실행)
    # send_daily_slack_notification() 함수를 별도로 호출


def send_daily_slack_notification():
    """저장된 daily_recommendations.json을 읽어서 Slack에 전송."""
    if not os.path.exists(DAILY_REC_PATH):
        print("⚠️ daily_recommendations.json 파일이 없습니다. 크롤링을 먼저 실행하세요.")
        return False
    
    try:
        with open(DAILY_REC_PATH, "r", encoding="utf-8") as f:
            result = json.load(f)
        
        top_articles = result.get("items", [])
        
        if not top_articles:
            print("⚠️ 저장된 기사가 없습니다.")
            return False
        
        # 관련도 0점인 기사는 제외
        relevant_articles = [a for a in top_articles if a.get("relevance_score", 0) > 0]
        
        if not relevant_articles:
            print("⚠️ 관련도가 있는 기사가 없어 Slack 알림을 전송하지 않습니다.")
            return False
        
        # 슬랙에 모든 관련 기사 표시 (제한 없음)
        max_items = len(relevant_articles)
        
        # Block Kit 형식으로 메시지 구성
        blocks = [
            {
                "type": "header",
                "text": {
                    "type": "plain_text",
                    "text": "🌅 오늘의 자동 추천 기사 목록",
                    "emoji": True
                }
            },
            {
                "type": "section",
                "fields": [
                    {
                        "type": "mrkdwn",
                        "text": f"*날짜:* {result['date']}"
                    },
                    {
                        "type": "mrkdwn",
                        "text": f"*총 수집 기사:* {result['total_found']}개"
                    },
                    {
                        "type": "mrkdwn",
                        "text": f"*저장된 기사(상위):* {len(relevant_articles)}개"
                    }
                ]
            },
            {"type": "divider"}
        ]
        
        # 각 기사마다 블록 추가 (관련도 있는 기사만, 최대 10개로 제한 - Slack blocks 제한 고려)
        max_articles_for_slack = min(max_items, 10)  # Slack blocks 제한 고려
        for idx, art in enumerate(relevant_articles[:max_articles_for_slack], 1):
            title = art.get("title", "")
            link = art.get("link", "")
            score = art.get("relevance_score", 0)
            level = art.get("relevance", {}).get("level", "")
            overview = art.get("article_overview", "") or "(요약 없음)"
            
            # 제목이 너무 길면 자르기
            title_display = title[:80] + "..." if len(title) > 80 else title
            
            # overview 정리 (마크다운 특수문자 이스케이프 및 줄바꿈 제거)
            overview_clean = overview[:250].replace("*", "").replace("_", "").replace("`", "").replace("\n", " ").strip()
            if len(overview) > 250:
                overview_clean += "..."
            
            # 기사 정보 섹션 (더 단순한 형식)
            blocks.append({
                "type": "section",
                "text": {
                    "type": "mrkdwn",
                    "text": f"*{idx}. {title_display}*\n관련도: {score}점 | 요약: {overview_clean}"
                }
            })
            
            # 버튼 액션
            blocks.append({
                "type": "actions",
                "elements": [
                    {
                        "type": "button",
                        "text": {
                            "type": "plain_text",
                            "text": f"{idx}번 문구 생성",
                            "emoji": False
                        },
                        "style": "primary",
                        "value": str(idx),
                        "action_id": f"gen_{idx}"
                    },
                    {
                        "type": "button",
                        "text": {
                            "type": "plain_text",
                            "text": "원문 보기",
                            "emoji": False
                        },
                        "url": link,
                        "action_id": f"view_{idx}"
                    }
                ]
            })
            
            blocks.append({"type": "divider"})
        
        # 하단 안내
        blocks.append({
            "type": "context",
            "elements": [
                {
                    "type": "mrkdwn",
                    "text": "💡 버튼을 클릭하거나 `/cardnews 번호` 명령어로 카드뉴스 문구를 생성할 수 있습니다."
                }
            ]
        })
        
        ok = send_slack_notification_with_blocks(blocks)
        if ok:
            print("✅ Slack으로 오늘의 추천 기사 목록을 전송했습니다.")
            return True
        else:
            print("⚠️ Slack 알림 전송에 실패했습니다. SLACK_WEBHOOK_URL을 확인하세요.")
            return False
    except Exception as e:
        print(f"⚠️ Slack 알림 전송 중 오류: {e}")
        return False


if __name__ == "__main__":
    # 명령줄 인자로 'slack-only'가 있으면 슬랙 전송만, 없으면 크롤링만
    import sys
    if len(sys.argv) > 1 and sys.argv[1] == "slack-only":
        send_daily_slack_notification()
    else:
        # 크롤링만 실행 (슬랙 전송은 별도 스크립트에서)
        main()

