"""
기록 관리 모듈
크롤링 및 배포 기록을 JSON 파일로 관리합니다.
"""

import os
import json
from datetime import datetime
from typing import Dict, List, Optional

BASE_DIR = os.path.dirname(__file__)
HISTORY_PATH = os.path.join(BASE_DIR, "data", "history.json")


def ensure_history_file():
    """기록 파일이 없으면 생성합니다."""
    os.makedirs(os.path.dirname(HISTORY_PATH), exist_ok=True)
    if not os.path.exists(HISTORY_PATH):
        with open(HISTORY_PATH, "w", encoding="utf-8") as f:
            json.dump({"crawling": [], "deployment": []}, f, ensure_ascii=False, indent=2)


def load_history() -> Dict:
    """기록을 로드합니다."""
    ensure_history_file()
    try:
        with open(HISTORY_PATH, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return {"crawling": [], "deployment": []}


def save_history(history: Dict):
    """기록을 저장합니다."""
    ensure_history_file()
    with open(HISTORY_PATH, "w", encoding="utf-8") as f:
        json.dump(history, f, ensure_ascii=False, indent=2)


def add_crawling_record(query: str, total_articles: int, date: Optional[str] = None):
    """크롤링 기록을 추가합니다."""
    history = load_history()
    if date is None:
        date = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    
    record = {
        "date": date,
        "query": query,
        "total_articles": total_articles,
    }
    
    history["crawling"].append(record)
    save_history(history)


def add_deployment_record(platform: str, article_title: str, date: Optional[str] = None):
    """배포 기록을 추가합니다."""
    history = load_history()
    if date is None:
        date = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    
    record = {
        "date": date,
        "platform": platform,
        "article_title": article_title,
    }
    
    history["deployment"].append(record)
    save_history(history)


