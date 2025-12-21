"""
Gemini API 테스트 스크립트
.env 파일의 API 키가 제대로 작동하는지 확인합니다.
"""

import os
from dotenv import load_dotenv
import google.generativeai as genai

# .env 파일 로드
BASE_DIR = os.path.dirname(__file__)
env_path = os.path.join(BASE_DIR, ".env")
load_dotenv(env_path, override=True)

GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "").strip()

print("=" * 60)
print("Gemini API 디버깅 테스트")
print("=" * 60)
print()

# 1. .env 파일 존재 확인
print("1. .env 파일 확인")
print(f"   .env 파일 경로: {env_path}")
print(f"   파일 존재 여부: {os.path.exists(env_path)}")
print()

# 2. API 키 로드 확인
print("2. API 키 로드 확인")
print(f"   GEMINI_API_KEY 값: {repr(GEMINI_API_KEY)}")
print(f"   API 키 길이: {len(GEMINI_API_KEY)}")
if GEMINI_API_KEY:
    print(f"   API 키 앞 10자: {GEMINI_API_KEY[:10]}...")
    print(f"   API 키 뒤 10자: ...{GEMINI_API_KEY[-10:]}")
else:
    print("   ⚠️ API 키가 비어있습니다!")
print()

# 3. .env 파일 내용 직접 읽기
print("3. .env 파일 직접 읽기")
try:
    with open(env_path, "r", encoding="utf-8") as f:
        lines = f.readlines()
        gemini_line = None
        for line in lines:
            if "GEMINI_API_KEY" in line:
                gemini_line = line.strip()
                break
        
        if gemini_line:
            print(f"   .env 파일에서 찾은 줄: {gemini_line[:50]}...")
            # 따옴표 확인
            if gemini_line.startswith("GEMINI_API_KEY='") or gemini_line.startswith('GEMINI_API_KEY="'):
                print("   ⚠️ 따옴표가 포함되어 있습니다! 따옴표 없이 작성해야 합니다.")
            if "=" in gemini_line:
                parts = gemini_line.split("=", 1)
                if len(parts) == 2:
                    key_value = parts[1].strip().strip("'\"")
                    print(f"   추출된 키 값 길이: {len(key_value)}")
        else:
            print("   ⚠️ GEMINI_API_KEY를 찾을 수 없습니다!")
except Exception as e:
    print(f"   ❌ .env 파일 읽기 오류: {e}")
print()

# 4. Gemini API 설정 시도
print("4. Gemini API 설정 시도")
if not GEMINI_API_KEY:
    print("   ❌ API 키가 없어 설정할 수 없습니다.")
else:
    try:
        genai.configure(api_key=GEMINI_API_KEY)
        print("   ✅ genai.configure() 성공")
    except Exception as e:
        print(f"   ❌ genai.configure() 실패: {e}")
        print(f"   오류 타입: {type(e).__name__}")
print()

# 5. 모델 테스트
print("5. 모델 테스트")
model_names = [
    "gemini-1.5-flash-latest",
    "gemini-1.5-pro-latest",
    "gemini-1.5-flash",
    "gemini-1.5-pro",
    "gemini-pro",
    "gemini-1.0-pro",
]

success_model = None
for model_name in model_names:
    print(f"   시도 중: {model_name}")
    try:
        model = genai.GenerativeModel(model_name)
        response = model.generate_content(
            "안녕하세요",
            generation_config={"max_output_tokens": 10}
        )
        if response and hasattr(response, 'text'):
            print(f"   ✅ {model_name} 성공!")
            print(f"   응답: {response.text}")
            success_model = model_name
            break
        else:
            print(f"   ⚠️ {model_name} 응답 없음")
    except Exception as e:
        print(f"   ❌ {model_name} 실패: {str(e)[:100]}")
        print(f"      오류 타입: {type(e).__name__}")

print()
print("=" * 60)
if success_model:
    print(f"✅ 성공! 사용 가능한 모델: {success_model}")
else:
    print("❌ 모든 모델 테스트 실패")
    print()
    print("문제 해결 방법:")
    print("1. .env 파일에서 GEMINI_API_KEY 값 확인")
    print("2. 따옴표 없이 작성: GEMINI_API_KEY=your_key_here")
    print("3. API 키 앞뒤 공백 제거")
    print("4. Google AI Studio에서 API 키 유효성 확인")
    print("5. API 사용량 제한 확인")
print("=" * 60)

