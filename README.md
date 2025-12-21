# 충남콘텐츠진흥원 카드뉴스 자동화 시스템

충남콘텐츠진흥원 관련 뉴스 기사를 자동으로 수집하고, AI를 활용해 카드뉴스 형식으로 변환하여 이미지를 생성하는 Streamlit 웹 애플리케이션입니다.

## 🎯 주요 기능

- **자동 뉴스 수집**: 네이버 뉴스 API를 통한 실시간 뉴스 검색
- **AI 기반 분석**: Google Gemini API를 활용한 관련도 분석 및 카드뉴스 문구 생성
- **이미지 생성**: Pillow를 활용한 Material Design 3 스타일의 카드뉴스 이미지 생성
- **기록 관리**: 크롤링 및 배포 기록 저장 및 조회

## 📋 기술 스택

- Python 3.13
- Streamlit (웹 UI)
- Naver News API (뉴스 검색)
- Google Gemini API (AI 텍스트 생성)
- Pillow (이미지 생성)
- Google Sheets API (기록 저장, 선택사항)
- Slack Webhook (알림, 선택사항)

## 🚀 설치 방법

### 1. 가상 환경 생성 및 활성화

```bash
# 가상 환경 생성
python3 -m venv venv

# 가상 환경 활성화 (macOS/Linux)
source venv/bin/activate

# 가상 환경 활성화 (Windows)
# venv\Scripts\activate
```

### 2. 의존성 설치

```bash
pip install -r requirements.txt
```

### 2. 환경 변수 설정

`.env` 파일을 생성하고 다음 내용을 입력하세요:

```env
# 네이버 뉴스 API
NAVER_CLIENT_ID=네이버_클라이언트_ID
NAVER_CLIENT_SECRET=네이버_클라이언트_시크릿

# Google Gemini API
GEMINI_API_KEY=구글_제미나이_API_키

# Slack Webhook (선택사항)
SLACK_WEBHOOK_URL=슬랙_웹훅_URL

# Google Sheets API (선택사항)
GOOGLE_SHEETS_CREDENTIALS_JSON='{"type":"service_account",...}'
GOOGLE_SHEETS_SPREADSHEET_ID=구글_시트_ID
```

### 3. API 키 발급

#### 네이버 뉴스 API
1. [네이버 개발자 센터](https://developers.naver.com/) 접속
2. 애플리케이션 등록
3. Client ID와 Client Secret 발급

#### Google Gemini API
1. [Google AI Studio](https://makersuite.google.com/app/apikey) 접속
2. API 키 생성

## 🎨 실행 방법

### Streamlit 앱 실행

**방법 1: 실행 스크립트 사용 (권장)**
```bash
./run.sh
```

**방법 2: 직접 실행**
```bash
# 가상 환경 활성화 후
source venv/bin/activate
streamlit run app.py
```

### 일일 자동 크롤링 실행

```bash
# 가상 환경 활성화 후
source venv/bin/activate
python daily_fetch.py
```

## 📁 프로젝트 구조

```
cardnews_2/
├── app.py                      # 메인 Streamlit 앱
├── daily_fetch.py              # 자동 크롤링 스크립트
├── history_manager.py          # 기록 관리 모듈
├── google_sheets_manager.py    # 구글 시트 연동 모듈
├── requirements.txt            # Python 의존성
├── .env                        # 환경 변수
├── data/
│   ├── daily_recommendations.json  # 자동 추천 기사
│   └── history.json                # 기록 데이터
├── fonts/                      # 한글 폰트 파일들
├── outputs/                    # 생성된 카드뉴스 이미지
└── logo.png                    # 회사 로고 (선택사항)
```

## 🔍 검색 키워드

다음 키워드로 뉴스를 검색합니다:
- 충남콘텐츠진흥원
- 충콘진
- 충남콘텐츠코리아랩
- 김곡미

## 🎨 디자인

이 프로젝트는 [Google Material Design 3](https://design.google/) 가이드라인을 참조하여 디자인되었습니다.

### 주요 색상 팔레트

- Primary: #6750A4
- Secondary: #625B71
- Tertiary: #7D5260
- Surface: #FFFBFE
- Error: #BA1A1A

## 📝 사용 방법

### 1. 오늘의 자동 추천 기사

1. "🔄 지금 크롤링" 버튼을 클릭하여 오늘의 기사를 수집합니다.
2. 수집된 기사 중 하나를 선택합니다.
3. "카드뉴스 문구 생성" 버튼을 클릭하여 AI가 카드뉴스 문구를 생성합니다.
4. "카드뉴스 이미지 생성" 버튼을 클릭하여 이미지를 생성합니다.
5. 생성된 이미지를 다운로드합니다.

### 2. 실시간 뉴스 검색

1. "뉴스 검색" 버튼을 클릭하여 실시간으로 뉴스를 검색합니다.
2. 검색된 기사 중 하나를 선택합니다.
3. 위와 동일한 과정으로 카드뉴스를 생성합니다.

### 3. 기록 보기

크롤링 및 배포 기록을 확인할 수 있습니다.

## ⚠️ 주의사항

- `.env` 파일은 절대 Git에 커밋하지 마세요.
- API 키는 안전하게 관리하세요.
- 한글 폰트 파일이 `fonts/` 폴더에 있어야 합니다.

## 📄 라이선스

이 프로젝트는 충남콘텐츠진흥원을 위한 내부 프로젝트입니다.

