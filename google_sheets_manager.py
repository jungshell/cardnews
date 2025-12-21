"""
Google Sheets 연동 모듈 (선택사항)
기록을 Google Sheets에 저장합니다.
"""

import os
import json
from typing import Dict, Optional
import gspread
from google.oauth2.service_account import Credentials

BASE_DIR = os.path.dirname(__file__)


def get_sheets_client():
    """Google Sheets 클라이언트를 반환합니다."""
    credentials_json = os.getenv("GOOGLE_SHEETS_CREDENTIALS_JSON", "")
    spreadsheet_id = os.getenv("GOOGLE_SHEETS_SPREADSHEET_ID", "")
    
    if not credentials_json or not spreadsheet_id:
        return None, None
    
    try:
        creds_dict = json.loads(credentials_json)
        creds = Credentials.from_service_account_info(
            creds_dict,
            scopes=[
                "https://www.googleapis.com/auth/spreadsheets",
                "https://www.googleapis.com/auth/drive",
            ],
        )
        client = gspread.authorize(creds)
        spreadsheet = client.open_by_key(spreadsheet_id)
        return client, spreadsheet
    except Exception:
        return None, None


def save_to_sheets(record_type: str, data: Dict):
    """기록을 Google Sheets에 저장합니다."""
    client, spreadsheet = get_sheets_client()
    if not client or not spreadsheet:
        return False
    
    try:
        if record_type == "crawling":
            worksheet = spreadsheet.worksheet("크롤링 기록")
        elif record_type == "deployment":
            worksheet = spreadsheet.worksheet("배포 기록")
        else:
            return False
        
        row = [
            data.get("date", ""),
            data.get("query", "") or data.get("platform", ""),
            data.get("total_articles", "") or data.get("article_title", ""),
        ]
        worksheet.append_row(row)
        return True
    except Exception:
        return False


