"""
충남콘텐츠진흥원 카드뉴스 자동화 Streamlit 앱
"""

import os
import json
import re
import subprocess
import sys
from datetime import datetime, timedelta
from typing import List, Dict, Optional
from email.utils import parsedate_to_datetime
from difflib import SequenceMatcher
from collections import defaultdict

import streamlit as st
import requests
from dotenv import load_dotenv
from PIL import Image, ImageDraw, ImageFont
import io
import zipfile
import tempfile
import os
from pathlib import Path
import google.generativeai as genai


# history_manager 모듈 import
try:
    import history_manager
except ImportError:
    import sys
    import os
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import history_manager

# =========================
# 환경 설정
# =========================

BASE_DIR = os.path.dirname(__file__)
env_path = os.path.join(BASE_DIR, ".env")
load_dotenv(env_path, override=True)  # override=True로 최신 값 로드

NAVER_CLIENT_ID = os.getenv("NAVER_CLIENT_ID", "")
NAVER_CLIENT_SECRET = os.getenv("NAVER_CLIENT_SECRET", "")
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "").strip()
GEMINI_API_KEY_2 = os.getenv("GEMINI_API_KEY_2", "").strip()
GEMINI_API_KEY_3 = os.getenv("GEMINI_API_KEY_3", "").strip()
GEMINI_API_KEY_4 = os.getenv("GEMINI_API_KEY_4", "").strip()
PERPLEXITY_API_KEY = os.getenv("PERPLEXITY_API_KEY", "").strip()  # 공백 제거
DEEPSEEK_API_KEY = os.getenv("DEEPSEEK_API_KEY", "").strip()
SLACK_WEBHOOK_URL = os.getenv("SLACK_WEBHOOK_URL", "")

# 테스트 모드 설정 (이미지 구현 테스트용)
# TEST_MODE=True로 설정하면 크롤링 1개만, 원문요약/카드뉴스 문구는 한번만 생성
TEST_MODE = os.getenv("TEST_MODE", "False").lower() == "true"

# 여러 개의 Gemini 키를 리스트로 관리 (비어있는 값은 제외)
GEMINI_API_KEYS: list[str] = [
    key for key in [
        GEMINI_API_KEY,
        GEMINI_API_KEY_2,
        GEMINI_API_KEY_3,
        GEMINI_API_KEY_4,
    ] if key
]

CURRENT_GEMINI_KEY_INDEX: int = 0

# Gemini API 쿼터 관리 시스템
GEMINI_QUOTA_FILE = os.path.join(BASE_DIR, "data", "gemini_quota.json")
GEMINI_DAILY_LIMIT = 20  # 하루 20회 제한
GEMINI_WARNING_THRESHOLD = 15  # 15회 사용 시 경고

def load_gemini_quota() -> Dict[str, Dict]:
    """Gemini API 키별 사용량 로드."""
    if os.path.exists(GEMINI_QUOTA_FILE):
        try:
            with open(GEMINI_QUOTA_FILE, "r", encoding="utf-8") as f:
                return json.load(f)
        except:
            return {}
    return {}

def save_gemini_quota(quota_data: Dict[str, Dict]):
    """Gemini API 키별 사용량 저장."""
    os.makedirs(os.path.dirname(GEMINI_QUOTA_FILE), exist_ok=True)
    try:
        with open(GEMINI_QUOTA_FILE, "w", encoding="utf-8") as f:
            json.dump(quota_data, f, ensure_ascii=False, indent=2)
        # 파일이 제대로 저장되었는지 확인
        import time
        time.sleep(0.1)  # 파일 시스템 동기화를 위한 짧은 대기
    except Exception as e:
        print(f"⚠️ Gemini 쿼터 저장 오류: {e}")

def reset_daily_quota_if_needed(quota_data: Dict[str, Dict]) -> Dict[str, Dict]:
    """날짜가 바뀌면 일일 사용량 리셋."""
    today = datetime.now().strftime("%Y-%m-%d")
    updated = False
    
    for key_index in range(len(GEMINI_API_KEYS)):
        key_id = f"key_{key_index + 1}"
        if key_id not in quota_data:
            quota_data[key_id] = {"date": today, "count": 0, "last_reset": today}
            updated = True
        elif quota_data[key_id].get("date") != today:
            quota_data[key_id]["date"] = today
            quota_data[key_id]["count"] = 0
            quota_data[key_id]["last_reset"] = today
            updated = True
    
    if updated:
        save_gemini_quota(quota_data)
    
    return quota_data

def check_gemini_quota(key_index: int) -> tuple[int, bool, bool]:
    """Gemini API 쿼터 체크 (사용량 증가 없이). (current_count, is_warning, is_exceeded)"""
    quota_data = load_gemini_quota()
    quota_data = reset_daily_quota_if_needed(quota_data)
    
    key_id = f"key_{key_index + 1}"
    if key_id not in quota_data:
        quota_data[key_id] = {"date": datetime.now().strftime("%Y-%m-%d"), "count": 0}
    
    current_count = quota_data[key_id].get("count", 0)
    is_warning = current_count >= GEMINI_WARNING_THRESHOLD
    is_exceeded = current_count >= GEMINI_DAILY_LIMIT
    
    return current_count, is_warning, is_exceeded

def increment_gemini_usage(key_index: int) -> tuple[int, bool]:
    """Gemini API 사용량 증가 및 쿼터 체크. (current_count, is_warning)"""
    quota_data = load_gemini_quota()
    quota_data = reset_daily_quota_if_needed(quota_data)
    
    key_id = f"key_{key_index + 1}"
    if key_id not in quota_data:
        quota_data[key_id] = {"date": datetime.now().strftime("%Y-%m-%d"), "count": 0}
    
    quota_data[key_id]["count"] = quota_data[key_id].get("count", 0) + 1
    current_count = quota_data[key_id]["count"]
    
    save_gemini_quota(quota_data)
    
    # 경고 여부 확인
    is_warning = current_count >= GEMINI_WARNING_THRESHOLD
    
    return current_count, is_warning

def sync_quota_to_exceeded(key_index: int):
    """429 에러 발생 시 로컬 쿼터 파일을 실제 상태(초과)로 동기화."""
    quota_data = load_gemini_quota()
    quota_data = reset_daily_quota_if_needed(quota_data)
    
    key_id = f"key_{key_index + 1}"
    if key_id not in quota_data:
        quota_data[key_id] = {"date": datetime.now().strftime("%Y-%m-%d"), "count": 0}
    
    # 실제 API에서 쿼터 초과가 발생했으므로 로컬 파일도 초과 상태로 동기화
    quota_data[key_id]["count"] = GEMINI_DAILY_LIMIT
    save_gemini_quota(quota_data)
    
    print(f"🔄 키 {key_index + 1}의 쿼터 상태를 실제 API 상태로 동기화했습니다. (20/20회로 설정)")

def get_gemini_quota_status() -> Dict[str, Dict]:
    """모든 키의 쿼터 상태 반환."""
    quota_data = load_gemini_quota()
    quota_data = reset_daily_quota_if_needed(quota_data)
    
    status = {}
    for key_index in range(len(GEMINI_API_KEYS)):
        key_id = f"key_{key_index + 1}"
        count = quota_data.get(key_id, {}).get("count", 0)
        status[f"키 {key_index + 1}"] = {
            "count": count,
            "limit": GEMINI_DAILY_LIMIT,
            "remaining": max(0, GEMINI_DAILY_LIMIT - count),
            "is_warning": count >= GEMINI_WARNING_THRESHOLD,
            "is_exceeded": count >= GEMINI_DAILY_LIMIT,
        }
    
    return status

if not GEMINI_API_KEYS:
    print("⚠️ GEMINI_API_KEY(들)가 설정되지 않았습니다. Gemini 기반 기능이 동작하지 않습니다.")
else:
    # 초기 구성은 첫 번째 키로 한 번만 해 둔다 (실제 호출 시에도 매번 재구성함)
    try:
        genai.configure(api_key=GEMINI_API_KEYS[0])
        print(f"✅ Gemini API 키 {len(GEMINI_API_KEYS)}개가 로드되었습니다. (첫 번째 키로 초기화)")
        # 쿼터 시스템 초기화
        reset_daily_quota_if_needed({})
    except Exception as e:
        print(f"Gemini 구성 오류: {e}")

# 뉴스 수집 키워드 (김곡미 추가)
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
FIXED_QUERY = "충남콘텐츠진흥원"
DAILY_REC_PATH = os.path.join(BASE_DIR, "data", "daily_recommendations.json")

st.set_page_config(
    page_title="충남콘텐츠진흥원 카드뉴스 자동화",
    page_icon="🎨",
    layout="wide",
)

# =========================
# Material Design 3 색상 팔레트
# =========================

COLORS = {
    "primary": "#6750A4",  # Material Design 3 Primary
    "on_primary": "#FFFFFF",
    "primary_container": "#EADDFF",
    "on_primary_container": "#21005D",
    "secondary": "#625B71",
    "on_secondary": "#FFFFFF",
    "secondary_container": "#E8DEF8",
    "on_secondary_container": "#1D192B",
    "tertiary": "#7D5260",
    "on_tertiary": "#FFFFFF",
    "error": "#BA1A1A",
    "on_error": "#FFFFFF",
    "surface": "#FFFBFE",
    "on_surface": "#1C1B1F",
    "surface_variant": "#E7E0EC",
    "on_surface_variant": "#49454F",
    "outline": "#79747E",
    "outline_variant": "#CAC4D0",
    "shadow": "#000000",
    "scrim": "#000000",
    "inverse_surface": "#313033",
    "inverse_on_surface": "#F4EFF4",
    "inverse_primary": "#D0BCFF",
    # 기존 브랜드 색상 유지
    "red": "#D81718",
    "navy": "#1C2F63",
    "gold": "#C7A032",
    "black": "#231815",
    "gray": "#9EA0A2",
    "white": "#FFFFFF",
    "bg_beige": "#F5E6D3",
    "bg_peach": "#E8D4C0",
}

# =========================
# 유틸 함수
# =========================

def hex_to_rgb(hex_color: str) -> tuple[int, int, int]:
    """HEX 색상을 RGB로 변환."""
    hex_color = hex_color.lstrip("#")
    return tuple(int(hex_color[i : i + 2], 16) for i in (0, 2, 4))


def create_gradient_background(width: int, height: int, color1: str, color2: str) -> Image.Image:
    """그라데이션 배경 생성."""
    img = Image.new("RGB", (width, height))
    pixels = img.load()
    
    rgb1 = hex_to_rgb(color1)
    rgb2 = hex_to_rgb(color2)
    
    for y in range(height):
        ratio = y / height
        r = int(rgb1[0] * (1 - ratio) + rgb2[0] * ratio)
        g = int(rgb1[1] * (1 - ratio) + rgb2[1] * ratio)
        b = int(rgb1[2] * (1 - ratio) + rgb2[2] * ratio)
        for x in range(width):
            pixels[x, y] = (r, g, b)
    
    return img


def get_font(size: int, bold: bool = False) -> ImageFont:
    """폰트 로드."""
    font_dir = os.path.join(BASE_DIR, "fonts")
    
    if bold:
        font_paths = [
            os.path.join(font_dir, "NanumSquareEB.ttf"),
            os.path.join(font_dir, "NanumSquareB.ttf"),
            os.path.join(font_dir, "SpoqaHanSansNeo-Bold.ttf"),
            os.path.join(font_dir, "GodoB.ttf"),
        ]
    else:
        font_paths = [
            os.path.join(font_dir, "NanumSquareR.ttf"),
            os.path.join(font_dir, "SpoqaHanSansNeo-Regular.ttf"),
            os.path.join(font_dir, "GodoM.ttf"),
        ]
    
    for font_path in font_paths:
        if os.path.exists(font_path):
            try:
                return ImageFont.truetype(font_path, size)
            except Exception:
                continue
    
    return ImageFont.load_default()


def get_text_size(text: str, font: ImageFont) -> tuple[int, int]:
    """텍스트 크기 계산."""
    try:
        bbox = font.getbbox(text)
        return (bbox[2] - bbox[0], bbox[3] - bbox[1])
    except Exception:
        return (len(text) * 20, 30)


def wrap_text(text: str, font: ImageFont, max_width: int) -> List[str]:
    """텍스트 자동 줄바꿈."""
    words = text.split()
    lines = []
    current_line = ""
    
    for word in words:
        test_line = f"{current_line} {word}" if current_line else word
        width, _ = get_text_size(test_line, font)
        
        if width <= max_width:
            current_line = test_line
        else:
            if current_line:
                lines.append(current_line)
            current_line = word
    
    if current_line:
        lines.append(current_line)
    
    return lines


def parse_pubdate(pubdate: str) -> str:
    """RFC 2822 형식의 pubDate를 한국어 형식으로 변환."""
    try:
        dt = parsedate_to_datetime(pubdate)
        weekdays = ["월", "화", "수", "목", "금", "토", "일"]
        weekday = weekdays[dt.weekday()]
        return f"{dt.month}월 {dt.day}일({weekday}) {dt.hour}:{dt.minute:02d}"
    except Exception:
        return pubdate


def parse_pubdate_to_datetime(pubdate: str) -> Optional[datetime]:
    """RFC 2822 형식의 pubDate를 datetime 객체로 변환."""
    try:
        return parsedate_to_datetime(pubdate)
    except Exception:
        return None


def remove_html_tags(text: str) -> str:
    """HTML 태그 제거."""
    if not text:
        return ""
    # <b>, </b> 등 모든 HTML 태그 제거
    text = re.sub(r'<[^>]+>', '', text)
    # HTML 엔티티 제거
    text = re.sub(r'&[a-z]+;', '', text)
    # 연속된 공백 정리
    text = re.sub(r'\s+', ' ', text)
    return text.strip()


def normalize_ellipsis(text: str) -> str:
    """
    '...', '…' 같은 줄임표를 모두 일반 마침표로 정리.
    - 요약/카드뉴스 문구에서 중간에 끊긴 느낌을 줄이기 위해 사용
    """
    if not text:
        return text
    # 유니코드 줄임표 제거 또는 마침표로 변경
    text = text.replace("…", ".")
    # 점 3개 이상 연속 → 마침표 1개로
    text = re.sub(r"\.{3,}", ".", text)
    # 마침표 여러 개 연속 → 하나로
    text = re.sub(r"\.{2,}", ".", text)
    return text


def calculate_similarity(text1: str, text2: str) -> float:
    """두 텍스트의 유사도 계산 (0.0 ~ 1.0)."""
    return SequenceMatcher(None, text1.lower(), text2.lower()).ratio()


def remove_duplicate_articles(articles: List[Dict], similarity_threshold: float = 0.85) -> List[Dict]:
    """중복 기사 제거 (제목과 내용 유사도 기반)."""
    if not articles:
        return []
    
    filtered = []
    seen_titles = {}
    
    for article in articles:
        title = remove_html_tags(article.get("title", ""))
        description = remove_html_tags(article.get("description", ""))
        link = article.get("link", "")
        
        # 링크가 같으면 중복
        if link in [a.get("link", "") for a in filtered]:
            continue
        
        # 제목 유사도 체크
        is_duplicate = False
        for seen_title, seen_article in seen_titles.items():
            title_sim = calculate_similarity(title, seen_title)
            desc_sim = calculate_similarity(description, remove_html_tags(seen_article.get("description", "")))
            
            # 제목이 매우 유사하거나 (제목+내용이 유사하면) 중복으로 간주
            if title_sim >= similarity_threshold or (title_sim >= 0.7 and desc_sim >= 0.8):
                is_duplicate = True
                break
        
        if not is_duplicate:
            filtered.append(article)
            seen_titles[title] = article
    
    return filtered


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


def group_articles_by_date(articles: List[Dict]) -> Dict[str, List[Dict]]:
    """기사를 날짜별로 그룹화."""
    grouped = defaultdict(list)
    
    for article in articles:
        pubdate = article.get("pubDate", "")
        if not pubdate:
            continue
        
        article_date = parse_pubdate_to_datetime(pubdate)
        if article_date:
            date_key = article_date.strftime("%Y-%m-%d")
            grouped[date_key].append(article)
    
    # 각 날짜 그룹 내에서 관련도 점수로 정렬
    for date_key in grouped:
        grouped[date_key].sort(key=lambda x: x.get("relevance_score", 0), reverse=True)
    
    return grouped


def send_slack_notification(message: str) -> bool:
    """Slack Webhook으로 알림 전송."""
    if not SLACK_WEBHOOK_URL:
        return False
    
    try:
        payload = {"text": message}
        response = requests.post(SLACK_WEBHOOK_URL, json=payload, timeout=5)
        return response.status_code == 200
    except Exception:
        return False


def load_daily_recommendations() -> Dict | None:
    """일일 추천 기사 로드."""
    if not os.path.exists(DAILY_REC_PATH):
        return None
    
    try:
        with open(DAILY_REC_PATH, "r", encoding="utf-8") as f:
            data = json.load(f)
            return data
    except Exception as e:
        st.error(f"파일 로드 오류: {e}")
        return None

# =========================
# Gemini API 함수 (관련도 분석)
# =========================

def analyze_relevance_with_groq(article: Dict) -> Dict | None:
    """
    (이름은 유지) Gemini API를 사용한 기사 관련도 분석.
    """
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


def fetch_article_content(link: str) -> str:
    """기사 링크에서 본문 내용을 크롤링."""
    try:
        response = requests.get(link, timeout=15, headers={
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
        })
        response.raise_for_status()
        html = response.text
        
        # 네이버 뉴스 본문 추출
        import re
        # 네이버 뉴스 본문 패턴 (여러 패턴 시도)
        patterns = [
            r'<div[^>]*id="articleBodyContents"[^>]*>(.*?)</div>',
            r'<div[^>]*class="go_trans _article_content"[^>]*>(.*?)</div>',
            r'<div[^>]*class="_article_body_contents"[^>]*>(.*?)</div>',
            r'<div[^>]*class="news_end_body_body"[^>]*>(.*?)</div>',
            r'<div[^>]*id="newsEndContents"[^>]*>(.*?)</div>',
            r'<div[^>]*class="article_body"[^>]*>(.*?)</div>',
        ]
        
        for pattern in patterns:
            match = re.search(pattern, html, re.DOTALL)
            if match:
                content = match.group(1)
                # HTML 태그 제거
                content = remove_html_tags(content)
                if len(content.strip()) > 100:  # 최소 100자 이상이어야 유효한 본문
                    return content[:3000]  # 최대 3000자
        
        # 패턴 매칭 실패 시 전체 HTML에서 텍스트 추출 시도
        # 스크립트와 스타일 태그 제거 후 텍스트만 추출
        html_clean = re.sub(r'<script[^>]*>.*?</script>', '', html, flags=re.DOTALL | re.IGNORECASE)
        html_clean = re.sub(r'<style[^>]*>.*?</style>', '', html_clean, flags=re.DOTALL | re.IGNORECASE)
        text_content = remove_html_tags(html_clean)
        
        # 본문으로 보이는 긴 텍스트 블록 찾기 (500자 이상)
        sentences = text_content.split('.')
        long_blocks = []
        current_block = ""
        for sentence in sentences:
            current_block += sentence + "."
            if len(current_block) > 500:
                long_blocks.append(current_block)
                current_block = ""
        
        if long_blocks:
            return " ".join(long_blocks[:3])[:3000]  # 최대 3개 블록, 3000자
        
        # 마지막 시도: 전체 텍스트에서 키워드 주변 텍스트 추출
        keywords = ["충남콘텐츠진흥원", "김곡미", "그린스타트업타운"]
        for keyword in keywords:
            if keyword in text_content:
                idx = text_content.find(keyword)
                start = max(0, idx - 500)
                end = min(len(text_content), idx + 1000)
                return text_content[start:end]
        
        return ""
    except Exception as e:
        print(f"기사 본문 크롤링 오류 ({link}): {e}")
        import traceback
        traceback.print_exc()
        return ""


