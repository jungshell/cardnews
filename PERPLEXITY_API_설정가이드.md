# Perplexity API 설정 가이드

## 📋 Perplexity API란?

Perplexity는 실시간 웹 검색 기능을 갖춘 AI 모델을 제공하는 서비스입니다. 무료 티어를 제공하며, Gemini API의 대안으로 사용할 수 있습니다.

## 🔑 API 키 발급 방법

### 1단계: Perplexity 웹사이트 접속

1. **Perplexity AI 웹사이트 접속**
   - https://www.perplexity.ai/

2. **회원가입 또는 로그인**
   - Google 계정으로 간편 가입 가능
   - 또는 이메일로 회원가입

### 2단계: API 키 발급

1. **API 설정 페이지 접속**
   - https://www.perplexity.ai/settings/api
   - 또는 웹사이트 우측 상단 프로필 아이콘 클릭 → Settings → API

2. **API 키 생성**
   - "Create API Key" 또는 "Generate API Key" 버튼 클릭
   - API 키가 생성되면 복사 (한 번만 표시되므로 반드시 복사!)

3. **API 키 형식 확인**
   - 형식: `pplx-xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx`
   - 길이: 약 40자

## ⚙️ .env 파일에 추가

프로젝트 루트의 `.env` 파일을 열고 다음 줄을 추가하세요:

```bash
PERPLEXITY_API_KEY=pplx-여기에_발급받은_API_키_붙여넣기
```

**중요:**
- 따옴표(`'` 또는 `"`) 없이 작성
- 등호(`=`) 앞뒤 공백 없이 작성
- 예시: `PERPLEXITY_API_KEY=pplx-abc123def456...`

## 📊 무료 티어 제한

Perplexity 무료 티어:
- **일일 요청 제한**: 약 5회 (변동 가능)
- **월간 요청 제한**: 약 100회 (변동 가능)
- **모델**: `llama-3.1-sonar-small-128k-online` (무료)

**참고:** 제한은 계정마다 다를 수 있으며, Perplexity 정책에 따라 변경될 수 있습니다.

## 🔄 사용 순서

현재 코드는 다음 순서로 API를 시도합니다:

1. **1순위: Gemini API** (무료 모델)
   - `models/gemini-2.5-flash-lite`
   - `models/gemini-flash-lite-latest`
   - `models/gemma-3-1b-it`
   - 등

2. **2순위: Perplexity API**
   - Gemini API 실패 시 자동으로 Perplexity API 사용
   - 모델: `llama-3.1-sonar-small-128k-online`

3. **3순위: 기본 템플릿**
   - 모든 API 실패 시 기본 템플릿으로 생성

## ✅ 설정 확인 방법

### 방법 1: 테스트 스크립트 실행

터미널에서 다음 명령어 실행:

```bash
cd "/Volumes/Samsung USB/cardnews_2"
source venv/bin/activate
python -c "
from dotenv import load_dotenv
import os
load_dotenv('.env', override=True)
key = os.getenv('PERPLEXITY_API_KEY', '').strip()
print(f'API 키 로드: {\"성공\" if key else \"실패\"}')
print(f'API 키 길이: {len(key)}')
print(f'API 키 앞부분: {key[:10]}...' if key else 'API 키 없음')
"
```

### 방법 2: Streamlit 앱에서 확인

1. Streamlit 앱 실행
2. 기사 선택 후 카드뉴스 생성 시도
3. "🔍 Gemini API 디버깅 정보" 섹션 확인
4. Gemini API 실패 시 자동으로 Perplexity API 사용

## 🐛 문제 해결

### 문제 1: API 키가 로드되지 않음

**해결:**
1. `.env` 파일이 프로젝트 루트에 있는지 확인
2. `.env` 파일 형식 확인 (따옴표 없이)
3. 서버 재시작 (`.env` 파일 변경 후 필수)

### 문제 2: 401 Unauthorized 오류

**원인:** API 키가 유효하지 않음

**해결:**
1. Perplexity 웹사이트에서 API 키 재발급
2. `.env` 파일에 새 키 저장
3. 서버 재시작

### 문제 3: 429 Too Many Requests 오류

**원인:** 일일/월간 요청 제한 초과

**해결:**
1. 다음날까지 대기 (일일 제한 리셋)
2. 유료 플랜 업그레이드 고려
3. Gemini API 사용 (별도 제한)

### 문제 4: API 응답이 느림

**원인:** Perplexity API는 실시간 웹 검색을 수행하므로 다소 느릴 수 있음

**해결:**
1. 타임아웃 설정 확인 (현재 60초)
2. 네트워크 연결 확인
3. Gemini API 우선 사용 (더 빠름)

## 📚 추가 정보

- **Perplexity API 문서**: https://docs.perplexity.ai/
- **API 상태 확인**: https://status.perplexity.ai/
- **지원 문의**: support@perplexity.ai

## 💡 팁

1. **Gemini와 Perplexity 병행 사용**
   - Gemini API가 실패하면 자동으로 Perplexity API 사용
   - 두 API의 제한이 분리되어 있어 더 많은 요청 가능

2. **무료 티어 최적화**
   - 중요한 요청에만 API 사용
   - 기본 템플릿도 활용

3. **API 키 보안**
   - `.env` 파일은 절대 Git에 커밋하지 마세요
   - `.gitignore`에 `.env`가 포함되어 있는지 확인

