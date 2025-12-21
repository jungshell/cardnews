"""
슬랙 Slash Command `/cardnews`용 간단한 봇 서버.

기능:
- `/cardnews N` 을 입력하면
  - `data/daily_recommendations.json` 에서 관련도 순으로 정렬된 상위 기사들 중 N번째 기사를 찾아
  - Gemini API로 카드뉴스용 문구(8장)를 생성하고
  - 슬랙 응답으로 제목/링크/카드뉴스 문구를 돌려준다.

주의:
- 이 파일은 Flask 기반의 HTTP 서버입니다.
- 실제로 Slack Slash Command 와 연동하려면:
  1) Slack App 생성 → Slash Command `/cardnews` 등록
  2) Request URL 을 이 서버가 열려 있는 공개 주소로 설정 (예: ngrok, Cloud Run 등)
  3) 이 스크립트를 `python slack_cardnews_bot.py` 로 실행해 둬야 합니다.
"""

import os
import json
import re
from typing import Dict, Any, List

from dotenv import load_dotenv
from flask import Flask, request, jsonify
import google.generativeai as genai

BASE_DIR = os.path.dirname(__file__)
env_path = os.path.join(BASE_DIR, ".env")
load_dotenv(env_path)

DAILY_REC_PATH = os.path.join(BASE_DIR, "data", "daily_recommendations.json")

GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "").strip()
GEMINI_API_KEY_2 = os.getenv("GEMINI_API_KEY_2", "").strip()
GEMINI_API_KEY_3 = os.getenv("GEMINI_API_KEY_3", "").strip()
GEMINI_API_KEY_4 = os.getenv("GEMINI_API_KEY_4", "").strip()

# 여러 개의 Gemini 키를 리스트로 관리 (비어있는 값은 제외)
GEMINI_API_KEYS: List[str] = [
    key for key in [
        GEMINI_API_KEY,
        GEMINI_API_KEY_2,
        GEMINI_API_KEY_3,
        GEMINI_API_KEY_4,
    ] if key
]

CURRENT_GEMINI_KEY_INDEX: int = 0

if not GEMINI_API_KEYS:
    print("⚠️ [slack_cardnews_bot] GEMINI_API_KEY(들)가 설정되지 않았습니다.")
else:
    try:
        genai.configure(api_key=GEMINI_API_KEYS[0])
        print(f"✅ [slack_cardnews_bot] Gemini API 키 {len(GEMINI_API_KEYS)}개가 로드되었습니다. (첫 번째 키로 초기화)")
    except Exception as e:
        print(f"Gemini 구성 오류(slack_cardnews_bot): {e}")


def remove_html_tags(text: str) -> str:
    if not text:
        return ""
    text = re.sub(r"<[^>]+>", "", text)
    text = re.sub(r"&[a-z]+;", "", text)
    text = re.sub(r"\s+", " ", text)
    return text.strip()


