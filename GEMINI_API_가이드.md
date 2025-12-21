# Gemini API 디버깅 가이드

## 🔍 문제 진단 방법

### 1. 테스트 스크립트 실행

터미널에서 다음 명령어를 실행하세요:

```bash
cd "/Volumes/Samsung USB/cardnews_2"
source venv/bin/activate
python test_gemini_detailed.py
```

이 스크립트는 다음을 확인합니다:
- ✅ .env 파일 존재 여부
- ✅ API 키 로드 여부
- ✅ API 키 형식 (길이, 앞부분 확인)
- ✅ genai.configure() 성공 여부
- ✅ 사용 가능한 모델 목록
- ✅ 각 모델 테스트 결과

### 2. Streamlit 앱에서 확인

앱을 실행하면 "🔍 Gemini API 디버깅 정보" 섹션이 표시됩니다. 이 섹션에서:
- API 키 길이
- API 키 앞부분
- 시도한 모델 목록
- 발생한 오류 메시지

를 확인할 수 있습니다.

## 🛠️ 일반적인 문제 해결

### 문제 1: API 키가 로드되지 않음

**증상:**
- "Gemini API 키가 설정되지 않았습니다" 메시지

**해결 방법:**
1. `.env` 파일이 프로젝트 루트에 있는지 확인
2. `.env` 파일 내용 확인:
   ```
   GEMINI_API_KEY=your_api_key_here
   ```
   ⚠️ **중요:** 따옴표 없이 작성해야 합니다!
   - ❌ 잘못된 예: `GEMINI_API_KEY='AIza...'`
   - ✅ 올바른 예: `GEMINI_API_KEY=AIza...`

3. 서버 재시작 (`.env` 파일 변경 후 필수)

### 문제 2: 모델을 찾을 수 없음 (404 오류)

**증상:**
- "404 models/gemini-xxx is not found" 오류

**원인:**
- 사용 중인 모델 이름이 더 이상 지원되지 않음
- 최신 모델 이름으로 변경 필요

**해결 방법:**
1. `test_gemini_detailed.py` 실행하여 사용 가능한 모델 확인
2. `app.py`의 `get_gemini_model()` 함수에서 모델 이름 업데이트

**현재 사용 가능한 모델:**
- `gemini-2.5-flash` (권장)
- `gemini-2.5-pro`
- `gemini-2.0-flash`
- `gemini-flash-latest`
- `gemini-pro-latest`

### 문제 3: 권한 없음 (403 오류)

**증상:**
- "403 PERMISSION_DENIED" 오류

**해결 방법:**
1. Google Cloud Console 접속
2. Gemini API 활성화 확인
3. API 키에 올바른 권한이 있는지 확인
4. 새 API 키 발급 시도

### 문제 4: 인증 실패 (401 오류)

**증상:**
- "401 UNAUTHENTICATED" 오류

**해결 방법:**
1. API 키가 유효한지 확인
2. Google AI Studio에서 새 API 키 발급
3. `.env` 파일에 새 키 저장
4. 서버 재시작

### 문제 5: 사용량 제한 초과 (429 오류)

**증상:**
- "429 RESOURCE_EXHAUSTED" 오류

**해결 방법:**
1. Google Cloud Console에서 할당량 확인
2. 요청 빈도 줄이기
3. 할당량 증가 요청

## 📝 API 키 발급 방법

1. **Google AI Studio 접속**
   - https://makersuite.google.com/app/apikey

2. **API 키 생성**
   - "Create API Key" 클릭
   - 프로젝트 선택 또는 새 프로젝트 생성
   - API 키 복사

3. **.env 파일에 저장**
   ```bash
   GEMINI_API_KEY=복사한_API_키
   ```
   ⚠️ 따옴표 없이!

4. **서버 재시작**
   ```bash
   # 서버 중지 (Ctrl + C)
   source venv/bin/activate
   streamlit run app.py
   ```

## 🔧 수동 테스트 방법

Python 인터프리터에서 직접 테스트:

```python
import os
from dotenv import load_dotenv
import google.generativeai as genai

# .env 로드
load_dotenv('.env', override=True)
api_key = os.getenv('GEMINI_API_KEY', '').strip()

# API 설정
genai.configure(api_key=api_key)

# 모델 테스트
model = genai.GenerativeModel('gemini-2.5-flash')
response = model.generate_content('안녕하세요')
print(response.text)
```

## 📊 현재 상태 확인

현재 테스트 결과:
- ✅ API 키 로드: 성공
- ✅ genai.configure(): 성공
- ✅ 사용 가능한 모델 목록 조회: 성공
- ❌ 모델 테스트: 실패 (모델 이름 문제)

**해결책:** `app.py`에서 최신 모델 이름 사용 (`gemini-2.5-flash` 등)

