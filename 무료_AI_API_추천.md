# 무료 AI API 모델 추천 및 Gemini API 키 재발급 가이드

## 🔄 Gemini API 키 재발급 효과

### 현재 상황
- **일일 20회 제한**에 도달한 상태
- 무료 티어는 **프로젝트별, 모델별**로 제한이 적용됨

### 재발급 효과
**❌ 효과 없음** - 재발급해도 동일한 제한이 적용됩니다.

**이유:**
1. 무료 티어 제한은 **Google 계정/프로젝트**에 연결되어 있음
2. 새 API 키를 발급해도 **같은 Google Cloud 프로젝트**를 사용하면 제한 동일
3. 제한은 **프로젝트 단위**이지 API 키 단위가 아님

### 해결 방법
1. **다른 Google 계정으로 새 프로젝트 생성** (효과 있음)
   - 완전히 새로운 Google 계정 필요
   - 새 프로젝트 생성 후 API 키 발급
   - 새로운 일일 20회 제한 적용

2. **24시간 대기** (가장 간단)
   - 일일 제한은 24시간 후 리셋
   - 내일 다시 사용 가능

3. **유료 플랜 업그레이드**
   - Google Cloud Console에서 결제 설정
   - 제한이 크게 증가

## 🆓 무료 AI API 모델 추천

### 1. **Hugging Face Inference API** ⭐⭐⭐⭐⭐
**완전 무료, 제한 적음**

- **장점:**
  - 완전 무료 (일부 제한)
  - 다양한 오픈소스 모델 사용 가능
  - 한국어 지원 모델 다수
  - API 키 발급 간단

- **무료 제한:**
  - 시간당 1,000회 요청
  - 일일 제한 없음 (합리적 사용)

- **추천 모델:**
  - `mistralai/Mistral-7B-Instruct-v0.2` (한국어 지원)
  - `meta-llama/Llama-2-7b-chat-hf`
  - `beomi/KoAlpaca-Polyglot-5.8B`

- **API 키 발급:**
  1. https://huggingface.co/ 접속
  2. 회원가입/로그인
  3. Settings → Access Tokens
  4. "New token" 클릭
  5. 토큰 복사

- **사용 예시:**
```python
import requests

API_URL = "https://api-inference.huggingface.co/models/mistralai/Mistral-7B-Instruct-v0.2"
headers = {"Authorization": f"Bearer {HUGGINGFACE_API_KEY}"}

def query(payload):
    response = requests.post(API_URL, headers=headers, json=payload)
    return response.json()
```

### 2. **Cohere API** ⭐⭐⭐⭐
**무료 티어 제공, 한국어 지원**

- **장점:**
  - 무료 티어 제공
  - 한국어 지원 우수
  - 빠른 응답 속도

- **무료 제한:**
  - 월간 100회 요청
  - 일일 약 3-4회

- **API 키 발급:**
  1. https://cohere.com/ 접속
  2. 회원가입
  3. Dashboard → API Keys
  4. 키 복사

### 3. **Groq API** ⭐⭐⭐⭐⭐
**완전 무료, 매우 빠름**

- **장점:**
  - 완전 무료
  - 매우 빠른 응답 속도
  - 다양한 모델 지원

- **무료 제한:**
  - 일일 14,400회 요청 (매우 관대함!)
  - 분당 30회

- **추천 모델:**
  - `llama-3.1-70b-versatile`
  - `mixtral-8x7b-32768`
  - `gemma-7b-it`

- **API 키 발급:**
  1. https://console.groq.com/ 접속
  2. 회원가입 (Google 계정 가능)
  3. API Keys → Create API Key
  4. 키 복사

### 4. **Together AI** ⭐⭐⭐⭐
**무료 크레딧 제공**

- **장점:**
  - 무료 크레딧 $25 제공
  - 다양한 오픈소스 모델
  - 한국어 지원

- **무료 제한:**
  - 초기 $25 크레딧
  - 사용량 기반 과금

- **API 키 발급:**
  1. https://together.ai/ 접속
  2. 회원가입
  3. API Keys → Create API Key

### 5. **Anthropic Claude API** ⭐⭐⭐
**무료 크레딧 제공**

- **장점:**
  - 고품질 응답
  - 무료 크레딧 $5 제공

- **무료 제한:**
  - 초기 $5 크레딧
  - 사용량 기반 과금

- **API 키 발급:**
  1. https://console.anthropic.com/ 접속
  2. 회원가입
  3. API Keys → Create Key

## 💡 추천 순위

1. **Groq API** - 가장 추천! (일일 14,400회, 완전 무료)
2. **Hugging Face** - 오픈소스 모델 다양, 제한 적음
3. **Together AI** - 무료 크레딧 $25
4. **Cohere** - 한국어 지원 우수, 제한 있음
5. **Claude** - 고품질, 크레딧 제한적

## 🔧 코드에 통합하는 방법

각 API를 `app.py`에 추가하여 Gemini → 다른 API 순서로 폴백하도록 설정할 수 있습니다.

**예시 구조:**
```python
# 1순위: Gemini API
# 2순위: Groq API (추천!)
# 3순위: Hugging Face
# 4순위: 개선된 기본 템플릿
```

## 📝 결론

**Gemini API 키 재발급:**
- ❌ 효과 없음 (같은 프로젝트면 제한 동일)
- ✅ 다른 Google 계정으로 새 프로젝트 생성하면 효과 있음
- ✅ 24시간 대기하면 제한 리셋

**대안 추천:**
- ✅ **Groq API** - 일일 14,400회, 완전 무료 (가장 추천!)
- ✅ **Hugging Face** - 제한 적음, 다양한 모델

