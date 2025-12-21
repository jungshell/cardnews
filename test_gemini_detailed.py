"""
Gemini API 상세 디버깅 스크립트
"""

import os
from dotenv import load_dotenv
import google.generativeai as genai

# .env 파일 로드
BASE_DIR = os.path.dirname(__file__)
env_path = os.path.join(BASE_DIR, ".env")
load_dotenv(env_path, override=True)

GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "").strip()

print("=" * 70)
print("Gemini API 상세 디버깅")
print("=" * 70)
print()

# API 키 확인
print("1. API 키 정보")
print(f"   키 길이: {len(GEMINI_API_KEY)}")
print(f"   키 앞부분: {GEMINI_API_KEY[:15]}...")
print(f"   키 형식 확인: {'AIza' in GEMINI_API_KEY[:4]}")
print()

# Gemini API 설정
if GEMINI_API_KEY:
    try:
        genai.configure(api_key=GEMINI_API_KEY)
        print("2. genai.configure() 성공")
    except Exception as e:
        print(f"2. genai.configure() 실패: {e}")
        exit(1)
else:
    print("2. API 키가 없습니다.")
    exit(1)

print()

# 사용 가능한 모델 목록 가져오기 시도
print("3. 사용 가능한 모델 목록 조회 시도")
try:
    # 최신 API에서는 list_models()를 사용할 수 있습니다
    models = genai.list_models()
    print("   ✅ 모델 목록 조회 성공!")
    print("   사용 가능한 모델:")
    for model in models:
        if 'generateContent' in model.supported_generation_methods:
            print(f"      - {model.name}")
except Exception as e:
    print(f"   ⚠️ 모델 목록 조회 실패: {e}")
    print("   직접 모델 테스트를 진행합니다.")

print()

# 사용 가능한 모델로 테스트
print("4. 사용 가능한 모델로 테스트")
# 우선순위가 높은 모델들
test_models = [
    "models/gemini-2.5-flash",
    "models/gemini-2.5-pro",
    "models/gemini-2.0-flash",
    "models/gemini-flash-latest",
    "models/gemini-pro-latest",
    "models/gemini-1.5-flash",
    "models/gemini-1.5-pro",
    "models/gemini-pro",
]

success_models = []
for model_name in test_models:
    try:
        print(f"   테스트: {model_name}")
        model = genai.GenerativeModel(model_name)
        response = model.generate_content(
            "안녕",
            generation_config={"max_output_tokens": 5}
        )
        if response and hasattr(response, 'text'):
            print(f"   ✅ {model_name} 성공!")
            print(f"      응답: {response.text}")
            success_models.append(model_name)
        else:
            print(f"   ⚠️ {model_name} 응답 없음")
    except Exception as e:
        error_msg = str(e)
        if "404" in error_msg:
            print(f"   ❌ {model_name}: 모델을 찾을 수 없음 (404)")
        elif "403" in error_msg or "PERMISSION_DENIED" in error_msg:
            print(f"   ❌ {model_name}: 권한 없음 (403)")
            print(f"      → API 키에 해당 모델 접근 권한이 없을 수 있습니다.")
        elif "401" in error_msg or "UNAUTHENTICATED" in error_msg:
            print(f"   ❌ {model_name}: 인증 실패 (401)")
            print(f"      → API 키가 유효하지 않을 수 있습니다.")
        elif "429" in error_msg or "RESOURCE_EXHAUSTED" in error_msg:
            print(f"   ❌ {model_name}: 사용량 제한 초과 (429)")
        else:
            print(f"   ❌ {model_name}: {error_msg[:80]}")

print()
print("=" * 70)
if success_models:
    print(f"✅ 성공한 모델: {', '.join(success_models)}")
    print()
    print("💡 app.py의 get_gemini_model() 함수에서 다음 모델을 사용하세요:")
    for model in success_models:
        print(f"   - {model}")
else:
    print("❌ 모든 모델 테스트 실패")
    print()
    print("가능한 원인:")
    print("1. API 키가 유효하지 않음")
    print("   → Google AI Studio (https://makersuite.google.com/app/apikey)에서 새 API 키 발급")
    print()
    print("2. API 키에 모델 접근 권한이 없음")
    print("   → Google Cloud Console에서 Gemini API 활성화 확인")
    print()
    print("3. API 키가 다른 프로젝트에 속해있음")
    print("   → 올바른 Google Cloud 프로젝트의 API 키인지 확인")
    print()
    print("4. API 사용량 제한 초과")
    print("   → Google Cloud Console에서 할당량 확인")
    print()
    print("5. 네트워크 문제")
    print("   → 인터넷 연결 확인")
print("=" * 70)

