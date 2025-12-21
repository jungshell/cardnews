# Groq API 설정 가이드

## 🚀 Groq API란?

Groq는 매우 빠른 추론 속도를 제공하는 AI API 서비스입니다. 완전 무료이며 매우 관대한 사용량 제한을 제공합니다.

**장점:**
- ✅ 완전 무료
- ✅ 일일 14,400회 요청 가능 (매우 관대!)
- ✅ 분당 30회 요청
- ✅ 매우 빠른 응답 속도
- ✅ 다양한 모델 지원 (Llama, Mixtral, Gemma 등)

## 📋 API 키 발급 방법 (단계별)

### 1단계: Groq 웹사이트 접속

1. **Groq Console 접속**
   - https://console.groq.com/
   - 또는 https://groq.com/ → "Get Started" 클릭

### 2단계: 회원가입

1. **"Sign Up" 또는 "Get Started" 버튼 클릭**
2. **회원가입 방법 선택:**
   - Google 계정으로 가입 (가장 간단, 추천)
   - 이메일로 가입
   - GitHub 계정으로 가입

3. **Google 계정으로 가입하는 경우:**
   - "Continue with Google" 클릭
   - Google 계정 선택
   - 권한 승인

4. **이메일로 가입하는 경우:**
   - 이메일 주소 입력
   - 비밀번호 설정
   - 이메일 인증 (받은 편지함 확인)

### 3단계: API 키 생성

1. **로그인 후 대시보드 접속**
   - 자동으로 대시보드로 이동합니다
   - 또는 상단 메뉴에서 "API Keys" 클릭

2. **API Keys 페이지로 이동**
   - 왼쪽 사이드바에서 "API Keys" 클릭
   - 또는 상단 메뉴에서 "API Keys" 선택

3. **새 API 키 생성**
   - "Create API Key" 버튼 클릭
   - 또는 "New API Key" 버튼 클릭

4. **API 키 이름 설정 (선택사항)**
   - 원하는 이름 입력 (예: "cardnews-project")
   - 또는 기본값 그대로 사용

5. **API 키 복사**
   - 생성된 API 키가 표시됩니다
   - **중요:** 이 키는 한 번만 표시되므로 반드시 복사하세요!
   - 형식: `gsk_xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx`
   - 길이: 약 50자

### 4단계: API 키 저장

1. **프로젝트의 `.env` 파일 열기**
   - 프로젝트 루트 디렉토리의 `.env` 파일

2. **다음 줄 추가:**
   ```bash
   GROQ_API_KEY=gsk_여기에_발급받은_API_키_붙여넣기
   ```

3. **저장**
   - 파일 저장

**⚠️ 중요 사항:**
- 따옴표(`'` 또는 `"`) 없이 작성
- 등호(`=`) 앞뒤 공백 없이 작성
- 예시: `GROQ_API_KEY=gsk_abc123def456...`

## 🔍 API 키 확인 방법

### 방법 1: Groq Console에서 확인

1. https://console.groq.com/ 접속
2. 로그인
3. "API Keys" 메뉴 클릭
4. 생성된 API 키 목록 확인

### 방법 2: 터미널에서 테스트

```bash
cd "/Volumes/Samsung USB/cardnews_2"
source venv/bin/activate
python -c "
from dotenv import load_dotenv
import os
load_dotenv('.env', override=True)
key = os.getenv('GROQ_API_KEY', '').strip()
print(f'API 키 로드: {\"성공\" if key else \"실패\"}')
print(f'API 키 길이: {len(key)}')
print(f'API 키 앞 10자: {key[:10]}...' if key else 'API 키 없음')
"
```

## 📊 사용 가능한 모델

Groq에서 사용 가능한 주요 모델:

1. **llama-3.1-70b-versatile** (추천)
   - 가장 강력한 모델
   - 한국어 지원 우수

2. **mixtral-8x7b-32768**
   - 빠른 응답 속도
   - 긴 컨텍스트 지원

3. **gemma-7b-it**
   - Google의 Gemma 모델
   - 한국어 지원

4. **llama-3.1-8b-instant**
   - 빠른 응답
   - 가벼운 모델

## 🎯 무료 제한

- **일일 요청:** 14,400회 (매우 관대!)
- **분당 요청:** 30회
- **토큰 제한:** 모델별 상이
- **비용:** 완전 무료

## ✅ 설정 확인

API 키가 제대로 설정되었는지 확인:

1. `.env` 파일에 `GROQ_API_KEY`가 있는지 확인
2. 서버 재시작 (`.env` 파일 변경 후 필수)
3. Streamlit 앱에서 테스트

## 🐛 문제 해결

### 문제 1: API 키가 로드되지 않음

**해결:**
- `.env` 파일이 프로젝트 루트에 있는지 확인
- `.env` 파일 형식 확인 (따옴표 없이)
- 서버 재시작

### 문제 2: 401 Unauthorized 오류

**원인:** API 키가 유효하지 않음

**해결:**
- Groq Console에서 API 키 재확인
- 새 API 키 발급
- `.env` 파일에 새 키 저장
- 서버 재시작

### 문제 3: 429 Too Many Requests 오류

**원인:** 분당 30회 제한 초과

**해결:**
- 잠시 대기 후 재시도
- 요청 빈도 줄이기

## 📚 추가 정보

- **공식 문서:** https://console.groq.com/docs
- **모델 목록:** https://console.groq.com/docs/models
- **지원 문의:** support@groq.com

## 💡 팁

1. **API 키 보안**
   - `.env` 파일은 절대 Git에 커밋하지 마세요
   - `.gitignore`에 `.env`가 포함되어 있는지 확인

2. **사용량 모니터링**
   - Groq Console에서 사용량 확인 가능
   - 일일 14,400회는 매우 관대하므로 걱정 없이 사용 가능

3. **모델 선택**
   - 한국어 작업: `llama-3.1-70b-versatile` 추천
   - 빠른 응답 필요: `llama-3.1-8b-instant` 추천