def load_recommendations() -> Dict[str, Any] | None:
    if not os.path.exists(DAILY_REC_PATH):
        return None
    try:
        with open(DAILY_REC_PATH, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception as e:
        print(f"추천 기사 파일 로드 오류: {e}")
        return None


def format_card_script_lines(script: str) -> str:
    """한 줄로 붙어 온 카드뉴스 스크립트를 카드별로 줄바꿈."""
    if not script:
        return ""
    if "\n" in script:
        return script
    parts = re.split(r"(?=\d+\.\s*TYPE=)", script.strip())
    parts = [p.strip() for p in parts if p.strip()]
    return "\n".join(parts)


def generate_cardnews_with_gemini(news_content: str, news_title: str = "") -> str | None:
    """Gemini API를 사용해 카드뉴스용 문구 생성 (여러 키 순환 지원)."""
    if not GEMINI_API_KEYS:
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
- 전문 용어는 일반인도 이해하게 쉽게 풀어 설명해
- 숫자·예산 같은 건 최소화하고, 성과의 의미·재미·영향력을 강조해
- 같은 내용 중복 금지, 각 카드는 서로 다른 포인트 담아
- HEAD와 BODY 모두 완전한 문장으로, "..." 줄임표 절대 금지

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
8. TYPE=closing | HEAD=문구 | BODY=더 자세한 내용은 충남콘텐츠진흥원 홈페이지(www.ccon.kr) 봐! | IMAGE_KEY=website homepage visit

위 형식에 맞게 8줄만 정확히 출력해."""
    
    # 여러 키를 순차적으로 시도 (429 쿼터 초과 시 다음 키로 교체)
    global CURRENT_GEMINI_KEY_INDEX
    key_count = len(GEMINI_API_KEYS)
    
    for attempt in range(key_count):
        try:
            current_key = GEMINI_API_KEYS[CURRENT_GEMINI_KEY_INDEX]
            genai.configure(api_key=current_key)
            
            model = genai.GenerativeModel("models/gemini-flash-latest")
            resp = model.generate_content(
                prompt,
                generation_config={"max_output_tokens": 2000, "temperature": 0.7},
            )
            content = (resp.text or "").strip()
            if not content:
                return None
            return format_card_script_lines(remove_html_tags(content))
        except Exception as e:
            error_str = str(e)
            # 429 쿼터 초과 에러를 명확히 감지
            if "429" in error_str or "quota" in error_str.lower() or "ResourceExhausted" in error_str:
                print(f"⚠️ Gemini 카드뉴스 API 쿼터 초과 (키 {CURRENT_GEMINI_KEY_INDEX + 1}/{key_count})")
                print("💡 다음 Gemini 키로 자동 전환합니다.")
                # 다음 키로 이동
                CURRENT_GEMINI_KEY_INDEX = (CURRENT_GEMINI_KEY_INDEX + 1) % key_count
                continue
            else:
                print(f"Gemini 카드뉴스 API 오류(slack_cardnews_bot): {e}")
                return None
    
    print("⚠️ 사용 가능한 Gemini 카드뉴스 API 키가 없습니다. (모든 키 쿼터 초과)")
    return None


def pick_article_by_index(data: Dict[str, Any], idx: int) -> Dict[str, Any] | None:
    """daily_recommendations.json에서 관련도 순으로 정렬된 idx번째(1-base) 기사 선택."""
    items: List[Dict[str, Any]] = data.get("items", [])
    if not items:
        return None

    # app.py와 동일하게: relevance_score > 0 만, 점수순 정렬
    filtered = [a for a in items if a.get("relevance_score", 0) > 0]
    filtered.sort(key=lambda x: x.get("relevance_score", 0), reverse=True)

    if idx < 1 or idx > len(filtered):
        return None
    return filtered[idx - 1]


def generate_cardnews_response(article_idx: int, user_name: str = "") -> Dict[str, Any]:
    """기사 번호로 카드뉴스 문구 생성하고 응답 메시지 반환."""
    try:
        data = load_recommendations()
        if not data:
            return {
                "response_type": "ephemeral",
                "text": "⚠️ 추천 기사 데이터가 없습니다. 먼저 오늘 아침 크롤링이 정상적으로 완료되었는지 확인해주세요.",
            }

        article = pick_article_by_index(data, article_idx)
        if not article:
            return {
                "response_type": "ephemeral",
                "text": f"⚠️ {article_idx}번 기사를 찾을 수 없습니다. 범위를 확인해주세요.",
            }

        title = article.get("title", "")
        link = article.get("link", "")
        description = article.get("description", "")
        overview = article.get("article_overview", "") or "(요약 없음)"

        full_content = f"{title}\n\n{description}"
        script = generate_cardnews_with_gemini(full_content, title)

        if not script:
            script_text = "_⚠️ 카드뉴스 문구 생성에 실패했습니다. 나중에 다시 시도해주세요._"
        else:
            script_text = f"```text\n{script}\n```"

        msg = (
            f"*[카드뉴스 문구 생성 완료]*\n"
            f"*기사 번호:* {article_idx}\n"
            f"*제목:* {title}\n"
            f"*링크:* {link}\n\n"
            f"*원문 요약:*\n{overview}\n\n"
            f"*카드뉴스용 문구 (초안):*\n{script_text}"
        )

        return {"response_type": "in_channel", "text": msg}
    except Exception as e:
        print(f"카드뉴스 생성 오류: {e}")
        return {
            "response_type": "ephemeral",
            "text": f"⚠️ 오류가 발생했습니다: {str(e)}",
        }


app = Flask(__name__)


@app.route("/slack/cardnews", methods=["POST"])
def slack_cardnews():
    """
    Slash Command 엔드포인트.
    - 사용 예: /cardnews 3
    """
    try:
        text = (request.form.get("text") or "").strip()
        user_name = request.form.get("user_name", "")

        if not text:
            return jsonify(
                {
                    "response_type": "ephemeral",
                    "text": "사용법: `/cardnews 기사번호`\n예: `/cardnews 1`",
                }
            )

        try:
            idx = int(text.split()[0])
        except ValueError:
            return jsonify(
                {
                    "response_type": "ephemeral",
                    "text": "기사 번호는 숫자로 입력해주세요. 예: `/cardnews 1`",
                }
            )

        response = generate_cardnews_response(idx, user_name)
        return jsonify(response)
    except Exception as e:
        print(f"Slash Command 오류: {e}")
        return jsonify(
            {
                "response_type": "ephemeral",
                "text": f"⚠️ 오류가 발생했습니다: {str(e)}",
            }
        )


@app.route("/slack/interactive", methods=["POST"])
def slack_interactive():
    """
    Interactive Components (버튼 클릭) 엔드포인트.
    """
    try:
        payload = request.form.get("payload")
        if not payload:
            return jsonify({"text": "⚠️ 잘못된 요청입니다."}), 400

        import json as json_lib
        data = json_lib.loads(payload)

        # 버튼 클릭 이벤트 처리
        if data.get("type") == "block_actions":
            actions = data.get("actions", [])
            if not actions:
                return jsonify({"text": "⚠️ 액션을 찾을 수 없습니다."}), 400

            action = actions[0]
            action_id = action.get("action_id", "")

            # "📝 N번 문구 생성" 버튼 클릭
            if action_id.startswith("generate_cardnews_"):
                article_idx = int(action_id.replace("generate_cardnews_", ""))
                user_name = data.get("user", {}).get("name", "")

                # 카드뉴스 문구 생성
                response = generate_cardnews_response(article_idx, user_name)

                # 슬랙에 응답 (스레드로 답글)
                return jsonify(response)

        return jsonify({"text": "처리 완료"}), 200
    except Exception as e:
        print(f"Interactive Components 오류: {e}")
        return jsonify({"text": f"⚠️ 오류가 발생했습니다: {str(e)}"}), 500


if __name__ == "__main__":
    port = int(os.getenv("PORT", "8000"))
    app.run(host="0.0.0.0", port=port)