def analyze_relevance_simple_keyword(article: Dict) -> Dict:
    """키워드 기반 관련도 분석 - 정확한 키워드만 허용."""
    title = article.get("title", "")
    description = article.get("description", "")
    
    # 기사 본문도 크롤링하여 확인 (description에 키워드가 없을 경우)
    content = f"{title} {description}"
    
    # description에 키워드가 없으면 본문 크롤링 시도
    keywords_to_check = ["충남콘텐츠진흥원", "충콘진", "김곡미", "천안그린스타트업타운", "그린스타트업타운"]
    has_keyword_in_desc = any(check_exact_keyword_match(content, kw) for kw in keywords_to_check)
    
    if not has_keyword_in_desc:
        link = article.get("link", "")
        if link:
            article_content = fetch_article_content(link)
            if article_content:
                content = f"{title} {description} {article_content}"
                print(f"📄 본문 크롤링 완료: {link[:50]}... (본문 길이: {len(article_content)}자)")
            else:
                print(f"⚠️ 본문 크롤링 실패: {link[:50]}...")
    
    # 허용된 키워드 목록 (정확히 일치하는 경우만)
    allowed_keywords = [
        "충남콘텐츠진흥원",
        "충콘진",
        "천안그린스타트업타운",
        "김곡미",
        "충남콘텐츠코리아랩",
        "충남콘텐츠기업지원센터",
        "충남글로벌게임센터",
        "충남음악창작소",
        "충남 e스포츠",
        "충남e스포츠",  # 공백 없는 버전도 허용
    ]
    
    # 메인 키워드
    main_keywords = ["충남콘텐츠진흥원", "충콘진"]
    
    # 서브 키워드 (하부기관 및 인물)
    sub_keywords = [
        "천안그린스타트업타운",
        "그린스타트업타운",  # "천안" 없이도 매칭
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
    
    # 허용되지 않은 키워드가 포함되어 있으면 제외
    # 예: "충남경제진흥원"은 "충남콘텐츠진흥원"과 부분 일치하지만 허용 키워드가 아님
    content_lower = content.lower()
    if not main_match and not sub_match:
        # 허용된 키워드가 없으면 제외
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


def analyze_relevance_live(article: Dict) -> Dict:
    """기사 관련도 분석 (Gemini API)."""
    # 먼저 정확한 키워드 매칭으로 필터링 (필수)
    result = analyze_relevance_simple_keyword(article)
    # 허용된 키워드가 없으면 무조건 제외 (Gemini API 호출하지 않음)
    if result.get("score", 0) == 0 or result.get("level") == "제외":
        return result
    
    # 허용된 키워드가 있는 경우에만 Gemini API 사용 (선택사항)
    groq_result = analyze_relevance_with_groq(article)
    if groq_result:
        # Gemini API 결과가 키워드 필터링 결과와 다르면 키워드 필터링 결과를 우선시
        # (키워드 필터링이 더 정확함)
        if groq_result.get("score", 0) > 0 and result.get("score", 0) == 0:
            # Gemini가 관련 있다고 했지만 키워드 필터링에서 제외된 경우
            return result
        return groq_result
    
    return result


def summarize_with_perplexity(news_content: str, news_title: str = "") -> str:
    """Perplexity API를 사용한 요약 생성."""
    if not PERPLEXITY_API_KEY:
        return None
    
    try:
        url = "https://api.perplexity.ai/chat/completions"
        headers = {
            "Authorization": f"Bearer {PERPLEXITY_API_KEY}",
            "Content-Type": "application/json",
        }
        
        prompt = f"""다음 뉴스 기사를 읽고, 500자 내외로 완전한 요약을 작성해주세요.

⚠️ 중요 규칙:
- 반드시 450자 이상 550자 이내로 작성하세요.
- 중략(...)이나 줄임표를 사용하지 마세요.
- 완전한 문장으로 끝나야 합니다.
- 기사의 핵심 내용을 빠짐없이 포함하세요.

제목: {news_title}
내용: {news_content}

위 기사의 핵심 내용을 500자 내외로 완전하게 요약해주세요."""
        
        data = {
            # 안정성/속도 우선: 더 가벼운 모델 사용
            "model": "llama-3.3-8b-instant",
            "messages": [
                {
                    "role": "system",
                    "content": "You are a helpful assistant that summarizes news articles in Korean."
                },
                {
                    "role": "user",
                    "content": prompt
                }
            ],
            "max_tokens": 600,
            "temperature": 0.3,
        }
        
        response = requests.post(url, headers=headers, json=data, timeout=30)
        response.raise_for_status()
        result = response.json()
        
        if "choices" in result and len(result["choices"]) > 0:
            content = result["choices"][0]["message"]["content"]
            content = remove_html_tags(content).strip()
            content = normalize_ellipsis(content)
            return content
    except Exception as e:
        print(f"Perplexity API 오류: {e}")
        return None
    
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
    
    # 1. 요약이 제목으로 시작하는지 확인 (가장 확실한 방법)
    if clean_summary.startswith(clean_title):
            return True
    
    # 2. 제목의 앞부분(10자 이상)이 요약 시작 부분에 포함되어 있는지 확인
    if len(clean_title) >= 10:
        title_start = clean_title[:min(30, len(clean_title))]
        if clean_summary.startswith(title_start):
            return True
    
    # 3. 제목 단어가 요약 시작 부분에 많이 포함되어 있는지 확인
    title_words = set(clean_title.split())
    if len(title_words) >= 2:
        # 요약의 첫 50자에서 제목 단어 확인
        summary_start = clean_summary[:50]
        summary_words = set(summary_start.split())
        overlap = len(title_words & summary_words)
        # 제목 단어의 50% 이상이 요약 시작 부분에 포함되면 반복으로 간주
        if len(title_words) > 0 and overlap / len(title_words) >= 0.5:
            return True
    
    return False


def validate_summary_quality(summary: str, title: str) -> tuple[bool, str]:
    """요약 품질 검증. (is_valid, error_message)"""
    if not summary:
        return False, "요약이 비어있습니다."
    
    # 1. 길이 검증 (350-450자)
    if len(summary) < 350:
        return False, f"요약이 너무 짧습니다 ({len(summary)}자). 최소 350자 필요."
    if len(summary) > 450:
        return False, f"요약이 너무 깁니다 ({len(summary)}자). 최대 450자 필요."
    
    # 2. 제목 반복 검증
    if check_title_repetition(summary, title):
        return False, "요약이 제목을 반복하고 있습니다."
    
    # 3. 중략/줄임표 검증
    if "..." in summary or "…" in summary or "중략" in summary:
        return False, "요약에 중략 표시가 포함되어 있습니다."
    
    # 4. 문장 완성도 검증 (마지막 문장이 완전한지)
    if not summary.rstrip().endswith((".", "다", "요", "니다", "습니다")):
        return False, "요약이 완전한 문장으로 끝나지 않았습니다."
    
    return True, ""


# 전역 변수로 마지막 에러 정보 저장
_last_gemini_error = ""

def summarize_with_gemini(news_content: str, news_title: str = "", max_retries: int = 2) -> str | None:
    """Gemini API를 사용한 단순 요약 생성 (400자 내외, 품질 검증 포함)."""
    global _last_gemini_error
    
    if not GEMINI_API_KEYS:
        return None
    
    # 내용이 너무 길면 핵심 부분만 사용 (5000자까지)
    content_preview = news_content[:5000] if len(news_content) > 5000 else news_content
    clean_title = remove_html_tags(news_title).strip()

    # 프롬프트: 명확한 길이 요구사항 추가
    prompt = f"""이 기사를 자연어로 요약해줘. 문장 형식으로 작성하고, 별도로 구분할 필요 없어.

중요: 반드시 350자 이상 450자 이하로 작성해줘. 너무 짧으면 안 돼.

기사 내용:
{content_preview}

위 기사를 읽고, 350자 이상 450자 이하로 자연스러운 문장 형식으로 요약해줘. 충남콘텐츠진흥원이 포함되어 있으면 관련 내용도 포함해줘."""

    # 여러 키를 순차적으로 시도 (429 쿼터 초과 시 다음 키로 교체)
    # 요약용으로는 첫 번째 키부터 시작 (카드뉴스와 독립적으로)
    key_count = len(GEMINI_API_KEYS)
    start_key_index = 0  # 요약은 항상 첫 번째 키부터 시작
    
    for attempt in range(key_count * max_retries):  # 각 키당 최대 max_retries회 시도
        key_index = (start_key_index + (attempt // max_retries)) % key_count
        retry_count = attempt % max_retries
        
        try:
            current_key = GEMINI_API_KEYS[key_index]
            genai.configure(api_key=current_key)
            
            # 쿼터 체크 (사용량 증가 전에 먼저 체크)
            current_count, is_warning, is_exceeded = check_gemini_quota(key_index)
            
            print(f"🔍 [디버깅] 키 {key_index + 1} 쿼터 체크: {current_count}/{GEMINI_DAILY_LIMIT}회, 초과 여부: {is_exceeded}")
            
            if is_exceeded:
                print(f"⚠️ Gemini 요약 API 쿼터 초과 (키 {key_index + 1}/{key_count}): {current_count}/{GEMINI_DAILY_LIMIT}회 사용")
                continue
            
            if is_warning and retry_count == 0:
                print(f"⚠️ Gemini 요약 API 쿼터 경고 (키 {key_index + 1}/{key_count}): {current_count}/{GEMINI_DAILY_LIMIT}회 사용 (남은 횟수: {GEMINI_DAILY_LIMIT - current_count}회)")
            
            if retry_count == 0:
                print(f"✅ Gemini 요약 API 사용 시도 (키 {key_index + 1}/{key_count}) - 현재 사용량: {current_count}/{GEMINI_DAILY_LIMIT}회")
            else:
                print(f"🔄 Gemini 요약 재시도 {retry_count + 1}/{max_retries} (키 {key_index + 1}/{key_count})")

            model = genai.GenerativeModel("models/gemini-flash-latest")
            try:
                # Safety settings 조정 (모든 차단 해제)
                safety_settings = [
                    {"category": "HARM_CATEGORY_HARASSMENT", "threshold": "BLOCK_NONE"},
                    {"category": "HARM_CATEGORY_HATE_SPEECH", "threshold": "BLOCK_NONE"},
                    {"category": "HARM_CATEGORY_SEXUALLY_EXPLICIT", "threshold": "BLOCK_NONE"},
                    {"category": "HARM_CATEGORY_DANGEROUS_CONTENT", "threshold": "BLOCK_NONE"},
                ]
                
                response = model.generate_content(
                prompt,
                    generation_config={"max_output_tokens": 1200, "temperature": 0.3},  # 토큰 수 증가
                    safety_settings=safety_settings,
                )
                
                # 디버깅: 응답 객체 전체 정보 로깅
                print(f"🔍 [디버깅] Gemini API 응답 확인 (키 {key_index + 1}):")
                print(f"  - response 객체 존재: {response is not None}")
                print(f"  - response.text 존재: {hasattr(response, 'text')}")
                if hasattr(response, 'text'):
                    print(f"  - response.text 값: {response.text[:100] if response.text else 'None'}")
                print(f"  - response.candidates 존재: {hasattr(response, 'candidates')}")
                if hasattr(response, 'candidates'):
                    print(f"  - candidates 개수: {len(response.candidates) if response.candidates else 0}")
                if hasattr(response, 'prompt_feedback'):
                    print(f"  - prompt_feedback: {response.prompt_feedback}")
                
                # 응답 객체 확인
                if not response:
                    print(f"⚠️ Gemini 요약 API 응답 객체가 None입니다.")
                    if retry_count < max_retries - 1:
                        continue
                    else:
                        continue
                
                # response.text가 None일 수 있음 - 여러 방법으로 텍스트 추출 시도
                content = ""
                
                # 방법 1: response.text 직접 사용
                try:
                    if hasattr(response, 'text') and response.text:
                        content = str(response.text).strip()
                        print(f"✅ response.text에서 추출 성공: {len(content)}자")
                except Exception as e:
                    print(f"⚠️ response.text 추출 실패: {e}")
                
                # 방법 2: candidates를 통해 텍스트 추출 시도
                if not content and hasattr(response, 'candidates') and response.candidates:
                    try:
                        if len(response.candidates) > 0:
                            candidate = response.candidates[0]
                            print(f"🔍 Candidate 확인: finish_reason={getattr(candidate, 'finish_reason', 'N/A')}")
                            
                            if hasattr(candidate, 'content') and candidate.content:
                                if hasattr(candidate.content, 'parts') and candidate.content.parts:
                                    if len(candidate.content.parts) > 0:
                                        part = candidate.content.parts[0]
                                        if hasattr(part, 'text'):
                                            content = str(part.text).strip()
                                            print(f"✅ candidates.parts에서 추출 성공: {len(content)}자")
                    except Exception as e:
                        print(f"⚠️ candidates에서 텍스트 추출 실패: {e}")
                        import traceback
                        traceback.print_exc()
                
                if not content:
                    # 빈 응답의 원인 파악
                    error_details = []
                    
                    # prompt_feedback 확인 (safety filter 등)
                    if hasattr(response, 'prompt_feedback'):
                        pf = response.prompt_feedback
                        if pf:
                            if hasattr(pf, 'block_reason') and pf.block_reason:
                                error_details.append(f"프롬프트 차단: {pf.block_reason}")
                            if hasattr(pf, 'safety_ratings') and pf.safety_ratings:
                                ratings = [f"{r.category}: {r.probability}" for r in pf.safety_ratings]
                                error_details.append(f"Safety ratings: {', '.join(ratings)}")
                    
                    # candidates의 finish_reason 확인
                    if hasattr(response, 'candidates') and response.candidates:
                        for i, candidate in enumerate(response.candidates):
                            if hasattr(candidate, 'finish_reason') and candidate.finish_reason:
                                error_details.append(f"Candidate {i} finish_reason: {candidate.finish_reason}")
                                print(f"🔍 Candidate {i} finish_reason: {candidate.finish_reason}")
                            if hasattr(candidate, 'safety_ratings') and candidate.safety_ratings:
                                ratings = [f"{r.category}: {r.probability}" for r in candidate.safety_ratings]
                                error_details.append(f"Candidate {i} safety: {', '.join(ratings)}")
                                print(f"🔍 Candidate {i} safety_ratings: {ratings}")
                    else:
                        print(f"🔍 response.candidates가 없거나 비어있음")
                    
                    error_msg_parts = [f"응답이 비어있음 (키 {key_index + 1}/{key_count})"]
                    error_msg_parts.append(f"response.text: {getattr(response, 'text', 'N/A')}")
                    error_msg_parts.append(f"candidates 개수: {len(response.candidates) if hasattr(response, 'candidates') and response.candidates else 0}")
                    if error_details:
                        error_msg_parts.extend(error_details)
                    
                    _last_gemini_error = "; ".join(error_msg_parts)
                    print(f"⚠️ Gemini 요약 API 응답이 비어있습니다. ({_last_gemini_error})")
                    print(f"🔍 전체 response 객체: {response}")
                    
                    if retry_count < max_retries - 1:
                        continue
                    else:
                        # 다음 키로 이동
                        continue
                
                # content가 있으면 정상 처리
                content = remove_html_tags(content).strip()
            except Exception as api_error:
                print(f"⚠️ Gemini API 호출 중 예외 발생 (키 {key_index + 1}/{key_count}): {api_error}")
                error_str = str(api_error)
                # 429 쿼터 초과 에러를 명확히 감지
                if "429" in error_str or "quota" in error_str.lower() or "ResourceExhausted" in error_str:
                    print(f"⚠️ Gemini 요약 API 쿼터 초과 (키 {key_index + 1}/{key_count})")
                    print("💡 다음 Gemini 키로 자동 전환합니다.")
                    start_key_index = (key_index + 1) % key_count
                    continue
                else:
                    # 다른 에러는 재시도
                    if retry_count < max_retries - 1:
                        continue
                    else:
                        # 다음 키로 이동
                        continue

                # content가 있으면 정상 처리 (try 블록 안에서)
            content = remove_html_tags(content).strip()
            
            # 줄임표 제거
            content = normalize_ellipsis(content)
            
            # 품질 검증 (너무 엄격하지 않게 조정)
            is_valid, error_msg = validate_summary_quality(content, clean_title)
            if not is_valid:
                print(f"⚠️ 요약 품질 검증 실패: {error_msg} ({len(content)}자)")
                # 품질 검증 실패해도 최소 길이(250자) 이상이면 사용 (너무 엄격하지 않게)
                if len(content) >= 250:
                    print(f"💡 품질 검증 실패했지만 최소 길이 충족 ({len(content)}자), 결과 사용")
                    # 길이 조정만 수행
                    if len(content) > 450:
                        for end_marker in ["다.", "입니다.", "니다.", "습니다.", "."]:
                            last_idx = content.rfind(end_marker, 350, 450)
                            if last_idx != -1:
                                content = content[: last_idx + len(end_marker)]
                                break
                        if len(content) > 450:
                            content = content[:450].rstrip()
                            if not content.endswith("."):
                                content += "."
                        # API 호출 성공 시에만 사용량 증가
                        increment_gemini_usage(key_index)
                    print(f"✅ Gemini 요약 생성 성공: {len(content)}자 (품질 검증 실패했지만 사용)")
                    return content.strip()
                elif retry_count < max_retries - 1:
                    # 같은 키로 재시도
                    continue
                else:
                    # 다음 키로 이동
                    continue
            
            # 길이 조정 (350-450자 범위, 이미 검증했지만 안전장치)
            if len(content) > 450:
                # 400자 부근에서 문장 끝 찾기
                for end_marker in ["다.", "입니다.", "니다.", "습니다.", "."]:
                    last_idx = content.rfind(end_marker, 350, 450)
                    if last_idx != -1:
                        content = content[: last_idx + len(end_marker)]
                        break
                if len(content) > 450:
                    content = content[:450].rstrip()
                    if not content.endswith("."):
                        content += "."

                # API 호출 성공 시에만 사용량 증가
                increment_gemini_usage(key_index)
            print(f"✅ Gemini 요약 생성 성공: {len(content)}자 (품질 검증 통과)")
            return content.strip()
            
        except Exception as e:
            error_str = str(e)
            # 실제 쿼터 상태 확인
            current_count_check, _, is_exceeded_check = check_gemini_quota(key_index)
            
            print(f"⚠️ Gemini 요약 API 오류 (키 {key_index + 1}/{key_count}): {e}")
            
            # 429 쿼터 초과 에러를 명확히 감지하되, 실제 쿼터 상태도 확인
            if ("429" in error_str or "quota" in error_str.lower() or "ResourceExhausted" in error_str) and is_exceeded_check:
                print(f"⚠️ Gemini 요약 API 쿼터 초과 (키 {key_index + 1}/{key_count}): {current_count_check}/{GEMINI_DAILY_LIMIT}회 사용")
                print("💡 다음 Gemini 키로 자동 전환합니다.")
                # 다음 키로 이동 (재시도 카운트 리셋)
                start_key_index = (key_index + 1) % key_count
                continue
            elif "429" in error_str or "quota" in error_str.lower() or "ResourceExhausted" in error_str:
                # 429 에러 발생 - 실제 API에서 쿼터 초과가 발생했으므로 로컬 파일 동기화
                sync_quota_to_exceeded(key_index)
                print(f"⚠️ Gemini 요약 API 쿼터 초과 (키 {key_index + 1}/{key_count}): 실제 API에서 쿼터 초과 확인")
                print("💡 다음 Gemini 키로 자동 전환합니다.")
                start_key_index = (key_index + 1) % key_count
                continue
            else:
                # 다른 에러는 재시도
                if retry_count < max_retries - 1:
                    continue
                else:
                    # 다음 키로 이동
                    continue
    
    # 실제 쿼터 상태 확인
    quota_status = get_gemini_quota_status()
    all_exceeded = all(status.get("is_exceeded", False) for status in quota_status.values())
    
    if all_exceeded:
        error_msg = "⚠️ 사용 가능한 Gemini 요약 API 키가 없습니다. (모든 키 쿼터 초과)"
    else:
        # 쿼터가 남아있는데도 실패한 경우
        error_msg = "⚠️ Gemini 요약 API 호출 실패"
    if _last_gemini_error:
        error_msg += f"\n에러 상세: {_last_gemini_error}"
    else:
        error_msg += "\n에러 상세: 알 수 없는 오류 (터미널 로그 확인 필요)"
    
    print(error_msg)
    return None


def summarize_article_overview_live(news_content: str, news_title: str = "") -> tuple[str, str]:
    """기사 요약 생성 - Gemini API만 사용 (fallback 없음).
    Returns: (summary, error_message) 튜플"""
    # HTML 태그 제거
    clean_title = remove_html_tags(news_title)
    clean_content = remove_html_tags(news_content)
    
    if not clean_content:
        print("⚠️ 요약할 내용이 없습니다.")
        return ("요약할 내용이 없습니다.", "")
    
    if not GEMINI_API_KEYS:
        print("⚠️ Gemini API 키가 설정되지 않았습니다.")
        return ("", "⚠️ Gemini API 키가 설정되지 않았습니다. .env 파일을 확인해주세요.")
    
    print(f"🔍 요약 생성 시작: 제목={clean_title[:50]}..., 내용 길이={len(clean_content)}자")
    
    # 쿼터 상태 확인
    quota_status = get_gemini_quota_status()
    all_exceeded = all(status.get("is_exceeded", False) for status in quota_status.values())
    if all_exceeded:
        exceeded_keys = [k for k, v in quota_status.items() if v.get("is_exceeded", False)]
        return ("", f"⚠️ 모든 Gemini API 키의 쿼터가 초과되었습니다. (초과된 키: {', '.join(exceeded_keys)})")
    
    # Gemini API만 사용 (fallback 없음)
    try:
        gemini_result = summarize_with_gemini(clean_content, clean_title)
        
        if gemini_result and len(gemini_result.strip()) > 0:
            print(f"✅ 요약 생성 성공: {len(gemini_result)}자")
            return (normalize_ellipsis(gemini_result), "")
        else:
            # 실패 원인 파악 - 더 자세한 정보 제공
            quota_status_after = get_gemini_quota_status()
            exceeded_keys = [k for k, v in quota_status_after.items() if v.get("is_exceeded", False)]
            available_keys_after = [k for k, v in quota_status_after.items() if not v.get("is_exceeded", False)]
            
            # 쿼터 사용량 확인
            usage_info = []
            for key_name, status in quota_status_after.items():
                usage_info.append(f"{key_name}: {status['count']}/{status['limit']}회")
            
            if exceeded_keys and not available_keys_after:
                error_msg = f"⚠️ 모든 Gemini API 키의 쿼터가 초과되었습니다.\n\n사용량: {', '.join(usage_info)}"
            elif available_keys_after:
                # 마지막 에러 정보 포함
                error_detail = ""
                if _last_gemini_error:
                    error_detail = f"\n\n상세 에러 정보:\n{_last_gemini_error}"
                
                error_msg = f"⚠️ 요약 생성 실패: Gemini API가 빈 응답을 반환했습니다.\n\n가능한 원인:\n- Safety filter에 걸림 (프롬프트 차단)\n- API 서버 일시적 문제\n- 프롬프트 길이 제한 초과\n- 네트워크 연결 문제{error_detail}\n\n사용량: {', '.join(usage_info)}\n\n해결 방법:\n1. '🔄 쿼터 현황 새로고침' 버튼을 클릭한 후 다시 시도\n2. 다른 기사를 선택해 시도\n3. 잠시 후 다시 시도"
            else:
                error_msg = f"⚠️ 요약 생성 실패: Gemini API가 빈 응답을 반환했습니다.\n사용량: {', '.join(usage_info)}\n잠시 후 다시 시도해주세요."
            
            print("⚠️ Gemini 요약 API가 None 또는 빈 문자열을 반환했습니다.")
            return ("", error_msg)
    except Exception as e:
        error_str = str(e)
        print(f"⚠️ summarize_article_overview_live 오류: {e}")
        import traceback
        traceback.print_exc()
        
        # 에러 타입에 따라 다른 메시지 반환
        if "429" in error_str or "quota" in error_str.lower() or "ResourceExhausted" in error_str:
            return ("", "⚠️ Gemini API 쿼터 초과: 오늘 무료 호출 한도(20회)를 모두 사용했습니다.")
        elif "401" in error_str or "403" in error_str or "API key" in error_str.lower():
            return ("", "⚠️ Gemini API 키 인증 실패: .env 파일의 API 키를 확인해주세요.")
        else:
            return ("", f"⚠️ 요약 생성 중 오류 발생: {str(e)[:200]}")


def generate_enhanced_cardnews_template(news_content: str, news_title: str = "") -> str:
    """개선된 카드뉴스 템플릿 (AI 없이도 고품질 생성)."""
    full_content = f"{news_title}\n\n{news_content}"
    
    def clean_text(text: str) -> str:
        text = re.sub(r'<[^>]+>', '', text)
        text = re.sub(r'&[a-z]+;', '', text)
        text = re.sub(r'\s+', ' ', text)
        return text.strip()
    
    cleaned = clean_text(full_content)
    sentences = re.split(r'[.!?。！？]\s+', cleaned)
    sentences = [s.strip() for s in sentences if len(s.strip()) > 10]
    
    # 키워드 기반 중요 문장 추출
    keywords = ["충남콘텐츠진흥원", "진흥원", "대통령상", "수상", "성과", "지원", "프로그램", "미주", "시장", "성공", "협력", "참여"]
    important_sentences = []
    for sentence in sentences:
        score = sum(1 for kw in keywords if kw in sentence)
        if score > 0:
            important_sentences.append((sentence, score))
    
    # 점수 순으로 정렬
    important_sentences.sort(key=lambda x: x[1], reverse=True)
    important_sentences = [s[0] for s in important_sentences[:8]]
    
    # 중요 문장이 없으면 전체 문장 사용
    if not important_sentences:
        important_sentences = sentences[:8]
    
    cards = []
    
    # 커버 카드 - 가장 중요한 성과 추출
    cover_head = ""
    if important_sentences:
        first_sentence = important_sentences[0]
        # 핵심 키워드 추출
        if "대통령상" in first_sentence or "수상" in first_sentence:
            cover_head = "지원 기업, 대통령상 수상!"
        elif "미주" in first_sentence or "시장" in first_sentence:
            cover_head = "충남 콘텐츠, 미주 시장 진출 성공!"
        elif "성과" in first_sentence or "성공" in first_sentence:
            cover_head = "진흥원 지원으로 성과 달성!"
        else:
            # 문장에서 핵심 부분 추출 (20자 이내)
            cover_head = first_sentence[:20]
            if len(cover_head) < 10:
                cover_head = news_title[:20] if news_title else "진흥원 소식"
    else:
        cover_head = news_title[:20] if news_title else "진흥원 소식"
    
    cards.append(f"1. TYPE=cover | HEAD={cover_head} | IMAGE_KEY=award ceremony")
    
    # 본문 카드 생성 (최소 5개)
    body_sentences = important_sentences[:6] if len(important_sentences) > 0 else sentences[:6]
    card_count = 0
    
    for i, sentence in enumerate(body_sentences):
        if card_count >= 5:
            break
        
        # HEAD 생성 (12-20자, 완전한 문장으로)
        # 문장을 의미 단위로 나누어 HEAD 생성
        words = sentence.split()
        head_words = []
        head_length = 0
        for word in words:
            if head_length + len(word) + 1 <= 20:
                head_words.append(word)
                head_length += len(word) + 1
            else:
                break
        head = " ".join(head_words)
        
        # HEAD가 너무 짧으면 보완
        if len(head) < 10:
            # 문장의 핵심 키워드 추출
            keywords = ["수상", "성과", "지원", "프로그램", "캠프", "인턴십"]
            found_keywords = [kw for kw in keywords if kw in sentence]
            if found_keywords:
                head = f"{found_keywords[0]} 관련 소식"
            else:
                head = sentence[:20] if len(sentence) > 20 else sentence
        
        # BODY 생성 (20-40자, 구어체, 완전한 문장)
        # 문장을 의미 단위로 나누어 BODY 생성 (40자 이내)
        body_words = []
        body_length = 0
        for word in words:
            if body_length + len(word) + 1 <= 40:
                body_words.append(word)
                body_length += len(word) + 1
            else:
                break
        body = " ".join(body_words)
        
        # 구어체 변환
        body = body.replace("했다", "했어요").replace("한다", "해요").replace("된다", "돼요")
        body = body.replace("했다.", "했어요.").replace("한다.", "해요.").replace("된다.", "돼요.")
        
        # 문장이 너무 짧으면 보완 (하지만 완전한 문장으로)
        if len(body) < 20:
            body = f"{body} 진흥원이 지원했어요!"
        
        # 문장이 너무 길면 의미 단위로 자르기 (하지만 "..." 사용하지 않음)
        if len(body) > 40:
            # 마지막 단어를 제거하여 40자 이내로 조정
            body_words = body.split()
            while len(" ".join(body_words)) > 40 and len(body_words) > 1:
                body_words.pop()
            body = " ".join(body_words)
        
        # IMAGE_KEY 결정
        image_key = "business success"
        if any(kw in sentence for kw in ["지원", "프로그램"]):
            image_key = "support program"
        elif any(kw in sentence for kw in ["수상", "대통령상", "상"]):
            image_key = "award ceremony"
        elif any(kw in sentence for kw in ["미주", "시장", "진출"]):
            image_key = "global market"
        elif any(kw in sentence for kw in ["협력", "참여"]):
            image_key = "partnership"
        
        cards.append(f"{len(cards) + 1}. TYPE=program | HEAD={head} | BODY={body} | IMAGE_KEY={image_key}")
        card_count += 1
    
    # 본문 카드가 5개 미만이면 기사 내용에서 추가 추출 (절대 동일한 내용 반복하지 않음)
    if card_count < 5:
        remaining_sentences = [s for s in sentences if s not in [sentences[i] for i in range(min(len(sentences), card_count))]]
        used_sentences = set()
        
        for sentence in remaining_sentences:
            if card_count >= 5:
                break
            if sentence in used_sentences or len(sentence.strip()) < 15:
                continue
            used_sentences.add(sentence)
            
            # HEAD 생성 (12-20자, 완전한 문장)
            words = sentence.split()
            head_words = []
            head_length = 0
            for word in words:
                if head_length + len(word) + 1 <= 20:
                    head_words.append(word)
                    head_length += len(word) + 1
                else:
                    break
            head = " ".join(head_words) if head_words else sentence[:20]
            
            if len(head) < 10:
                keywords = ["수상", "성과", "지원", "프로그램", "캠프", "인턴십", "협력", "참여", "평가", "우수"]
                found_keywords = [kw for kw in keywords if kw in sentence]
                if found_keywords:
                    head = f"{found_keywords[0]} 관련 소식"
                else:
                    head = sentence[:20] if len(sentence) > 20 else sentence
            
            # BODY 생성 (20-40자, 구어체, 완전한 문장)
            body_words = []
            body_length = 0
            for word in words:
                if body_length + len(word) + 1 <= 40:
                    body_words.append(word)
                    body_length += len(word) + 1
                else:
                    break
            body = " ".join(body_words)
            body = body.replace("했다", "했어요").replace("한다", "해요").replace("된다", "돼요")
            
            if len(body) < 20:
                body = f"{body} 진흥원이 지원했어요!"
            
            # IMAGE_KEY 결정
            image_key = "support program"
            if any(kw in sentence for kw in ["수상", "대통령상", "상", "평가", "우수"]):
                image_key = "award ceremony"
            elif any(kw in sentence for kw in ["미주", "시장", "진출"]):
                image_key = "global market"
            elif any(kw in sentence for kw in ["협력", "참여"]):
                image_key = "partnership"
            
            cards.append(f"{len(cards) + 1}. TYPE=program | HEAD={head} | BODY={body} | IMAGE_KEY={image_key}")
            card_count += 1
    
    # Closing 카드
    closing_head = "더 자세한 내용이 궁금하다면?"
    closing_body = "진흥원 홈페이지에서 확인해보세요!"
    closing_image = "website visit"
    cards.append(f"{len(cards) + 1}. TYPE=closing | HEAD={closing_head} | BODY={closing_body} | IMAGE_KEY={closing_image}")
    
    return "\n".join(cards)


def generate_simple_cardnews_template(news_content: str, news_title: str = "") -> str:
    """Gemini API 없이 기본 템플릿으로 카드뉴스 스크립트 생성."""
    full_content = f"{news_title}\n\n{news_content}"
    
    def clean_text(text: str) -> str:
        text = re.sub(r'<[^>]+>', '', text)
        text = re.sub(r'&[a-z]+;', '', text)
        text = re.sub(r'\s+', ' ', text)
        return text.strip()
    
    cleaned = clean_text(full_content)
    sentences = re.split(r'[.!?。！？]\s+', cleaned)
    sentences = [s.strip() for s in sentences if len(s.strip()) > 10]
    
    keywords = ["대통령상", "수상", "성과", "지원", "보육", "프로그램", "진흥원"]
    important_sentences = [s for s in sentences if any(kw in s for kw in keywords)]
    
    cards = []
    
    # 커버 카드
    cover_head = ""
    if important_sentences:
        first_sentence = important_sentences[0]
        if "대통령상" in first_sentence or "수상" in first_sentence:
            cover_head = "지원 기업, 대통령상 수상!"
        elif "성과" in first_sentence:
            cover_head = "진흥원 지원으로 성과 달성!"
        else:
            cover_head = first_sentence[:20]
    else:
        cover_head = news_title[:20] if news_title else "진흥원 소식"
    
    cards.append(f"1. TYPE=cover | HEAD={cover_head} | IMAGE_KEY=award ceremony")
    
    # 본문 카드 (최소 4개)
    body_sentences = sentences[:8]
    card_count = 0
    
    for i, sentence in enumerate(body_sentences):
        if card_count >= 4:
            break
        
        head = sentence[:18] if len(sentence) > 18 else sentence
        body = sentence[:40] if len(sentence) > 40 else sentence
        body = body.replace("했다", "했어요").replace("한다", "해요")
        
        if body.endswith("..."):
            body = body[:-3] + "했어요"
        
        image_key = "business success"
        if any(kw in sentence for kw in ["지원", "프로그램"]):
            image_key = "support program"
        elif any(kw in sentence for kw in ["수상", "대통령상"]):
            image_key = "award ceremony"
        
        cards.append(f"{len(cards) + 1}. TYPE=program | HEAD={head} | BODY={body} | IMAGE_KEY={image_key}")
        card_count += 1
    
    # 본문 카드가 4개 미만이면 기사 내용에서 추가 추출
    if card_count < 4:
        remaining_sentences = [s for s in sentences if s not in [sentences[i] for i in range(min(len(sentences), card_count))]]
        used_sentences = set()
        
        for sentence in remaining_sentences:
            if card_count >= 4:
                break
            if sentence in used_sentences:
                continue
            used_sentences.add(sentence)
            
            # HEAD 생성 (완전한 문장으로)
            words = sentence.split()
            head_words = []
            head_length = 0
            for word in words:
                if head_length + len(word) + 1 <= 20:
                    head_words.append(word)
                    head_length += len(word) + 1
                else:
                    break
            head = " ".join(head_words) if head_words else sentence[:20]
            
            if len(head) < 10:
                keywords = ["수상", "성과", "지원", "프로그램", "캠프", "인턴십"]
                found_keywords = [kw for kw in keywords if kw in sentence]
                if found_keywords:
                    head = f"{found_keywords[0]} 관련 소식"
                else:
                    head = sentence[:20] if len(sentence) > 20 else sentence
            
            # BODY 생성 (완전한 문장으로)
            body_words = []
            body_length = 0
            for word in words:
                if body_length + len(word) + 1 <= 40:
                    body_words.append(word)
                    body_length += len(word) + 1
                else:
                    break
            body = " ".join(body_words)
            body = body.replace("했다", "했어요").replace("한다", "해요").replace("된다", "돼요")
            
            if len(body) < 20:
                body = f"{body} 진흥원이 지원했어요!"
            
            # IMAGE_KEY 결정
            image_key = "support program"
            if any(kw in sentence for kw in ["수상", "대통령상"]):
                image_key = "award ceremony"
            elif any(kw in sentence for kw in ["미주", "시장", "진출"]):
                image_key = "global market"
            
            cards.append(f"{len(cards) + 1}. TYPE=program | HEAD={head} | BODY={body} | IMAGE_KEY={image_key}")
            card_count += 1
    
    # Closing 카드
    closing_head = "더 자세한 내용이 궁금하다면?"
    closing_body = "진흥원 홈페이지(https://ccon.kr/)에서 확인해보세요!"
    closing_image = "website visit"
    cards.append(f"{len(cards) + 1}. TYPE=closing | HEAD={closing_head} | BODY={closing_body} | IMAGE_KEY={closing_image}")
    
    return "\n".join(cards)


"""
백업용 카드뉴스 프롬프트 (현재는 summarize_news 함수 사용)
"""
_OLD_CARDNEWS_PROMPT = """당신은 충남콘텐츠진흥원의 젊고 센스 있는 SNS 홍보 담당자야. 
아래 뉴스 기사 내용을 바탕으로, 일반 시민(진흥원이 뭘 하는지 잘 모르는 사람)에게 친근하게 다가가는 카드뉴스 문구를 만들어줘. 
독자가 끝까지 스크롤하게 스토리처럼 재미있고 궁금증 유발하는 흐름으로 구성해.

기사 제목: {{news_title}}

기사 내용: {{news_content}}

(기사 내용만 사용하고, 기사에 없는 수치·예산·미래 계획은 절대 만들지 마)

규칙 (반드시 지켜):
- 기사에 없는 내용 절대 추가하지 마
- '주도' 대신 '지원', '참여', '협력' 등 사실 기반 동사만 써
- 전문 용어는 일반인도 이해하게 쉽게 풀어 설명해 (예: 송캠프 → 뮤지션들이 함께 곡 쓰는 캠프)
- 숫자·예산 같은 건 최소화하고, 성과의 의미·재미·영향력을 강조해
- 같은 내용 중복 금지, 각 카드는 서로 다른 포인트 담아
- HEAD와 BODY 모두 완전한 문장으로, "..." 줄임표 절대 금지

톤 & 말투:
- 친구한테 카톡 하듯 초캐주얼 반말 (건방지지 않게, 친근하게!)
- 후크 강하게, BUT 표현은 기사마다 다르게 써:
  - 예시 느낌만 참고 (그대로 쓰지 말 것):
    - "이거 진짜 실화야?"
    - "도대체 왜 이렇게 잘 된 거야?"
    - "이런 결과, 처음 들어봤지?"
    - "알고 보면 더 놀라운 포인트가 있어!"
    - "숨겨져 있던 비밀, 이제 깐다!"
    - "이 한 줄만 보면 감 안 올 걸?"
    - "이게 바로 충남콘진 클라스지 뭐야"
    - "이 소식, 안 보면 손해일 수도?"
    - "어쩌다 여기까지 와 버렸을까?"
    - "이 정도면 인정할 수밖에 없지?"
  - 같은 후킹 문장을 여러 기사에서 반복해서 쓰지 말고, 항상 비슷하지만 다른 말로 변형해서 써.
  - 특히 "대박 났어!"라는 문장은 사용하지 말고, 비슷한 느낌을 다른 표현으로 바꿔서 써.
- 진흥원 역할은 직접 설명하지 말고, 성과 스토리를 통해 자연스럽게 느끼게 해

카드 구성 (총 8장 고정):
1. cover - 가장 큰 성과로 강렬하게 후크
2~6. program / impact / result 등 - 과정·이유·구체 성과 순으로 스토리 풀어가기
7. closing - 앞으로 기대되는 부분 (기사에 언급된 것만!)
8. closing - 홈페이지 유도

HEAD (12~20자 내외):
- 완전한 문장, 후크 필수 (질문형, 놀라움, "썰 푼다" 느낌)
- cover HEAD는 주제(기관·프로그램·기업 등) 명시

BODY (15~30자 내외로 짧게):
- 완전한 구어체 문장, 다음 카드가 기대되게 연결
- 감정 표현 OK (대박, 뿌듯, 재밌어 등)

출력 형식 (번호 1부터):
1. TYPE=cover | HEAD=문구 | IMAGE_KEY=영어 키워드 3~5단어
2. TYPE=program | HEAD=문구 | BODY=문구 | IMAGE_KEY=영어 키워드
3. TYPE=impact | HEAD=문구 | BODY=문구 | IMAGE_KEY=영어 키워드
4. TYPE=result | HEAD=문구 | BODY=문구 | IMAGE_KEY=영어 키워드
5. TYPE=program | HEAD=문구 | BODY=문구 | IMAGE_KEY=영어 키워드
6. TYPE=impact | HEAD=문구 | BODY=문구 | IMAGE_KEY=영어 키워드
7. TYPE=closing | HEAD=문구 | BODY=문구 | IMAGE_KEY=영어 키워드
8. TYPE=closing | HEAD=문구 | BODY=더 자세한 내용은 충남콘텐츠진흥원 홈페이지(www.ccon.kr)에서 확인해봐! | IMAGE_KEY=website homepage visit"""


def build_cardnews_prompt(news_content: str, news_title: str) -> str:
    """
    Gemini / DeepSeek 공통 카드뉴스 생성 프롬프트.
    형식을 최우선으로 지키도록 설계.
    """
    return f"""당신은 충남콘텐츠진흥원의 SNS 홍보 담당자입니다.
아래 뉴스 기사 내용을 보고, 일반 시민이 쉽게 이해할 수 있는 카드뉴스 문구를 만드세요.

[기사 제목]
{news_title}

[기사 내용]
{news_content}

[절대 규칙]
- 기사에 실제로 나온 내용만 사용하세요. 기사에 없는 수치, 예산, 미래 계획, 인용 발언을 만들지 마세요.
- '주도했다' 같은 표현 대신 '지원했다', '참여했다', '협력했다'처럼 사실 기반 동사를 사용하세요.
- 전문 용어는 일반인이 이해할 수 있도록 짧게 풀어서 설명하세요.
- 같은 내용을 여러 카드에 반복하지 마세요.
- 모든 문장은 완전한 문장으로 끝내고, "..." 나 "…"(줄임표)는 절대 사용하지 마세요.
- 출력 형식을 절대로 바꾸지 말고, 한국어만 출력하세요. 설명문, 해설, JSON, 마크다운을 추가하지 마세요.

[카드 구성]
총 8장의 카드뉴스를 만드세요.

1번 카드 (cover)
- 가장 임팩트 있는 성과나 핵심 포인트를 한눈에 보이게 요약
- 기관/프로그램/기업 이름이 드러나도록 작성

2~6번 카드 (program / impact / result)
- 지원 내용, 활동 과정, 구체적인 성과를 순서대로 풀어서 스토리처럼 구성
- 각 카드는 서로 다른 포인트를 담고, 다음 카드가 궁금해지도록 작성

7번 카드 (closing)
- 기사에 실제로 언급된 앞으로의 계획, 기대 효과, 향후 일정만 정리

8번 카드 (closing)
- 충남콘텐츠진흥원 또는 관련 홈페이지로 자연스럽게 유도하는 문장

[스타일]
- 친구에게 카톡하듯 자연스럽고 캐주얼한 반말, 하지만 건방지지 않게.
- 긍정적이고 밝은 톤, 과장된 표현은 피하고 차분한 자신감을 유지.
- 한 카드당 HEAD는 12~20자, BODY는 20~40자 정도로 짧고 선명하게.

[출력 형식]
아래 형식을 정확히 지키세요. 번호, TYPE, HEAD, BODY, IMAGE_KEY 사이의 구분자(|)와 띄어쓰기를 그대로 사용하세요.
8줄만 출력하고, 다른 문장은 절대 쓰지 마세요.

1. TYPE=cover | HEAD=문구 | IMAGE_KEY=영어 키워드 3~5단어
2. TYPE=program | HEAD=문구 | BODY=문구 | IMAGE_KEY=영어 키워드
3. TYPE=impact | HEAD=문구 | BODY=문구 | IMAGE_KEY=영어 키워드
4. TYPE=result | HEAD=문구 | BODY=문구 | IMAGE_KEY=영어 키워드
5. TYPE=program | HEAD=문구 | BODY=문구 | IMAGE_KEY=영어 키워드
6. TYPE=impact | HEAD=문구 | BODY=문구 | IMAGE_KEY=영어 키워드
7. TYPE=closing | HEAD=문구 | BODY=문구 | IMAGE_KEY=영어 키워드
8. TYPE=closing | HEAD=문구 | BODY=더 자세한 내용은 충남콘텐츠진흥원 홈페이지(www.ccon.kr)에서 확인해봐! | IMAGE_KEY=website homepage visit

지금 기사 내용을 바탕으로 위 형식에 맞게 8줄을 정확히 작성하세요."""


def generate_cardnews_with_gemini(news_content: str, news_title: str = "") -> str | None:
    """Gemini API를 사용해 카드뉴스용 문구 생성 (여러 키 순환 지원)."""
    if not GEMINI_API_KEYS:
        return None
    
    # 내용이 너무 길면 핵심 부분만 사용 (5000자까지)
    content_preview = news_content[:5000] if len(news_content) > 5000 else news_content
    
    prompt = f"""당신은 충남콘텐츠진흥원의 젊고 센스 있는 SNS 홍보 담당자야. 
아래 뉴스 기사 내용을 바탕으로, 일반 시민(진흥원이 뭘 하는지 잘 모르는 사람)에게 친근하게 다가가는 카드뉴스 문구를 만들어줘. 
독자가 끝까지 스크롤하게 스토리처럼 재미있고 궁금증 유발하는 흐름으로 구성해.

기사 제목: {news_title}

기사 내용: {content_preview}

(기사 내용만 사용하고, 기사에 없는 수치·예산·미래 계획은 절대 만들지 마)

톤 & 말투 (반드시 지켜):
- 친구한테 카톡 하듯 초캐주얼 반말 (건방지지 않게, 친근하게!)
- "했어요", "되었어요", "입니다" 같은 존댓말 절대 사용 금지
- "했어", "됐어", "이야", "거야" 같은 반말만 사용
- 무례하지 않은 범위에서 자연스럽고 편안한 반말 톤 유지

규칙 (반드시 지켜):
- 기사에 없는 내용 절대 추가하지 마
- '주도' 대신 '지원', '참여', '협력' 등 사실 기반 동사만 써
- 전문 용어는 일반인도 이해하게 쉽게 풀어 설명해
- 숫자·예산 같은 건 최소화하고, 성과의 의미·재미·영향력을 강조해
- 같은 내용 중복 금지, 각 카드는 서로 다른 포인트 담아
- HEAD와 BODY 모두 완전한 문장으로, "..." 줄임표 절대 금지
- HEAD는 12~20자 내외로 짧고 임팩트 있게
- BODY는 15~30자 내외로 짧고 간결하게 (절대 길게 쓰지 마)
- "충남콘텐츠진흥원"은 띄어쓰기 없이 "충남콘텐츠진흥원"으로 쓰거나 필요시 "충콘진"으로 표현
- 8번 카드의 BODY는 반드시 "더 자세한 내용은 충남콘텐츠진흥원 홈페이지(www.ccon.kr)에서 확인해봐!" 형식으로 완전한 문장으로 작성

카드 구성 (총 8장 고정):
1. cover - 가장 큰 성과로 강렬하게 후크
2~6. program / impact / result 등 - 과정·이유·구체 성과 순으로 스토리 풀어가기
7. closing - 앞으로 기대되는 부분 (기사에 언급된 것만!)
8. closing - 홈페이지 유도

출력 형식 (번호 1부터, 한국어만):
1. TYPE=cover | HEAD=문구 | IMAGE_KEY=영어 키워드 3~5단어
2. TYPE=program | HEAD=문구 | BODY=문구 | IMAGE_KEY=영어 키워드
3. TYPE=impact | HEAD=문구 | BODY=문구 | IMAGE_KEY=영어 키워드
4. TYPE=result | HEAD=문구 | BODY=문구 | IMAGE_KEY=영어 키워드
5. TYPE=program | HEAD=문구 | BODY=문구 | IMAGE_KEY=영어 키워드
6. TYPE=impact | HEAD=문구 | BODY=문구 | IMAGE_KEY=영어 키워드
7. TYPE=closing | HEAD=문구 | BODY=문구 | IMAGE_KEY=영어 키워드
8. TYPE=closing | HEAD=문구 | BODY=더 자세한 내용은 충남콘텐츠진흥원 홈페이지(www.ccon.kr)에서 확인해봐! | IMAGE_KEY=website homepage visit

위 형식에 맞게 8줄만 정확히 출력해."""
    
    # 여러 키를 순차적으로 시도 (429 쿼터 초과 시 다음 키로 교체)
    global CURRENT_GEMINI_KEY_INDEX
    key_count = len(GEMINI_API_KEYS)
    
    for attempt in range(key_count):
        try:
            current_key = GEMINI_API_KEYS[CURRENT_GEMINI_KEY_INDEX]
            genai.configure(api_key=current_key)
            
            # 쿼터 체크 (사용량 증가 전에 먼저 체크)
            current_count, is_warning, is_exceeded = check_gemini_quota(CURRENT_GEMINI_KEY_INDEX)
            
            print(f"🔍 [디버깅] 키 {CURRENT_GEMINI_KEY_INDEX + 1} 쿼터 체크: {current_count}/{GEMINI_DAILY_LIMIT}회, 초과 여부: {is_exceeded}")
            
            if is_exceeded:
                print(f"⚠️ Gemini 카드뉴스 API 쿼터 초과 (키 {CURRENT_GEMINI_KEY_INDEX + 1}/{key_count}): {current_count}/{GEMINI_DAILY_LIMIT}회 사용")
                CURRENT_GEMINI_KEY_INDEX = (CURRENT_GEMINI_KEY_INDEX + 1) % key_count
                continue
            
            if is_warning:
                print(f"⚠️ Gemini 카드뉴스 API 쿼터 경고 (키 {CURRENT_GEMINI_KEY_INDEX + 1}/{key_count}): {current_count}/{GEMINI_DAILY_LIMIT}회 사용 (남은 횟수: {GEMINI_DAILY_LIMIT - current_count}회)")
            
            print(f"✅ Gemini 카드뉴스 API 사용 시도 (키 {CURRENT_GEMINI_KEY_INDEX + 1}/{key_count}) - 현재 사용량: {current_count}/{GEMINI_DAILY_LIMIT}회")
            
            model = genai.GenerativeModel("models/gemini-flash-latest")
            resp = model.generate_content(
                prompt,
                generation_config={"max_output_tokens": 2000, "temperature": 0.7},
            )
            content = (resp.text or "").strip()
            if not content:
                return None
            
            # API 호출 성공 시에만 사용량 증가
            increment_gemini_usage(CURRENT_GEMINI_KEY_INDEX)
            return format_card_script_lines(remove_html_tags(content))
        except Exception as e:
            error_str = str(e)
            # 실제 쿼터 상태 확인
            current_count_check, _, is_exceeded_check = check_gemini_quota(CURRENT_GEMINI_KEY_INDEX)
            
            # 429 쿼터 초과 에러를 명확히 감지하되, 실제 쿼터 상태도 확인
            if ("429" in error_str or "quota" in error_str.lower() or "ResourceExhausted" in error_str) and is_exceeded_check:
                print(f"⚠️ Gemini 카드뉴스 API 쿼터 초과 (키 {CURRENT_GEMINI_KEY_INDEX + 1}/{key_count}): {current_count_check}/{GEMINI_DAILY_LIMIT}회 사용")
                print("💡 다음 Gemini 키로 자동 전환합니다.")
                # 다음 키로 이동
                CURRENT_GEMINI_KEY_INDEX = (CURRENT_GEMINI_KEY_INDEX + 1) % key_count
                continue
            elif "429" in error_str or "quota" in error_str.lower() or "ResourceExhausted" in error_str:
                # 429 에러 발생 - 실제 API에서 쿼터 초과가 발생했으므로 로컬 파일 동기화
                sync_quota_to_exceeded(CURRENT_GEMINI_KEY_INDEX)
                print(f"⚠️ Gemini 카드뉴스 API 쿼터 초과 (키 {CURRENT_GEMINI_KEY_INDEX + 1}/{key_count}): 실제 API에서 쿼터 초과 확인")
                print("💡 다음 Gemini 키로 자동 전환합니다.")
                CURRENT_GEMINI_KEY_INDEX = (CURRENT_GEMINI_KEY_INDEX + 1) % key_count
                continue
            else:
                print(f"⚠️ Gemini 카드뉴스 API 오류 (키 {CURRENT_GEMINI_KEY_INDEX + 1}/{key_count}): {e}")
                CURRENT_GEMINI_KEY_INDEX = (CURRENT_GEMINI_KEY_INDEX + 1) % key_count
                continue
    
    # 실제 쿼터 상태 확인
    quota_status = get_gemini_quota_status()
    all_exceeded = all(status.get("is_exceeded", False) for status in quota_status.values())
    
    if all_exceeded:
        print("⚠️ 사용 가능한 Gemini 카드뉴스 API 키가 없습니다. (모든 키 쿼터 초과)")
    else:
        print("⚠️ Gemini 카드뉴스 API 호출 실패 (쿼터는 남아있지만 API 호출이 실패했습니다)")
        print("💡 터미널 로그에서 상세 에러 메시지를 확인하세요.")
    return None


def generate_cardnews_with_deepseek(news_content: str, news_title: str = "") -> str | None:
    """DeepSeek API를 사용한 카드뉴스 문구 생성."""
    if not DEEPSEEK_API_KEY:
        return None
    
    try:
        url = "https://api.deepseek.com/chat/completions"
        headers = {
            "Authorization": f"Bearer {DEEPSEEK_API_KEY}",
            "Content-Type": "application/json",
        }
        prompt = build_cardnews_prompt(news_content, news_title)
        
        data = {
            "model": "deepseek-chat",
            "messages": [
                {"role": "system", "content": "You are a helpful assistant that creates Korean card news scripts."},
                {"role": "user", "content": prompt},
            ],
            "temperature": 0.7,
            "max_tokens": 2000,
        }
        
        response = requests.post(url, headers=headers, json=data, timeout=60)
        response.raise_for_status()
        result = response.json()
        
        if "choices" in result and len(result["choices"]) > 0:
            content = result["choices"][0]["message"]["content"]
        if not content:
            return None
            content = remove_html_tags(content).strip()
            content = normalize_ellipsis(content)
        return content
    except Exception as e:
        print(f"DeepSeek 카드뉴스 API 오류: {e}")
        return None


def generate_cardnews_with_perplexity(news_content: str, news_title: str = "") -> str | None:
    """Perplexity API를 사용한 카드뉴스 문구 생성."""
    if not PERPLEXITY_API_KEY:
        return None
    
    try:
        url = "https://api.perplexity.ai/chat/completions"
        headers = {
            "Authorization": f"Bearer {PERPLEXITY_API_KEY}",
            "Content-Type": "application/json",
        }
        
        prompt = f"""당신은 충남콘텐츠진흥원의 젊고 센스 있는 SNS 홍보 담당자입니다. 아래 뉴스 기사 내용을 읽고, 진흥원의 역할과 성과를 사실에 기반해, 캐주얼하고 친근한 카드뉴스 형식으로 정리해 주세요.

⚠️ 절대 규칙:
- 반드시 **이 기사 내용만** 사용하세요.
- '주도했다' 대신 **'지원했다', '참여했다', '협력했다'** 등 사실 기반 동사만 사용하세요.

🎯 톤: 친구에게 카톡 하듯 매우 친근하고 캐주얼한 구어체.

기사 원문:
{news_title}

{news_content}

위 내용을 바탕으로, 아래 형식만 사용해서 각 카드를 한 줄씩 출력하세요.

출력 형식 (반드시 이 형식만 사용, 번호는 1부터 시작):
1. TYPE=cover | HEAD=후크가 담긴 완전한 문장 제목 (12~20자) | IMAGE_KEY=영어 이미지 키워드
2. TYPE=program | HEAD=완전한 문장 (12~20자) | BODY=완전한 구어체 문장 (20~40자) | IMAGE_KEY=영어 이미지 키워드
3. TYPE=impact | HEAD=완전한 문장 (12~20자) | BODY=완전한 구어체 문장 (20~40자) | IMAGE_KEY=영어 이미지 키워드
(이후 필요한 카드 개수만큼 이 형식 반복)

⚠️ 중요: 
- HEAD와 BODY는 절대 잘리지 않도록 완전한 문장으로 작성하세요. "..." 사용 금지.
- 각 카드는 서로 다른 내용을 담아야 합니다. 절대 중복하지 마세요.
- 후크를 활용하여 독자의 흥미를 유발하세요."""
        
        data = {
            "model": "llama-3.3-70b-versatile",
            "messages": [
                {
                    "role": "system",
                    "content": "You are a helpful assistant that creates card news scripts in Korean."
                },
                {
                    "role": "user",
                    "content": prompt
                }
            ],
            "max_tokens": 2000,
            "temperature": 0.7,
        }
        
        response = requests.post(url, headers=headers, json=data, timeout=60)
        response.raise_for_status()
        result = response.json()
        
        if "choices" in result and len(result["choices"]) > 0:
            content = result["choices"][0]["message"]["content"]
            return content.strip()
    except Exception as e:
        print(f"Perplexity API 오류: {e}")
        return None
    
    return None


def summarize_news(news_content: str, news_title: str = "") -> str:
    """
    카드뉴스 문구 생성.
    - Gemini 기반 `generate_cardnews_with_gemini`만 사용
    - Gemini 실패 시 카드뉴스 문구를 생성하지 않고 빈 문자열 반환
    """
    # HTML 태그 제거
    clean_title = remove_html_tags(news_title)
    clean_content = remove_html_tags(news_content)
    
    if not clean_content:
        print("⚠️ 내용이 없음, 카드뉴스 문구를 생성하지 않습니다.")
        return ""
    
    # 1순위이자 유일한 경로: Gemini
    ai_result: str | None = None
    quota_exceeded = False
    try:
        ai_result = generate_cardnews_with_gemini(clean_content, clean_title)
    except Exception as e:
        error_str = str(e)
        if "429" in error_str or "quota" in error_str.lower() or "ResourceExhausted" in error_str:
            quota_exceeded = True
        print(f"⚠️ AI 카드뉴스 생성 중 예외 발생(Gemini), 카드뉴스 문구를 생성하지 않습니다: {e}")
        ai_result = None
    
    if ai_result and len(ai_result) > 300 and "TYPE=cover" in ai_result and "TYPE=closing" in ai_result:
        # 8장 카드 형식으로 잘 생성된 경우
        card_count = ai_result.count("TYPE=")
        print(f"✅ Gemini 카드뉴스 생성 성공: {len(ai_result)}자, {card_count}장 카드")
        return ai_result
    
    if quota_exceeded:
        print("⚠️ Gemini API 쿼터 초과: 오늘 무료 호출 한도(20회)를 모두 사용했습니다.")
        print("💡 쿼터는 UTC 기준 자정(한국 시간 오전 9시)에 리셋됩니다.")
        print("💡 쿼터 상태 확인: Google AI Studio (https://aistudio.google.com) 또는 Google Cloud Console에서 확인하세요.")
    else:
        print("⚠️ Gemini 응답이 없거나 형식이 맞지 않아, 카드뉴스 문구를 생성하지 않습니다.")
    return ""


def format_card_script_lines(script: str) -> str:
    """
    생성된 카드뉴스 스크립트를 보기 좋게 줄바꿈.
    - '1. TYPE=...' '2. TYPE=...' 처럼 한 줄로 붙어 있으면
      각 카드가 한 줄씩 보이도록 개행을 추가한다.
    """
    if not script:
        return ""
    
    # 이미 여러 줄이면 그대로 사용
    if "\n" in script:
        return script
    
    import re
    parts = re.split(r"(?=\d+\.\s*TYPE=)", script.strip())
    parts = [p.strip() for p in parts if p.strip()]
    return "\n".join(parts)


def parse_card_script(script: str) -> List[Dict]:
    """카드 스크립트 파싱."""
    cards = []
    lines = script.strip().split("\n")
    
    for line in lines:
        line = line.strip()
        if not line or not line[0].isdigit():
            continue
        
        match = re.match(r'^\d+\.\s*', line)
        if match:
            line = line[match.end():]
        
        card = {}
        parts = line.split("|")
        
        for part in parts:
            part = part.strip()
            if "=" in part:
                key, value = part.split("=", 1)
                key = key.strip()
                value = value.strip()
                
                if key == "TYPE":
                    card["type"] = value.lower()
                elif key == "HEAD":
                    card["head"] = value
                elif key == "BODY":
                    card["body"] = value
                elif key == "IMAGE_KEY":
                    card["image_key"] = value
        
        if card:
            cards.append(card)
    
    return cards


def build_image_prompt_base(description: str) -> str:
    """
    Bing Copilot / 나노바나나 / ChatGPT 무료 이미지 생성기에 그대로 붙여 넣어
    사용할 수 있는 공통 프롬프트 템플릿.

    - 브랜드 컬러, 일러스트 스타일, 여백 규칙을 고정해 두고
      description 부분만 카드별로 바꿔서 사용한다.
    """
    return f"""충남콘텐츠진흥원(충콘진) 브랜드 카드뉴스용 일러스트 한 장을 만든다.
정사각형(1:1) 비율, SNS용 카드뉴스 스타일.

디자인 스타일:
- 단순한 플랫 일러스트, 굵은 외곽선, 아이콘 느낌의 캐릭터와 오브젝트
- 복잡한 배경 대신 여백이 넉넉하고 정보가 잘 읽히게

컬러 규칙:
- 네이비 #1C2F63, 노랑 #C7AB2E, 빨강 #D81918, 검정 #231815, 회색 #9EA0A2, 흰색만 사용한다.

레이아웃:
- 상단 또는 중앙에 한국어 텍스트가 들어갈 넓은 여백을 남기고,
- 텍스트 영역을 가리는 요소는 최소화한다.

{description}

flat illustration, vector style, 1:1 aspect ratio, no text in image.
"""


def build_card_image_prompt(card: Dict[str, str]) -> str:
    """
    카드뉴스 한 장에 대한 이미지 생성 프롬프트를 생성한다.
    - TYPE / HEAD / BODY / IMAGE_KEY 정보를 바탕으로
      Bing Copilot, 나노바나나 등 웹 UI에 바로 붙여 넣을 수 있는
      한국어 프롬프트를 만들어 준다.
    """
    card_type = card.get("type", "").lower()
    head = card.get("head", "")
    body = card.get("body", "")
    image_key = card.get("image_key", "")

    if card_type == "cover":
        description = f"""[커버 카드]
주제: "{head}"를 한눈에 보여주는 장면.
충남콘텐츠진흥원이 지역 콘텐츠·음악·프로그램을 지원해서 큰 성과를 낸 이미지를 상징적으로 표현한다.
IMAGE_KEY 키워드: {image_key}"""
    elif card_type == "program":
        description = f"""[프로그램 소개 카드]
주제: "{head}"
내용: {body} 를 시각적으로 표현한다.
지원 프로그램, 교육, 워크숍, 현장 활동 장면을 중심으로 구성한다.
IMAGE_KEY 키워드: {image_key}"""
    elif card_type == "impact":
        description = f"""[성과/임팩트 카드]
주제: "{head}"
내용: {body} 를 성과, 성장, 변화가 느껴지도록 상징적으로 표현한다.
그래프, 트로피, 사람들의 반응 등으로 성과를 강조한다.
IMAGE_KEY 키워드: {image_key}"""
    else:  # closing
        description = f"""[마무리 카드]
주제: "{head}"
내용: {body} 를 시각적으로 표현한다.
충남콘텐츠진흥원 CI와 함께, 홈페이지 방문 또는 다음 콘텐츠를 기대하게 만드는 장면.
IMAGE_KEY 키워드: {image_key}"""

    return build_image_prompt_base(description)


# =========================
# Iconify API를 이용한 아이콘 추천
# =========================

ICONIFY_SEARCH_ENDPOINT = "https://api.iconify.design/search"
MATERIAL_ICONS_BASE_URL = "https://fonts.google.com/icons"


def search_iconify_icons(query: str, limit: int = 3) -> List[str]:
    """
    Iconify 공개 API를 사용해 관련 아이콘 이름을 검색한다.
    - Iconify는 별도의 API 키가 필요 없고, 완전 무료로 사용할 수 있다.
    - 반환 값: 'mdi:home', 'material-symbols:music-note' 같은 아이콘 이름 리스트
    """
    if not query:
        return []

    try:
        resp = requests.get(
            ICONIFY_SEARCH_ENDPOINT,
            params={"query": query, "limit": limit},
            timeout=5,
        )
        resp.raise_for_status()
        data = resp.json()
        raw_icons = data.get("icons", [])

        icon_names: List[str] = []
        for item in raw_icons:
            if isinstance(item, str):
                icon_names.append(item)
            elif isinstance(item, dict):
                # Iconify 검색 응답 포맷이 바뀔 수 있으므로 안전하게 처리
                name = (
                    item.get("name")
                    or item.get("icon")
                    or item.get("slug")
                )
                if isinstance(name, str):
                    icon_names.append(name)

        return icon_names[:limit]
    except Exception as e:
        print(f"Iconify 아이콘 검색 오류: {e}")
        return []


def search_material_icons(query: str, limit: int = 3) -> List[Dict[str, str]]:
    """
    Material Icons를 검색한다. (Google Fonts)
    - API 키 불필요, 무료 사용 가능
    - 반환 값: [{"name": "home", "url": "https://fonts.gstatic.com/..."}, ...]
    """
    if not query:
        return []
    
    # Material Icons는 공식 검색 API가 없으므로 Iconify에서 material-symbols로 검색
    try:
        # material-symbols로 검색 (Material Icons의 최신 버전)
        iconify_results = search_iconify_icons(f"material-symbols:{query}", limit=limit * 2)
        
        material_icons = []
        for icon_name in iconify_results:
            if icon_name.startswith("material-symbols:") or icon_name.startswith("material-icons:"):
                # Iconify에서 SVG URL 생성
                icon_id = icon_name.replace("material-symbols:", "").replace("material-icons:", "")
                svg_url = f"https://api.iconify.design/{icon_name}.svg"
                material_icons.append({
                    "name": icon_id,
                    "iconify_name": icon_name,
                    "svg_url": svg_url,
                    "source": "material-icons"
                })
                if len(material_icons) >= limit:
                    break
        
        return material_icons
    except Exception as e:
        print(f"Material Icons 검색 오류: {e}")
        return []


def download_svg(url: str, filename: str) -> Optional[bytes]:
    """SVG 파일을 다운로드한다."""
    try:
        resp = requests.get(url, timeout=10)
        resp.raise_for_status()
        return resp.content
    except Exception as e:
        print(f"SVG 다운로드 오류 ({url}): {e}")
        return None


def download_unsplash_image(query: str, access_key: str = "", limit: int = 1) -> List[Dict[str, any]]:
    """
    Unsplash에서 이미지를 검색하고 다운로드한다.
    - access_key가 없으면 검색만 수행 (다운로드는 사용자가 직접)
    """
    if not query:
        return []
    
    images = []
    
    # Unsplash API는 액세스 키가 필요하지만, 공개 검색은 가능
    # 여기서는 검색 결과 URL만 제공 (실제 다운로드는 선택적)
    try:
        if access_key:
            url = "https://api.unsplash.com/search/photos"
            headers = {"Authorization": f"Client-ID {access_key}"}
            params = {"query": query, "per_page": limit, "orientation": "squarish"}
            resp = requests.get(url, headers=headers, params=params, timeout=10)
            resp.raise_for_status()
            data = resp.json()
            
            for item in data.get("results", [])[:limit]:
                images.append({
                    "url": item["urls"]["regular"],
                    "download_url": item["links"]["download"],
                    "thumbnail": item["urls"]["thumb"],
                    "description": item.get("description", ""),
                    "source": "unsplash"
                })
        else:
            # API 키 없이 검색 URL만 제공
            search_url = f"https://unsplash.com/s/photos/{query.replace(' ', '-')}"
            images.append({
                "search_url": search_url,
                "query": query,
                "source": "unsplash",
                "note": "Unsplash API 키가 필요합니다. 검색 링크를 제공합니다."
            })
    except Exception as e:
        print(f"Unsplash 검색 오류: {e}")
    
    return images


def download_pexels_image(query: str, api_key: str = "", limit: int = 1) -> List[Dict[str, any]]:
    """
    Pexels에서 이미지를 검색한다.
    - API 키가 필요하지만 무료 제공
    """
    if not query:
        return []
    
    images = []
    
    try:
        if api_key:
            url = "https://api.pexels.com/v1/search"
            headers = {"Authorization": api_key}
            params = {"query": query, "per_page": limit, "orientation": "square"}
            resp = requests.get(url, headers=headers, params=params, timeout=10)
            resp.raise_for_status()
            data = resp.json()
            
            for item in data.get("photos", [])[:limit]:
                images.append({
                    "url": item["src"]["large"],
                    "download_url": item["src"]["original"],
                    "thumbnail": item["src"]["medium"],
                    "photographer": item.get("photographer", ""),
                    "source": "pexels"
                })
        else:
            # API 키 없이 검색 URL만 제공
            search_url = f"https://www.pexels.com/ko-kr/search/{query.replace(' ', '%20')}/"
            images.append({
                "search_url": search_url,
                "query": query,
                "source": "pexels",
                "note": "Pexels API 키가 필요합니다. 무료로 발급받을 수 있습니다: https://www.pexels.com/api/"
            })
    except Exception as e:
        print(f"Pexels 검색 오류: {e}")
    
    return images


def create_images_zip(images_data: List[Dict], zip_filename: str) -> Optional[bytes]:
    """
    다운로드한 이미지들을 ZIP 파일로 묶는다.
    images_data: [{"filename": "card_01_icon.svg", "content": b"...", "type": "icon"}, ...]
    """
    try:
        zip_buffer = io.BytesIO()
        with zipfile.ZipFile(zip_buffer, 'w', zipfile.ZIP_DEFLATED) as zip_file:
            for img_data in images_data:
                if img_data.get("content"):
                    zip_file.writestr(img_data["filename"], img_data["content"])
        
        zip_buffer.seek(0)
        return zip_buffer.getvalue()
    except Exception as e:
        print(f"ZIP 파일 생성 오류: {e}")
        return None

# =========================
# 네이버 뉴스 검색 함수
# =========================

def search_naver_news(keyword: str, display: int = 10) -> List[Dict]:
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
    except Exception as e:
        st.error(f"네이버 뉴스 검색 오류: {e}")
        return []


def filter_duplicates_live(articles: List[Dict]) -> List[Dict]:
    """중복 기사 필터링."""
    seen_links = set()
    filtered = []
    
    for article in articles:
        link = article.get("link", "")
        if link and link not in seen_links:
            seen_links.add(link)
            filtered.append(article)
    
    return filtered

# =========================
# 카드뉴스 이미지 생성 함수 (Material Design 3 스타일)
# =========================

def get_default_design_spec(card_item: Dict) -> Dict:
    """기본 디자인 스펙 (Material Design 3 스타일)."""
    card_type = card_item.get("type", "program")
    
    if card_type == "cover":
        return {
            "background_gradient": [COLORS["primary"], COLORS["primary_container"]],
            "text_color": COLORS["on_primary"],
        }
    elif card_type == "closing":
        return {
            "background_gradient": [COLORS["secondary"], COLORS["tertiary"]],
            "text_color": COLORS["on_secondary"],
        }
    else:
        return {
            "background_gradient": [COLORS["surface"], COLORS["surface_variant"]],
            "text_color": COLORS["on_surface"],
        }


def create_cardnews_with_spec(card_item: Dict, card_num: int, total_cards: int) -> Image.Image:
    """카드뉴스 이미지 생성 (Material Design 3 스타일)."""
    design_spec = get_default_design_spec(card_item)
    
    bg_colors = design_spec.get("background_gradient", [COLORS["surface"], COLORS["surface_variant"]])
    img = create_gradient_background(1080, 1080, bg_colors[0], bg_colors[1])
    draw = ImageDraw.Draw(img)
    
    # 로고 삽입
    logo_path = os.path.join(BASE_DIR, "logo.png")
    if os.path.exists(logo_path):
        try:
            logo = Image.open(logo_path)
            logo_size = (200, 60)
            logo = logo.resize(logo_size, Image.Resampling.LANCZOS)
            
            logo_bg = Image.new("RGBA", (220, 80), (255, 255, 255, 230))
            img.paste(logo_bg, (40, 40), logo_bg)
            img.paste(logo, (50, 50), logo if logo.mode == "RGBA" else None)
        except Exception:
            pass
    
    card_type = card_item.get("type", "")
    if card_type != "cover" and card_num < total_cards:
        # Material Design 3 스타일의 원형 번호 표시
        circle_center = (80, 140)
        circle_radius = 40
        draw.ellipse(
            [
                circle_center[0] - circle_radius,
                circle_center[1] - circle_radius,
                circle_center[0] + circle_radius,
                circle_center[1] + circle_radius,
            ],
            fill=hex_to_rgb(COLORS["primary"]),
        )
        
        font_num = get_font(56, bold=True)
        num_text = f"{card_num:02d}"
        num_bbox = font_num.getbbox(num_text)
        num_width = num_bbox[2] - num_bbox[0]
        num_height = num_bbox[3] - num_bbox[1]
        draw.text(
            (
                circle_center[0] - num_width // 2,
                circle_center[1] - num_height // 2,
            ),
            num_text,
            font=font_num,
            fill=hex_to_rgb(COLORS["on_primary"]),
        )
    
    text_color = design_spec.get("text_color", COLORS["on_surface"])
    text_rgb = hex_to_rgb(text_color)
    
    head_text = card_item.get("head", "")
    if head_text:
        head_font = get_font(48, bold=True)
        head_lines = wrap_text(head_text, head_font, 800)
        
        head_y = 250
        for line in head_lines:
            draw.text((120, head_y), line, font=head_font, fill=text_rgb)
            _, line_height = get_text_size(line, head_font)
            head_y += int(line_height * 1.6)
    
    body_text = card_item.get("body", "")
    if body_text and card_type != "cover":
        body_font = get_font(32, bold=False)
        body_lines = wrap_text(body_text, body_font, 900)
        
        body_y = head_y + 30
        for line in body_lines:
            draw.text((120, body_y), line, font=body_font, fill=text_rgb)
            _, line_height = get_text_size(line, body_font)
            body_y += int(line_height * 1.6)
    
    return img

# =========================
# UI 구현
# =========================

st.title("🎨 충남콘텐츠진흥원 카드뉴스 자동화")

# 테스트 모드 안내
if TEST_MODE:
    st.info("🧪 **테스트 모드 활성화**: 크롤링 1개만 표시, 원문요약/카드뉴스 문구는 한 번만 생성됩니다. 문구는 편집 가능합니다.")

# Gemini API 쿼터 대시보드 (사이드바)
with st.sidebar:
    st.header("📊 Gemini API 쿼터 현황")
    
    if not GEMINI_API_KEYS:
        st.error("⚠️ Gemini API 키가 설정되지 않았습니다.")
    else:
    quota_status = get_gemini_quota_status()
    
        if not quota_status:
            st.warning("⚠️ 쿼터 정보를 불러올 수 없습니다.")
        else:
    for key_name, status in quota_status.items():
        remaining = status["remaining"]
        count = status["count"]
        limit = status["limit"]
        is_warning = status["is_warning"]
        is_exceeded = status["is_exceeded"]
        
        if is_exceeded:
            st.error(f"**{key_name}**: {count}/{limit}회 사용 (쿼터 초과)")
        elif is_warning:
            st.warning(f"**{key_name}**: {count}/{limit}회 사용 (남은 횟수: {remaining}회)")
        else:
            st.success(f"**{key_name}**: {count}/{limit}회 사용 (남은 횟수: {remaining}회)")
    
    st.markdown("---")
    st.caption("💡 하루 20회 제한, 15회 사용 시 경고 표시")
    
    # 새로고침 버튼 추가 (항상 최신 데이터 표시)
    if st.button("🔄 쿼터 현황 새로고침", use_container_width=True, key="refresh_quota"):
        st.rerun()

st.markdown("---")

tab_auto, tab_live, tab_history = st.tabs(["🌅 오늘의 자동 추천 기사", "🔍 실시간 뉴스 검색", "📊 기록 보기"])

with tab_auto:
    col_header1, col_header2 = st.columns([3, 1])
    with col_header1:
        st.markdown("### 🌅 오늘의 자동 추천 기사")
    with col_header2:
        if st.button("🔄 지금 크롤링", type="primary", key="auto_crawl_btn", use_container_width=True):
            with st.spinner("크롤링 중입니다... (30초~1분 소요)"):
                try:
                    daily_fetch_path = os.path.join(BASE_DIR, "daily_fetch.py")
                    if os.path.exists(daily_fetch_path):
                        result = subprocess.run(
                            [sys.executable, daily_fetch_path],
                            capture_output=True,
                            text=True,
                            timeout=120,
                        )
                        if result.returncode == 0:
                            st.success("✅ 크롤링이 완료되었습니다!")
                            data = load_daily_recommendations()
                            if data and data.get("date") == datetime.now().strftime("%Y-%m-%d"):
                                st.info("페이지를 새로고침합니다...")
                                st.rerun()
                        else:
                            st.error(f"크롤링 오류: {result.stderr}")
                except Exception as e:
                    st.error(f"크롤링 실행 오류: {e}")
    
    data = load_daily_recommendations()
    if not data:
        st.warning("⚠️ 오늘의 추천 기사가 없습니다. '지금 크롤링' 버튼을 클릭하여 기사를 수집하세요.")
    else:
        date_str = data.get("date", "")
        crawled_at = data.get("crawled_at", "")
        today_str = datetime.now().strftime("%Y-%m-%d")
        
        # 크롤링 시점 정보 표시 (시분초 포함)
        if crawled_at:
            # crawled_at이 이미 시분초 포함된 형식인 경우
            st.info(f"📅 마지막 크롤링: {crawled_at}")
        elif date_str:
            # crawled_at이 없으면 파일 수정 시간 확인
            try:
                file_mtime = os.path.getmtime(DAILY_REC_PATH)
                mtime_datetime = datetime.fromtimestamp(file_mtime)
                crawled_time = mtime_datetime.strftime("%Y-%m-%d %H:%M:%S")
                st.info(f"📅 마지막 크롤링: {crawled_time}")
            except:
                st.info(f"📅 마지막 크롤링 날짜: {date_str}")
        
        if date_str != today_str:
            st.warning(f"⚠️ 마지막 크롤링 날짜: {date_str} (오늘: {today_str})")
        
        items = data.get("items", [])
        if not items:
            st.info("📭 추천 기사가 없습니다.")
        else:
            # HTML 태그 제거 및 중복 제거
            for item in items:
                item["title"] = remove_html_tags(item.get("title", ""))
                item["description"] = remove_html_tags(item.get("description", ""))
            
            items = remove_duplicate_articles(items)
            items = filter_articles_by_date(items, days=3)
            
            selected_article = None
            
            if not items:
                st.info("📭 3일 이내 추천 기사가 없습니다.")
            else:
                # 관련도 점수로 정렬 (점수가 0인 제외 기사는 필터링)
                filtered_items = [item for item in items if item.get("relevance_score", 0) > 0]
                filtered_items.sort(key=lambda x: x.get("relevance_score", 0), reverse=True)
                
                article_options = {}
                for item in filtered_items:
                    title = item.get("title", "")
                    pubdate = item.get("pubDate", "")
                    score = item.get("relevance_score", 0)
                    pubdate_str = parse_pubdate(pubdate)
                    key = f"{title} | {pubdate_str} | 관련도: {score}점"
                    article_options[key] = item
                
                # 기사 선택
                if article_options:
                    st.markdown("### 기사 선택")
                    selected_key = st.radio("기사 선택", list(article_options.keys()), key="auto_radio_all", label_visibility="collapsed")
                    selected_article = article_options[selected_key]
                else:
                    st.info("📭 표시할 기사가 없습니다.")
                    selected_article = None
            
            if selected_article:
                st.markdown("---")
                st.markdown("### 📰 선택한 기사 정보")
                
                col1, col2 = st.columns([3, 1])
                with col1:
                    st.markdown(f"**제목:** {selected_article.get('title', '')}")
                    st.markdown(f"**원문 링크:** {selected_article.get('link', '')}")
                with col2:
                    relevance = selected_article.get("relevance", {})
                    score = relevance.get("score", 0)
                    level = relevance.get("level", "언급_없음")
                    st.metric("관련도", f"{score}점", level)
                
                # 크롤링 이유 표시
                st.markdown("**크롤링 이유:**")
                reason = relevance.get("reason", "정보 없음")
                if "키워드 기반 분석" in reason:
                    st.info(f"🔍 {reason}")
                else:
                    st.info(f"🤖 {reason}")
                
                st.markdown("**원문 요약:**")
                
                # st.session_state에 저장된 요약이 있으면 우선 사용 (파일 저장 전 임시 저장)
                article_link = selected_article.get("link", "")
                session_overview_key = f"article_overview_{article_link}"
                overview = st.session_state.get(session_overview_key, selected_article.get("article_overview", ""))
                
                # 처음 진입 시, 또는 품질이 나쁜 옛 요약이면 항상 재생성
                clean_title = remove_html_tags(selected_article.get("title", "") or "")
                
                # 제목 반복 체크 (기존 저장된 요약만 체크, 새로 생성된 요약은 체크 안 함)
                is_title_repetition = False
                if overview and not session_overview_key in st.session_state:
                    # 파일에서 로드된 기존 요약만 체크
                    is_title_repetition = check_title_repetition(overview, clean_title)
                    if is_title_repetition:
                        print(f"🔍 제목 반복 감지: 제목='{clean_title[:50]}...', 요약 시작='{overview[:50] if overview else ''}...'")

                needs_regeneration = (
                    not overview  # 요약이 아예 없거나
                    or len(overview) < 200  # 200자 미만으로 너무 짧거나
                    or "..." in overview
                    or "…" in overview
                    or "중략" in overview
                    or is_title_repetition  # 제목 반복 체크 (기존 요약만)
                )
                
                # 테스트 모드: 이미 요약이 있으면 재생성하지 않음
                if TEST_MODE and overview and len(overview) >= 200:
                    needs_regeneration = False
                
                if needs_regeneration:
                    # 무한 루프 방지: 이미 시도한 경우 체크
                    article_key = f"summary_attempt_{selected_article.get('link', '')}"
                    # 제목 반복이 감지된 경우 강제로 재시도 (기존 시도 기록 삭제)
                    if is_title_repetition and article_key in st.session_state:
                        del st.session_state[article_key]
                        print(f"🔄 제목 반복 감지로 인한 강제 재시도")
                    
                    if article_key not in st.session_state:
                        st.session_state[article_key] = "attempting"
                        
                        title = selected_article.get("title", "")
                        description = selected_article.get("description", "")
                        
                        if description:
                            try:
                                overview, error_message = summarize_article_overview_live(description, title)
                                if overview and len(overview.strip()) > 0:
                                    # st.session_state에 저장 (파일 저장 전 임시 저장)
                                    st.session_state[session_overview_key] = overview
                                    selected_article["article_overview"] = overview
                                    st.session_state[article_key] = "success"
                                    print(f"✅ 요약 저장 완료: {len(overview)}자 - {overview[:100]}...")
                                    # 성공 시에만 rerun하여 쿼터 현황 업데이트
                                    st.rerun()
                                else:
                                    # 실패 시 에러 메시지를 overview에 저장하여 재시도 방지
                                    error_msg = error_message if error_message else "⚠️ 요약 생성 실패: Gemini API가 빈 응답을 반환했습니다."
                                    st.session_state[session_overview_key] = error_msg
                                    selected_article["article_overview"] = error_msg
                                    st.session_state[article_key] = "failed"
                                    # 실패 시 rerun하지 않음 (무한 루프 방지)
                            except Exception as e:
                                error_message = f"⚠️ 요약 생성 중 오류 발생: {str(e)[:200]}"
                                selected_article["article_overview"] = error_message
                                st.session_state[article_key] = "failed"
                                print(f"⚠️ 요약 생성 중 오류 발생: {e}")
                                import traceback
                                traceback.print_exc()
                                # 실패 시 rerun하지 않음 (무한 루프 방지)
                        else:
                            selected_article["article_overview"] = "요약할 내용이 없습니다."
                            st.session_state[article_key] = "no_content"
                    
                    # 상태 확인 및 overview 설정 (st.session_state 우선)
                    state = st.session_state.get(article_key, "")
                    overview = st.session_state.get(session_overview_key, selected_article.get("article_overview", ""))
                    
                    if state == "attempting":
                        # 아직 진행 중이면 스피너 표시 (하지만 이미 실행 완료됨)
                        st.info("⏳ 요약 생성 중... 잠시만 기다려주세요.")
                        error_message = ""
                    elif state == "failed" or (overview and overview.startswith("⚠️")):
                        # 실패한 경우 에러 메시지 표시
                        error_message = overview if overview else "⚠️ 요약 생성 실패"
                    else:
                        # 성공한 경우 또는 기존 요약 사용
                        error_message = ""
                
                # HTML 태그 제거 후 표시
                if overview and len(overview.strip()) > 0:
                    clean_overview = remove_html_tags(overview)
                else:
                    if error_message:
                        clean_overview = error_message
                else:
                    clean_overview = "요약을 생성할 수 없습니다. (Gemini API 호출 실패 또는 쿼터 초과 가능)"
                
                # 충남콘텐츠진흥원 관련 키워드 강조
                keywords = ["충남콘텐츠진흥원", "진흥원", "충콘진", "충남콘텐츠코리아랩", "김곡미"]
                highlighted_overview = clean_overview
                for keyword in keywords:
                    if keyword in highlighted_overview:
                        highlighted_overview = highlighted_overview.replace(
                            keyword, 
                            f"<strong style='font-size: 1.1em; font-weight: bold;'>{keyword}</strong>"
                        )
                
                # 불릿 포인트 형식으로 표시 (이미 불릿이 있으면 그대로, 없으면 줄바꿈으로 구분)
                if "•" in highlighted_overview or "-" in highlighted_overview:
                    # 이미 불릿 포인트 형식인 경우
                    formatted_overview = highlighted_overview.replace("\n•", "<br>•").replace("\n-", "<br>-")
                else:
                    # 줄바꿈으로 구분
                    formatted_overview = highlighted_overview.replace("\n", "<br>")
                
                # 크롤링 이유와 같은 크기로 표시
                st.markdown(f'<div style="font-size: 0.95em; line-height: 1.8; padding: 10px 0;">{formatted_overview}</div>', unsafe_allow_html=True)
                
                # 카드뉴스 생성
                st.markdown("---")
                st.markdown("### 🎨 카드뉴스 생성")
                
                # 자동으로 카드뉴스 생성
                article_key = f"auto_{selected_article.get('link', '')}"
                
              # # 카드뉴스 문구 생성
                # 생성 완료 여부 확인 (script가 있으면 완료된 것으로 간주)
              # # ⚠️ 한 번 생성된 카드뉴스는 사용자가 다른 기사를 눌렀다가 돌아와도 그대로 유지해야 하므로
              # #     자동으로 "기본 템플릿"이라고 판단해서 삭제하지 않는다.
                script_exists = article_key in st.session_state and st.session_state.get(f"{article_key}_script")
                script_value = st.session_state.get(f"{article_key}_script", "") if script_exists else None
                is_generating = st.session_state.get(f"{article_key}_generating", False)
                
                # script가 있고 유효하면 생성 로직을 건너뛰고 바로 표시
                if script_exists and script_value and len(script_value) > 50:
                    # 이미 생성 완료된 경우 - 표시 로직으로 바로 이동 (아래 코드에서 처리)
                    pass
                # 테스트 모드: 이미 문구가 있으면 재생성하지 않음
                elif TEST_MODE and script_exists and script_value and len(script_value) > 50:
                    pass
                elif not script_exists or not script_value or len(script_value) <= 50:
                    # 무한 루프 방지: 이미 시도 중인지 확인 (타임아웃 60초)
                    import time
                    current_time = time.time()
                    last_attempt_time = st.session_state.get(f"{article_key}_last_attempt", 0)
                    
                    # 60초 이내에 시도했다면 대기 (단, generating이 True일 때만)
                    if current_time - last_attempt_time < 60 and is_generating:
                        st.info("⏳ 카드뉴스 문구를 생성하는 중입니다...")
                        st.info("💡 생성이 완료되지 않았다면 페이지를 새로고침해주세요.")
                        
              #         # 디버깅 정보 항상 표시
                        with st.expander("🔍 카드뉴스 생성 상태 디버깅 정보", expanded=False):
                            generating = st.session_state.get(f"{article_key}_generating", False)
                            has_error = st.session_state.get(f"{article_key}_error", False)
                            
                            if generating:
                                status_text = "생성 중"
                                status_color = "🟡"
                            elif has_error:
                                status_text = "오류 발생"
                                status_color = "🔴"
                            elif article_key in st.session_state and st.session_state.get(f"{article_key}_script"):
                                status_text = "완료"
                                status_color = "🟢"
                            else:
                                status_text = "대기 중"
                                status_color = "⚪"
                            
                            st.write(f"**생성 상태:** {status_color} `{status_text}`")
                            st.write(f"**Gemini API 키 설정 여부:** `{'✅ 설정됨' if GEMINI_API_KEYS else '❌ 설정 안 됨'}`")
                            st.write(f"**마지막 시도 시간:** `{time.strftime('%Y-%m-%d %H:%M:%S', time.localtime(last_attempt_time)) if last_attempt_time > 0 else '없음'}`")
                            
                            if article_key in st.session_state and st.session_state.get(f"{article_key}_script"):
                                script = st.session_state.get(f"{article_key}_script")
                                st.write(f"**생성된 문구 길이:** `{len(script) if script else 0}자`")
                                if script and len(script) > 50:
                                    st.write(f"**생성된 문구 앞 200자:**")
                                    st.code(script[:200] + "..." if len(script) > 200 else script, language="text")
                                elif script:
                                    st.warning(f"⚠️ 생성된 문구가 너무 짧습니다. (길이: {len(script)}자)")
                                    st.code(script, language="text")
                                else:
                                    st.error("⚠️ script가 빈 문자열입니다!")
                            else:
                                st.warning("⚠️ 아직 생성된 문구가 없습니다.")
                                if generating:
                                    st.write("**현재 상태:** 생성 중... (60초 후 자동 재시도)")
                                elif has_error:
                                    st.write("**현재 상태:** 오류 발생 - 기본 템플릿 생성도 실패했습니다.")
                                else:
                                    st.write("**가능한 원인:**")
                                    st.write("- Gemini API 호출 중...")
                                    st.write("- API 응답 대기 중...")
                                    st.write("- 오류 발생 (상세 정보는 아래 확인)")
                    else:
                        # 생성 시작
                        st.session_state[f"{article_key}_generating"] = True
                        st.session_state[f"{article_key}_last_attempt"] = current_time
                        st.session_state[f"{article_key}_error"] = False
                        
                        title = selected_article.get("title", "")
                        description = selected_article.get("description", "")
                        
                        if not title and not description:
                            st.error("기사 제목과 내용이 없습니다.")
                            st.session_state[f"{article_key}_generating"] = False
                        else:
                            content = f"{title}\n\n{description}"
                            
                            try:
                                # 디버깅 정보를 먼저 표시 (spinner 전에)
                                debug_expander = st.expander("🔍 카드뉴스 생성 디버깅 정보", expanded=False)
                                
                                with st.spinner("카드뉴스 문구를 생성하는 중... (최대 30초 소요)"):
                                    script = summarize_news(content, title)
                                
                                # 디버깅 정보를 항상 화면에 표시 (spinner 밖에서)
                                with debug_expander:
                                    st.write(f"**반환값 타입:** `{type(script)}`")
                                    st.write(f"**반환값 길이:** `{len(script) if script else 0}자`")
                                    if script:
                                        st.write("**반환값 앞 200자:**")
                                        st.code(
                                            script[:200] + "..." if len(script) > 200 else script,
                                            language="text",
                                        )
                                    else:
                                        st.error("⚠️ script가 None입니다!")
                                
                                if script and len(script) > 50:
                                    formatted = format_card_script_lines(script)
                                    # 결과 저장
                                    st.session_state[f"{article_key}_script"] = formatted
                                    st.session_state[f"{article_key}_article"] = selected_article
                                    st.session_state[f"{article_key}_generating"] = False
                                    st.session_state[f"{article_key}_error"] = False
                                    st.success(f"✅ 카드뉴스 문구 생성 성공! ({len(script)}자)")
                                else:
                                    # 터미널 로그에서 쿼터 초과 메시지 확인 (간단한 휴리스틱)
                                    st.warning(
                                        f"⚠️ AI 응답(카드뉴스)이 없거나 너무 짧습니다. (길이: {len(script) if script else 0}자)"
                                    )
                                    st.info(
                                        "💡 **가능한 원인:**\n"
                                        "- Gemini API 쿼터 초과 (오늘 무료 호출 한도 20회 사용 완료)\n"
                                        "- 쿼터는 UTC 기준 자정(한국 시간 오전 9시)에 리셋됩니다\n"
                                        "- 쿼터 상태 확인: Google AI Studio (https://aistudio.google.com) 또는 Google Cloud Console\n"
                                        "- 터미널 로그에서 상세 에러 메시지를 확인하세요"
                                    )
                                    st.session_state[f"{article_key}_script"] = ""
                                    st.session_state[f"{article_key}_article"] = selected_article
                                    st.session_state[f"{article_key}_generating"] = False
                                    st.session_state[f"{article_key}_error"] = True
                            except Exception as e:
                                    st.error(f"카드뉴스 생성 오류: {e}")
                                    import traceback

                                    with st.expander("🔍 상세 오류 정보", expanded=True):
                                        st.code(traceback.format_exc())

                                        st.session_state[f"{article_key}_generating"] = False
                                        st.session_state[f"{article_key}_error"] = True
                
                # 카드뉴스 문구 표시 (생성 완료된 경우 항상 표시)
                script_key = f"{article_key}_script"
                if script_key in st.session_state:
                    card_script = st.session_state.get(script_key)
                    
                    # 생성 중이 아닐 때만 표시 (생성 중이면 위에서 이미 메시지 표시됨)
                    if not is_generating and card_script and len(card_script) > 50:
                        st.markdown("### 📝 생성된 카드뉴스 문구")
                        # 테스트 모드: 편집 가능하게, 일반 모드: 읽기 전용
                        edited_script = st.text_area(
                            "카드뉴스 문구", 
                            card_script, 
                            height=400, 
                            key=f"script_area_{article_key}",
                            disabled=not TEST_MODE  # 테스트 모드일 때만 편집 가능
                        )
                        
                        # 테스트 모드: 수정된 문구 저장
                        if TEST_MODE and edited_script != card_script:
                            st.session_state[script_key] = edited_script
                            st.info("💡 문구가 수정되었습니다. 아래 '카드뉴스 이미지 자료 준비' 버튼을 사용하세요.")
                            card_script = edited_script  # 수정된 문구로 업데이트
                        
                        # 👉 Bing / 나노바나나 / ChatGPT 무료 이미지용 프롬프트
                        # 테스트 모드: 수정된 문구 사용
                        script_for_parsing = edited_script if (TEST_MODE and 'edited_script' in locals()) else card_script
                        try:
                            cards_for_image = parse_card_script(script_for_parsing)
                        except Exception as e:
                            cards_for_image = []
                            st.error(f"카드뉴스 스크립트 파싱 중 오류가 발생했습니다: {e}")
                        
                        if cards_for_image:
                            with st.expander("🖼 Bing / 나노바나나용 이미지 프롬프트", expanded=False):
                                st.markdown(
                                    "복사해서 **Bing Copilot(이미지), 나노바나나, ChatGPT 무료 이미지 생성** 등에 붙여넣어 사용하세요."
                                )
                                for idx, card_item in enumerate(cards_for_image, start=1):
                                    prompt = build_card_image_prompt(card_item)
                                    st.text_area(
                                        label=f"카드 {idx} 이미지 프롬프트",
                                        value=prompt,
                                        height=260,
                                        key=f"{article_key}_image_prompt_{idx}",
                                    )
                                
                                # 👉 Iconify 아이콘 추천 (벡터 아이콘)
                                st.markdown("### 🎯 카드별 추천 아이콘 (Iconify)")
                                st.markdown(
                                    "- 아래 아이콘 이름을 클릭하면 새 탭에서 SVG가 열립니다.\n"
                                    "- SVG를 저장해서 Canva, 파워포인트 등에 바로 사용할 수 있습니다."
                                )
                                for idx, card_item in enumerate(cards_for_image, start=1):
                                    image_key = card_item.get("image_key") or card_item.get("head", "")
                                    icon_query = (image_key or "").split("|")[0].strip()
                                    icons = search_iconify_icons(icon_query, limit=3)
                                    
                                    if not icons:
                                        continue

                                    st.markdown(f"**카드 {idx}용 아이콘 추천 (검색어: `{icon_query}`)**")
                                    for icon_name in icons:
                                        svg_url = f"https://api.iconify.design/{icon_name}.svg"
                                        st.markdown(
                                            f"- `{icon_name}` → [SVG 열기/다운로드]({svg_url})"
                                        )
                            
                            # 사용자가 마음에 들지 않을 때, 새로운 버전 재생성 버튼
                            if st.button("🔁 다른 버전으로 재생성", key=f"regenerate_{article_key}"):
                                # 기존 스크립트/상태를 초기화하고 다시 생성하도록 설정
                                st.session_state[f"{article_key}_script"] = ""
                                st.session_state[f"{article_key}_generating"] = False
                                st.session_state[f"{article_key}_error"] = False
                                st.session_state[f"{article_key}_last_attempt"] = 0
                                st.rerun()
                        
                        # 이미지 생성 기능 (벡터 이미지 다운로드 + 프롬프트 제공)
                        # 테스트 모드: 수정된 문구 사용, 일반 모드: 원본 문구 사용
                        script_for_images = edited_script if (TEST_MODE and 'edited_script' in locals() and edited_script != card_script) else card_script
                        if script_for_images and len(script_for_images) > 50:
                            cards = parse_card_script(script_for_images)
                if cards:
                                st.markdown("### 🎨 카드뉴스 이미지 자료 준비")
                                
                                # 이미지 생성 버튼
                                image_button_key = f"{article_key}_generate_images"
                                if article_key not in st.session_state or st.session_state.get(f"{article_key}_image_resources") is None:
                                    if st.button("🖼️ 카드뉴스 이미지 자료 준비", key=image_button_key, use_container_width=True):
                                        with st.spinner("벡터 이미지 검색 및 다운로드 중..."):
                                            all_downloaded_images = []
                                            image_resources = {}
                                            
                            for i, card in enumerate(cards, 1):
                                                card_num = f"{i:02d}"
                                                image_key = card.get("image_key", "") or card.get("head", "")
                                                icon_query = image_key.split("|")[0].strip() if image_key else ""
                                                
                                                card_resources = {
                                                    "card_num": i,
                                                    "card": card,
                                                    "iconify_icons": [],
                                                    "material_icons": [],
                                                    "prompt": build_card_image_prompt(card)
                                                }
                                                
                                                # Iconify 아이콘 검색 및 다운로드
                                                if icon_query:
                                                    iconify_results = search_iconify_icons(icon_query, limit=3)
                                                    for icon_name in iconify_results:
                                                        svg_url = f"https://api.iconify.design/{icon_name}.svg"
                                                        svg_content = download_svg(svg_url, f"card_{card_num}_iconify_{icon_name.replace(':', '_')}.svg")
                                                        if svg_content:
                                                            all_downloaded_images.append({
                                                                "filename": f"card_{card_num}_iconify_{icon_name.replace(':', '_')}.svg",
                                                                "content": svg_content,
                                                                "type": "iconify",
                                                                "card_num": i
                                                            })
                                                            card_resources["iconify_icons"].append({
                                                                "name": icon_name,
                                                                "url": svg_url,
                                                                "filename": f"card_{card_num}_iconify_{icon_name.replace(':', '_')}.svg"
                                                            })
                                                
                                                # Material Icons 검색 및 다운로드
                                                if icon_query:
                                                    material_results = search_material_icons(icon_query, limit=3)
                                                    for mat_icon in material_results:
                                                        svg_content = download_svg(mat_icon["svg_url"], f"card_{card_num}_material_{mat_icon['name']}.svg")
                                                        if svg_content:
                                                            all_downloaded_images.append({
                                                                "filename": f"card_{card_num}_material_{mat_icon['name']}.svg",
                                                                "content": svg_content,
                                                                "type": "material-icons",
                                                                "card_num": i
                                                            })
                                                            card_resources["material_icons"].append({
                                                                "name": mat_icon["name"],
                                                                "url": mat_icon["svg_url"],
                                                                "filename": f"card_{card_num}_material_{mat_icon['name']}.svg"
                                                            })
                                                
                                                image_resources[f"card_{i}"] = card_resources
                                            
                                            # ZIP 파일 생성
                                            zip_data = None
                                            if all_downloaded_images:
                                                zip_data = create_images_zip(all_downloaded_images, f"cardnews_images_{article_key}.zip")
                                            
                                            st.session_state[f"{article_key}_image_resources"] = image_resources
                                            st.session_state[f"{article_key}_downloaded_images"] = all_downloaded_images
                                            st.session_state[f"{article_key}_images_zip"] = zip_data
                                            st.rerun()
                                    else:
                                        st.info("💡 위의 '카드뉴스 이미지 자료 준비' 버튼을 눌러 벡터 이미지와 프롬프트를 준비하세요.")
                                   
                                # 이미지 자료 표시
                                if article_key in st.session_state and st.session_state.get(f"{article_key}_image_resources"):
                                    image_resources = st.session_state[f"{article_key}_image_resources"]
                                    downloaded_images = st.session_state.get(f"{article_key}_downloaded_images", [])
                                    
                                    st.success(f"✅ {len(cards)}장의 카드뉴스 이미지 자료가 준비되었습니다!")
                                    
                                    # ZIP 다운로드 버튼
                                    if st.session_state.get(f"{article_key}_images_zip"):
                            st.download_button(
                                            "📦 모든 벡터 이미지 ZIP 다운로드",
                                            st.session_state[f"{article_key}_images_zip"],
                                            f"cardnews_images_{article_key}.zip",
                                            mime="application/zip",
                                            key=f"zip_download_{article_key}",
                                            use_container_width=True
                                        )
                                    
                                    # 각 카드별 자료 표시
                                    for card_key in sorted(image_resources.keys()):
                                        card_res = image_resources[card_key]
                                        card_num = card_res["card_num"]
                                        card = card_res["card"]
                                        
                                        with st.expander(f"📋 카드 {card_num}: {card.get('head', '')[:30]}...", expanded=(card_num == 1)):
                                            # 프롬프트 표시
                                            st.markdown("#### 🎨 이미지 생성 프롬프트")
                                            st.text_area(
                                                f"카드 {card_num} 프롬프트",
                                                card_res["prompt"],
                                                height=150,
                                                key=f"prompt_{card_num}_{article_key}",
                                                label_visibility="collapsed"
                                            )
                                            
                                            # Iconify 아이콘
                                            if card_res["iconify_icons"]:
                                                st.markdown("#### 🎯 Iconify 벡터 아이콘")
                                                cols = st.columns(min(3, len(card_res["iconify_icons"])))
                                                for idx, icon in enumerate(card_res["iconify_icons"]):
                                                    with cols[idx]:
                                                        st.markdown(f"**{icon['name']}**")
                                                        st.markdown(f"[SVG 다운로드]({icon['url']})")
                                            
                                            # Material Icons
                                            if card_res["material_icons"]:
                                                st.markdown("#### 🎯 Material Icons")
                                                cols = st.columns(min(3, len(card_res["material_icons"])))
                                                for idx, icon in enumerate(card_res["material_icons"]):
                                                    with cols[idx]:
                                                        st.markdown(f"**{icon['name']}**")
                                                        st.markdown(f"[SVG 다운로드]({icon['url']})")
                                    
                                    # Canva 작업 가이드
                                    st.markdown("---")
                                    st.markdown("### 📐 Canva 작업 가이드")
                                    with st.expander("💡 Canva에서 카드뉴스 만들기 가이드", expanded=False):
                                        st.markdown("""
                                        #### 1단계: 템플릿 준비
                                        - Canva에서 **1080x1080** 정사각형 템플릿 생성
                                        - 또는 "Instagram Post" 템플릿 사용
                                        
                                        #### 2단계: 배경 설정
                                        - 카드 타입에 따라 배경색 선택:
                                          - **Cover 카드**: 진한 파란색/보라색 계열
                                          - **Program/Impact/Result 카드**: 밝은 회색/흰색 계열
                                          - **Closing 카드**: 연한 파란색/초록색 계열
                                        
                                        #### 3단계: 텍스트 배치
                                        - **HEAD 텍스트**: 상단 중앙, 큰 글씨 (48pt), 볼드
                                        - **BODY 텍스트**: HEAD 아래, 중간 글씨 (32pt), 일반체
                                        - 텍스트 색상은 배경과 대비되게 선택
                                        
                                        #### 4단계: 벡터 이미지 삽입
                                        - 위에서 다운로드한 SVG 파일을 Canva에 업로드
                                        - 적절한 크기로 조정 (카드의 20-30% 정도)
                                        - 텍스트와 겹치지 않게 배치
                                        
                                        #### 5단계: 로고 추가
                                        - 충남콘텐츠진흥원 로고를 좌측 상단에 배치
                                        - 크기: 약 200x60px
                                        
                                        #### 6단계: 카드 번호 (Cover 제외)
                                        - 원형 배경에 카드 번호 표시 (01, 02, ...)
                                        - 좌측 상단, 로고 아래 배치
                                        
                                        #### 팁
                                        - 모든 카드의 폰트와 스타일을 통일하세요
                                        - 여백을 충분히 두어 가독성을 높이세요
                                        - 벡터 이미지는 크기를 조정해도 깨지지 않으니 자유롭게 사용하세요
                                        """)
                        else:
                            st.error("카드 파싱 오류: 생성된 문구를 파싱할 수 없습니다.")
                            st.code(card_script, language="text")
                            st.code(card_script, language="text")
                elif st.session_state.get(f"{article_key}_generating", False):
                    st.info("⏳ 카드뉴스 문구를 생성하는 중입니다...")

with tab_live:
    col1, col2 = st.columns([3, 1])
    with col1:
        st.write("🔍 검색 키워드: 충남콘텐츠진흥원, 충콘진, 충남콘텐츠코리아랩, 김곡미")
        st.code(", ".join(SEARCH_KEYWORDS), language="text")
    with col2:
        if st.button("뉴스 검색", type="primary", use_container_width=True, key="search_btn"):
            with st.spinner("네이버 뉴스에서 기사를 가져오는 중..."):
                all_articles = []
                seen_links = set()
                
                # 모든 키워드로 검색
                display_count = 1 if TEST_MODE else 50  # 테스트 모드: 1개만
                for keyword in SEARCH_KEYWORDS:
                    articles = search_naver_news(keyword, display=display_count)
                    for article in articles:
                        link = article.get("link", "")
                        if link and link not in seen_links:
                            all_articles.append(article)
                            seen_links.add(link)
                        # 테스트 모드: 첫 번째 기사만 사용
                        if TEST_MODE and len(all_articles) >= 1:
                            break
                    # 테스트 모드: 첫 번째 기사만 사용
                    if TEST_MODE and len(all_articles) >= 1:
                        break
                
                if not all_articles:
                    st.warning(f"⚠️ 검색 결과가 없습니다.")
                else:
                    # HTML 태그 제거
                    for article in all_articles:
                        article["title"] = remove_html_tags(article.get("title", ""))
                        article["description"] = remove_html_tags(article.get("description", ""))
                    
                    # 중복 제거 및 날짜 필터링
                    all_articles = remove_duplicate_articles(all_articles)
                    all_articles = filter_articles_by_date(all_articles, days=3)
                    
                    analyzed_articles = []
                    for article in all_articles:
                        relevance = analyze_relevance_live(article)
                        article["relevance"] = relevance
                        article["relevance_score"] = relevance.get("score", 0)
                        analyzed_articles.append(article)
                    
                    st.session_state["live_articles"] = analyzed_articles
                    st.session_state["live_articles_timestamp"] = datetime.now().isoformat()
                    
                    # Slack 알림 (선택사항) - rerun 전에 호출
                    if analyzed_articles:
                        send_slack_notification(f"🔍 실시간 뉴스 검색 완료: {len(analyzed_articles)}개 기사 발견")
                    
                    st.success(f"✅ {len(analyzed_articles)}개의 기사를 찾았습니다!")
                    st.rerun()
    
    if "live_articles" in st.session_state and st.session_state["live_articles"]:
        articles = st.session_state["live_articles"]
        
        if not articles:
            st.info("📭 표시할 기사가 없습니다.")
        else:
            # 검색 결과 통계 표시
            total_count = len(articles)
            filtered_articles = [a for a in articles if a.get("relevance_score", 0) > 0]
            excluded_count = total_count - len(filtered_articles)
            
            if total_count > 0:
                st.info(f"📊 검색 결과: 총 {total_count}개 기사 발견 | 관련 기사: {len(filtered_articles)}개 | 제외: {excluded_count}개")
            
            # 관련도 점수로 정렬 (점수가 0인 제외 기사는 필터링)
            filtered_articles.sort(key=lambda x: x.get("relevance_score", 0), reverse=True)
            
            article_options = {}
            for article in filtered_articles:
                title = article.get("title", "")
                pubdate = article.get("pubDate", "")
                score = article.get("relevance_score", 0)
                pubdate_str = parse_pubdate(pubdate)
                key = f"{title} | {pubdate_str} | 관련도: {score}점"
                article_options[key] = article
            
            # 제외된 기사 목록 표시 (항상 표시)
            if excluded_count > 0:
                with st.expander(f"🔍 제외된 기사 목록 ({excluded_count}개)", expanded=False):
                    excluded_articles = [a for a in articles if a.get("relevance_score", 0) == 0]
                    for i, article in enumerate(excluded_articles[:20], 1):  # 최대 20개만 표시
                        title = article.get("title", "")
                        link = article.get("link", "")
                        relevance = article.get("relevance", {})
                        reason = relevance.get("reason", "정보 없음")
                        st.write(f"{i}. **{title}**")
                        if link:
                            st.markdown(f"   링크: {link}")
                        st.caption(f"   제외 이유: {reason}")
                        st.markdown("---")
                    if len(excluded_articles) > 20:
                        st.info(f"⚠️ 총 {len(excluded_articles)}개 중 20개만 표시되었습니다.")
            
            # 기사 선택
            if article_options:
                st.markdown("### 기사 선택")
                selected_key = st.radio("기사 선택", list(article_options.keys()), key="live_radio_all", label_visibility="collapsed")
                selected_article = article_options[selected_key]
            else:
                if total_count > 0:
                    st.warning(f"⚠️ 검색된 {total_count}개 기사 중 관련 기사가 없습니다. 모든 기사가 키워드 필터링에 의해 제외되었습니다.")
                    st.info("💡 위의 '제외된 기사 목록' 섹션을 펼쳐서 제외된 기사들을 확인할 수 있습니다.")
                else:
                    st.info("📭 표시할 기사가 없습니다.")
                selected_article = None
            
            if selected_article:
                st.markdown("---")
                st.markdown("### 📰 선택한 기사 정보")
                
                col1, col2 = st.columns([3, 1])
                with col1:
                    st.markdown(f"**제목:** {selected_article.get('title', '')}")
                    st.markdown(f"**원문 링크:** {selected_article.get('link', '')}")
                with col2:
                    relevance = selected_article.get("relevance", {})
                    score = relevance.get("score", 0)
                    level = relevance.get("level", "언급_없음")
                    st.metric("관련도", f"{score}점", level)
                
                # 크롤링 이유 표시
                st.markdown("**크롤링 이유:**")
                reason = relevance.get("reason", "정보 없음")
                if "키워드 기반 분석" in reason:
                    st.info(f"🔍 {reason}")
                else:
                    st.info(f"🤖 {reason}")
                
                st.markdown("**원문 요약:**")
                overview = selected_article.get("article_overview", "")
                
                # 요약이 없거나 HTML 태그가 있거나 불릿 포인트 형식이 아니면 재생성
                needs_regeneration = (
                    not overview or 
                    "<b>" in overview or 
                    len(overview) < 50 or
                    ("•" not in overview and "-" not in overview and len(overview) > 200)
                )
                
                if needs_regeneration:
                    # 무한 루프 방지: 이미 시도한 경우 체크
                    article_key = f"summary_attempt_{selected_article.get('link', '')}"
                    if article_key not in st.session_state:
                        st.session_state[article_key] = "attempting"
                        
                    with st.spinner("요약 생성 중..."):
                        title = selected_article.get("title", "")
                        description = selected_article.get("description", "")
                            error_message = ""
                        if description:
                            try:
                                    overview, error_message = summarize_article_overview_live(description, title)
                                if overview and len(overview.strip()) > 0:
                                    selected_article["article_overview"] = overview
                                        st.session_state[article_key] = "success"
                                        # 성공 시 rerun하여 쿼터 현황 업데이트
                                        st.rerun()
                                else:
                                        # 실패 시 에러 메시지를 overview에 저장하여 재시도 방지
                                        if error_message:
                                            selected_article["article_overview"] = error_message
                                        else:
                                            selected_article["article_overview"] = "⚠️ 요약 생성 실패: Gemini API가 빈 응답을 반환했습니다."
                                        st.session_state[article_key] = "failed"
                                        overview = ""
                                        # 실패 시에도 쿼터 현황 업데이트를 위해 한 번만 rerun
                                        st.rerun()
                            except Exception as e:
                                    error_message = f"⚠️ 요약 생성 중 오류 발생: {str(e)[:200]}"
                                    selected_article["article_overview"] = error_message
                                    st.session_state[article_key] = "failed"
                                print(f"⚠️ 요약 생성 중 오류 발생: {e}")
                                import traceback
                                traceback.print_exc()
                                    overview = ""
                                    # 실패 시에도 쿼터 현황 업데이트를 위해 한 번만 rerun
                                    st.rerun()
                        else:
                            overview = "요약할 내용이 없습니다."
                                selected_article["article_overview"] = overview
                                error_message = ""
                                st.session_state[article_key] = "no_content"
                    else:
                        # 이미 시도했지만 실패한 경우 - 기존 overview 사용
                        overview = selected_article.get("article_overview", "")
                        if not overview or overview.startswith("⚠️"):
                            error_message = overview if overview else "⚠️ 요약 생성 실패"
                        else:
                            error_message = ""
                
                # HTML 태그 제거 후 표시
                if overview and len(overview.strip()) > 0:
                    clean_overview = remove_html_tags(overview)
                else:
                    if error_message:
                        clean_overview = error_message
                else:
                    clean_overview = "요약을 생성할 수 없습니다. (Gemini API 호출 실패 또는 쿼터 초과 가능)"
                
                # 불릿 포인트가 없고 길면 재생성
                if ("•" not in clean_overview and "-" not in clean_overview) and len(clean_overview) > 200:
                    with st.spinner("요약 재생성 중..."):
                        title = selected_article.get("title", "")
                        description = selected_article.get("description", "")
                        if description:
                            try:
                                overview = summarize_article_overview_live(description, title)
                                if overview and len(overview.strip()) > 0:
                                    clean_overview = remove_html_tags(overview)
                                    selected_article["article_overview"] = overview
                                else:
                                    clean_overview = "요약을 생성할 수 없습니다. (Gemini API 호출 실패 또는 쿼터 초과 가능)"
                            except Exception as e:
                                print(f"⚠️ 요약 재생성 중 오류 발생: {e}")
                                import traceback
                                traceback.print_exc()
                                clean_overview = "요약을 생성할 수 없습니다. (Gemini API 호출 실패 또는 쿼터 초과 가능)"
                
                # 충남콘텐츠진흥원 관련 키워드 강조
                keywords = ["충남콘텐츠진흥원", "진흥원", "충콘진", "충남콘텐츠코리아랩", "김곡미"]
                highlighted_overview = clean_overview
                for keyword in keywords:
                    if keyword in highlighted_overview:
                        highlighted_overview = highlighted_overview.replace(
                            keyword, 
                            f"<strong style='font-size: 1.1em; font-weight: bold;'>{keyword}</strong>"
                        )
                
                # 불릿 포인트 형식으로 표시 (이미 불릿이 있으면 그대로, 없으면 줄바꿈으로 구분)
                if "•" in highlighted_overview or "-" in highlighted_overview:
                    # 이미 불릿 포인트 형식인 경우
                    formatted_overview = highlighted_overview.replace("\n•", "<br>•").replace("\n-", "<br>-")
                else:
                    # 줄바꿈으로 구분
                    formatted_overview = highlighted_overview.replace("\n", "<br>")
                
                # 크롤링 이유와 같은 크기로 표시
                st.markdown(f'<div style="font-size: 0.95em; line-height: 1.8; padding: 10px 0;">{formatted_overview}</div>', unsafe_allow_html=True)
                
                # 카드뉴스 생성
                st.markdown("---")
                st.markdown("### 🎨 카드뉴스 생성")
                
                # 자동으로 카드뉴스 생성
                live_article_key = f"live_{selected_article.get('link', '')}"
                
                # 카드뉴스 문구 생성
                # 한 번 생성된 카드뉴스는 사용자가 다른 기사를 눌렀다가 돌아와도 그대로 유지해야 하므로
                # 자동으로 "기본 템플릿"이라고 판단해서 삭제하지 않는다.
                live_script_value = st.session_state.get(f"{live_article_key}_script")
                
                if live_article_key not in st.session_state or live_script_value is None:
                    # 무한 루프 방지: 이미 시도 중인지 확인
                    if f"{live_article_key}_generating" not in st.session_state:
                        st.session_state[f"{live_article_key}_generating"] = True
                        
                        with st.spinner("카드뉴스 문구를 생성하는 중... (최대 30초 소요)"):
                            title = selected_article.get("title", "")
                            description = selected_article.get("description", "")
                            
                            if not title and not description:
                                st.error("기사 제목과 내용이 없습니다.")
                                st.session_state[f"{live_article_key}_generating"] = False
                            else:
                                content = f"{title}\n\n{description}"
                                
                                # Gemini API 확인
                                if not GEMINI_API_KEYS:
                                    st.error("⚠️ Gemini API 키가 설정되지 않았습니다.\n\n.env 파일에 GEMINI_API_KEY를 추가해주세요.")
                                    # 템플릿으로 대체 생성하지 않음 (사용자 요구)
                                    st.session_state[f"{live_article_key}_script"] = ""
                                    st.session_state[f"{live_article_key}_article"] = selected_article
                                    st.session_state[f"{live_article_key}_generating"] = False
                                    st.session_state[f"{live_article_key}_error"] = True
                                else:
                                    try:
                                        # 디버깅 정보를 먼저 표시 (spinner 전에)
                                        debug_expander = st.expander("🔍 카드뉴스 생성 디버깅 정보", expanded=False)
                                        
                                        with st.spinner("카드뉴스 문구를 생성하는 중... (최대 30초 소요)"):
                                            script = summarize_news(content, title)
                                        
                                        # 디버깅 정보를 항상 화면에 표시 (spinner 밖에서)
                                        with debug_expander:
                                            st.write(f"**반환값 타입:** `{type(script)}`")
                                            st.write(f"**반환값 길이:** `{len(script) if script else 0}자`")
                                            if script:
                                                st.write(f"**반환값 앞 200자:**")
                                                st.code(script[:200] + "..." if len(script) > 200 else script, language="text")
                                            else:
                                                st.error("⚠️ script가 None입니다!")
                                        
                                        if script and len(script) > 50:
                                            formatted = format_card_script_lines(script)
                                            st.success(f"✅ 카드뉴스 문구 생성 성공! ({len(script)}자)")
                                            st.session_state[f"{live_article_key}_script"] = formatted
                                            st.session_state[f"{live_article_key}_article"] = selected_article
                                            st.session_state[f"{live_article_key}_generating"] = False
                                            # 성공 시 즉시 표시
                                            st.markdown("### 📝 생성된 카드뉴스 문구")
                                            st.text_area("카드뉴스 문구", script, height=400, key=f"live_script_area_{live_article_key}_immediate")
                                            st.rerun()
                                        else:
                                            # AI 응답이 없거나 너무 짧으면 실패 처리
                                            st.warning(f"⚠️ AI 응답(카드뉴스)이 없거나 너무 짧습니다. (길이: {len(script) if script else 0}자)")
                                            st.info(
                                                "💡 **가능한 원인:**\n"
                                                    "- Gemini API 쿼터 초과 (오늘 무료 호출 한도 20회 사용 완료)\n"
                                                    "- 쿼터는 UTC 기준 자정(한국 시간 오전 9시)에 리셋됩니다\n"
                                                    "- 쿼터 상태 확인: Google AI Studio (https://aistudio.google.com) 또는 Google Cloud Console\n"
                                                "- 터미널 로그에서 상세 에러 메시지를 확인하세요"
                                            )
                                            st.session_state[f"{live_article_key}_script"] = ""
                                            st.session_state[f"{live_article_key}_article"] = selected_article
                                            st.session_state[f"{live_article_key}_generating"] = False
                                            st.session_state[f"{live_article_key}_error"] = True
                                    except Exception as e:
                                        st.error(f"카드뉴스 생성 오류: {e}")
                                        import traceback
                                        with st.expander("🔍 상세 오류 정보", expanded=True):
                                            st.code(traceback.format_exc())
                                        # 오류 발생 시에도 템플릿 사용 없이 오류만 표시 (사용자 요구)
                                        st.error("⚠️ 카드뉴스 문구 생성에 실패했습니다. 잠시 후 다시 시도해 주세요.")
                                        st.session_state[f"{live_article_key}_script"] = ""
                                        st.session_state[f"{live_article_key}_article"] = selected_article
                                        st.session_state[f"{live_article_key}_generating"] = False
                                        st.session_state[f"{live_article_key}_error"] = True
                    else:
                        # 이미 생성 중인 경우
                        st.info("⏳ 카드뉴스 문구를 생성하는 중입니다...")
                        st.info("💡 생성이 완료되지 않았다면 페이지를 새로고침해주세요.")
                        
                        # 디버깅 정보 항상 표시
                        with st.expander("🔍 카드뉴스 생성 상태 디버깅 정보", expanded=False):
                            generating = st.session_state.get(f"{live_article_key}_generating", False)
                            has_error = st.session_state.get(f"{live_article_key}_error", False)
                            
                            if generating:
                                status_text = "생성 중"
                                status_color = "🟡"
                            elif has_error:
                                status_text = "오류 발생"
                                status_color = "🔴"
                            elif live_article_key in st.session_state and st.session_state.get(f"{live_article_key}_script"):
                                status_text = "완료"
                                status_color = "🟢"
                            else:
                                status_text = "대기 중"
                                status_color = "⚪"
                            
                            st.write(f"**생성 상태:** {status_color} `{status_text}`")
                            st.write(f"**Gemini API 키 설정 여부:** `{'✅ 설정됨' if GEMINI_API_KEYS else '❌ 설정 안 됨'}`")
                            
                            if live_article_key in st.session_state and st.session_state.get(f"{live_article_key}_script"):
                                script = st.session_state.get(f"{live_article_key}_script")
                                st.write(f"**생성된 문구 길이:** `{len(script) if script else 0}자`")
                                if script and len(script) > 50:
                                    st.write(f"**생성된 문구 앞 200자:**")
                                    st.code(script[:200] + "..." if len(script) > 200 else script, language="text")
                                elif script:
                                    st.warning(f"⚠️ 생성된 문구가 너무 짧습니다. (길이: {len(script)}자)")
                                    st.code(script, language="text")
                                else:
                                    st.error("⚠️ script가 빈 문자열입니다!")
                            else:
                                st.warning("⚠️ 아직 생성된 문구가 없습니다.")
                                if generating:
                                    st.write("**현재 상태:** 생성 중...")
                                elif has_error:
                                    st.write("**현재 상태:** 오류 발생 - 기본 템플릿 생성도 실패했습니다.")
                                else:
                                    st.write("**가능한 원인:**")
                                    st.write("- Gemini API 호출 중...")
                                    st.write("- API 응답 대기 중...")
                                    st.write("- 오류 발생 (상세 정보는 아래 확인)")
                
                # 카드뉴스 문구 표시
                if live_article_key in st.session_state and st.session_state.get(f"{live_article_key}_script"):
                    card_script = st.session_state[f"{live_article_key}_script"]
                    
                    if card_script and len(card_script) > 50:
                        st.markdown("### 📝 생성된 카드뉴스 문구")
                        st.text_area("카드뉴스 문구", card_script, height=400, key=f"live_script_area_{live_article_key}")
                        
                        # 👉 Bing / 나노바나나 / ChatGPT 무료 이미지용 프롬프트
                        try:
                            cards_for_image = parse_card_script(card_script)
                        except Exception as e:
                            cards_for_image = []
                            st.error(f"카드뉴스 스크립트 파싱 중 오류가 발생했습니다: {e}")
                        
                        if cards_for_image:
                            with st.expander("🖼 Bing / 나노바나나용 이미지 프롬프트", expanded=False):
                                st.markdown(
                                    "복사해서 **Bing Copilot(이미지), 나노바나나, ChatGPT 무료 이미지 생성** 등에 붙여넣어 사용하세요."
                                )
                                for idx, card_item in enumerate(cards_for_image, start=1):
                                    prompt = build_card_image_prompt(card_item)
                                    st.text_area(
                                        label=f"카드 {idx} 이미지 프롬프트",
                                        value=prompt,
                                        height=260,
                                        key=f"live_{live_article_key}_image_prompt_{idx}",
                                    )
                                
                                # 👉 Iconify 아이콘 추천 (벡터 아이콘)
                                st.markdown("### 🎯 카드별 추천 아이콘 (Iconify)")
                                st.markdown(
                                    "- 아래 아이콘 이름을 클릭하면 새 탭에서 SVG가 열립니다.\n"
                                    "- SVG를 저장해서 Canva, 파워포인트 등에 바로 사용할 수 있습니다."
                                )
                                for idx, card_item in enumerate(cards_for_image, start=1):
                                    image_key = card_item.get("image_key") or card_item.get("head", "")
                                    icon_query = (image_key or "").split("|")[0].strip()
                                    icons = search_iconify_icons(icon_query, limit=3)
                                    
                                    if not icons:
                                        continue

                                    st.markdown(f"**카드 {idx}용 아이콘 추천 (검색어: `{icon_query}`)**")
                                    for icon_name in icons:
                                        svg_url = f"https://api.iconify.design/{icon_name}.svg"
                                        st.markdown(
                                            f"- `{icon_name}` → [SVG 열기/다운로드]({svg_url})"
                                        )
                        
                        # 사용자가 마음에 들지 않을 때, 새로운 버전 재생성 버튼
                        if st.button("🔁 다른 버전으로 재생성", key=f"live_regenerate_{live_article_key}"):
                            st.session_state[f"{live_article_key}_script"] = ""
                            st.session_state[f"{live_article_key}_generating"] = False
                            st.session_state[f"{live_article_key}_error"] = False
                            st.rerun()
                        
                        # 이미지 생성 기능 (벡터 이미지 다운로드 + 프롬프트 제공)
                        if card_script and len(card_script) > 50:
                cards = parse_card_script(card_script)
                if cards:
                                st.markdown("### 🎨 카드뉴스 이미지 자료 준비")
                                
                                # 이미지 생성 버튼
                                live_image_button_key = f"{live_article_key}_generate_images"
                                if live_article_key not in st.session_state or st.session_state.get(f"{live_article_key}_image_resources") is None:
                                    if st.button("🖼️ 카드뉴스 이미지 자료 준비", key=live_image_button_key, use_container_width=True):
                                        with st.spinner("벡터 이미지 검색 및 다운로드 중..."):
                                            all_downloaded_images = []
                                            image_resources = {}
                                            
                            for i, card in enumerate(cards, 1):
                                                card_num = f"{i:02d}"
                                                image_key = card.get("image_key", "") or card.get("head", "")
                                                icon_query = image_key.split("|")[0].strip() if image_key else ""
                                                
                                                card_resources = {
                                                    "card_num": i,
                                                    "card": card,
                                                    "iconify_icons": [],
                                                    "material_icons": [],
                                                    "prompt": build_card_image_prompt(card)
                                                }
                                                
                                                # Iconify 아이콘 검색 및 다운로드
                                                if icon_query:
                                                    iconify_results = search_iconify_icons(icon_query, limit=3)
                                                    for icon_name in iconify_results:
                                                        svg_url = f"https://api.iconify.design/{icon_name}.svg"
                                                        svg_content = download_svg(svg_url, f"card_{card_num}_iconify_{icon_name.replace(':', '_')}.svg")
                                                        if svg_content:
                                                            all_downloaded_images.append({
                                                                "filename": f"card_{card_num}_iconify_{icon_name.replace(':', '_')}.svg",
                                                                "content": svg_content,
                                                                "type": "iconify",
                                                                "card_num": i
                                                            })
                                                            card_resources["iconify_icons"].append({
                                                                "name": icon_name,
                                                                "url": svg_url,
                                                                "filename": f"card_{card_num}_iconify_{icon_name.replace(':', '_')}.svg"
                                                            })
                                                
                                                # Material Icons 검색 및 다운로드
                                                if icon_query:
                                                    material_results = search_material_icons(icon_query, limit=3)
                                                    for mat_icon in material_results:
                                                        svg_content = download_svg(mat_icon["svg_url"], f"card_{card_num}_material_{mat_icon['name']}.svg")
                                                        if svg_content:
                                                            all_downloaded_images.append({
                                                                "filename": f"card_{card_num}_material_{mat_icon['name']}.svg",
                                                                "content": svg_content,
                                                                "type": "material-icons",
                                                                "card_num": i
                                                            })
                                                            card_resources["material_icons"].append({
                                                                "name": mat_icon["name"],
                                                                "url": mat_icon["svg_url"],
                                                                "filename": f"card_{card_num}_material_{mat_icon['name']}.svg"
                                                            })
                                                
                                                image_resources[f"card_{i}"] = card_resources
                                            
                                            # ZIP 파일 생성
                                            zip_data = None
                                            if all_downloaded_images:
                                                zip_data = create_images_zip(all_downloaded_images, f"cardnews_images_{live_article_key}.zip")
                                            
                                            st.session_state[f"{live_article_key}_image_resources"] = image_resources
                                            st.session_state[f"{live_article_key}_downloaded_images"] = all_downloaded_images
                                            st.session_state[f"{live_article_key}_images_zip"] = zip_data
                                            st.rerun()
                                    else:
                                        st.info("💡 위의 '카드뉴스 이미지 자료 준비' 버튼을 눌러 벡터 이미지와 프롬프트를 준비하세요.")
                                   
                                # 이미지 자료 표시
                                if live_article_key in st.session_state and st.session_state.get(f"{live_article_key}_image_resources"):
                                    image_resources = st.session_state[f"{live_article_key}_image_resources"]
                                    downloaded_images = st.session_state.get(f"{live_article_key}_downloaded_images", [])
                                    
                                    st.success(f"✅ {len(cards)}장의 카드뉴스 이미지 자료가 준비되었습니다!")
                                    
                                    # ZIP 다운로드 버튼
                                    if st.session_state.get(f"{live_article_key}_images_zip"):
                            st.download_button(
                                            "📦 모든 벡터 이미지 ZIP 다운로드",
                                            st.session_state[f"{live_article_key}_images_zip"],
                                            f"cardnews_images_{live_article_key}.zip",
                                            mime="application/zip",
                                            key=f"live_zip_download_{live_article_key}",
                                            use_container_width=True
                                        )
                                    
                                    # 각 카드별 자료 표시
                                    for card_key in sorted(image_resources.keys()):
                                        card_res = image_resources[card_key]
                                        card_num = card_res["card_num"]
                                        card = card_res["card"]
                                        
                                        with st.expander(f"📋 카드 {card_num}: {card.get('head', '')[:30]}...", expanded=(card_num == 1)):
                                            # 프롬프트 표시
                                            st.markdown("#### 🎨 이미지 생성 프롬프트")
                                            st.text_area(
                                                f"카드 {card_num} 프롬프트",
                                                card_res["prompt"],
                                                height=150,
                                                key=f"live_prompt_{card_num}_{live_article_key}",
                                                label_visibility="collapsed"
                                            )
                                            
                                            # Iconify 아이콘
                                            if card_res["iconify_icons"]:
                                                st.markdown("#### 🎯 Iconify 벡터 아이콘")
                                                cols = st.columns(min(3, len(card_res["iconify_icons"])))
                                                for idx, icon in enumerate(card_res["iconify_icons"]):
                                                    with cols[idx]:
                                                        st.markdown(f"**{icon['name']}**")
                                                        st.markdown(f"[SVG 다운로드]({icon['url']})")
                                            
                                            # Material Icons
                                            if card_res["material_icons"]:
                                                st.markdown("#### 🎯 Material Icons")
                                                cols = st.columns(min(3, len(card_res["material_icons"])))
                                                for idx, icon in enumerate(card_res["material_icons"]):
                                                    with cols[idx]:
                                                        st.markdown(f"**{icon['name']}**")
                                                        st.markdown(f"[SVG 다운로드]({icon['url']})")
                                    
                                    # Canva 작업 가이드
                                    st.markdown("---")
                                    st.markdown("### 📐 Canva 작업 가이드")
                                    with st.expander("💡 Canva에서 카드뉴스 만들기 가이드", expanded=False):
                                        st.markdown("""
                                        #### 1단계: 템플릿 준비
                                        - Canva에서 **1080x1080** 정사각형 템플릿 생성
                                        - 또는 "Instagram Post" 템플릿 사용
                                        
                                        #### 2단계: 배경 설정
                                        - 카드 타입에 따라 배경색 선택:
                                          - **Cover 카드**: 진한 파란색/보라색 계열
                                          - **Program/Impact/Result 카드**: 밝은 회색/흰색 계열
                                          - **Closing 카드**: 연한 파란색/초록색 계열
                                        
                                        #### 3단계: 텍스트 배치
                                        - **HEAD 텍스트**: 상단 중앙, 큰 글씨 (48pt), 볼드
                                        - **BODY 텍스트**: HEAD 아래, 중간 글씨 (32pt), 일반체
                                        - 텍스트 색상은 배경과 대비되게 선택
                                        
                                        #### 4단계: 벡터 이미지 삽입
                                        - 위에서 다운로드한 SVG 파일을 Canva에 업로드
                                        - 적절한 크기로 조정 (카드의 20-30% 정도)
                                        - 텍스트와 겹치지 않게 배치
                                        
                                        #### 5단계: 로고 추가
                                        - 충남콘텐츠진흥원 로고를 좌측 상단에 배치
                                        - 크기: 약 200x60px
                                        
                                        #### 6단계: 카드 번호 (Cover 제외)
                                        - 원형 배경에 카드 번호 표시 (01, 02, ...)
                                        - 좌측 상단, 로고 아래 배치
                                        
                                        #### 팁
                                        - 모든 카드의 폰트와 스타일을 통일하세요
                                        - 여백을 충분히 두어 가독성을 높이세요
                                        - 벡터 이미지는 크기를 조정해도 깨지지 않으니 자유롭게 사용하세요
                                        """)
                    else:
                        st.warning("⚠️ 카드뉴스 문구가 생성되지 않았습니다. 다시 시도해주세요.")
                        if card_script:
                            st.write(f"생성된 문구 길이: {len(card_script)}자 (최소 50자 필요)")
                            st.code(card_script, language="text")
                elif st.session_state.get(f"{live_article_key}_generating", False):
                    st.info("⏳ 카드뉴스 문구를 생성하는 중입니다...")

with tab_history:
    st.markdown("### 📊 기록 보기")
    
    history = history_manager.load_history()
    
    st.markdown("#### 크롤링 기록")
    crawling_records = history.get("crawling", [])
    if crawling_records:
        for record in crawling_records[-10:]:
            st.markdown(f"**{record.get('date', '')}** - {record.get('query', '')} - {record.get('total_articles', 0)}개 기사")
    else:
        st.info("크롤링 기록이 없습니다.")
    
    st.markdown("#### 배포 기록")
    deployment_records = history.get("deployment", [])
    if deployment_records:
        for record in deployment_records[-10:]:
            st.markdown(f"**{record.get('date', '')}** - {record.get('platform', '')} - {record.get('article_title', '')}")
    else:
        st.info("배포 기록이 없습니다.")

