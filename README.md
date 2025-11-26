# 카드뉴스 자동 제작 시스템

공공기관 경영기획실 업무 효율화를 위한 뉴스 자동 수집-요약-카드뉴스 제작 시스템입니다.

## 🎯 시스템 개요

이 시스템은 다음 5단계로 구성되어 있습니다:

1. **뉴스 기사 자동 수집** - RSS 피드를 통해 관련 뉴스 수집
2. **기사 요약 자동화** - KoBART 모델로 기사 요약
3. **Slack 자동 공유** - 요약된 기사를 Slack 채널에 전송
4. **카드뉴스 생성** - 요약 텍스트로 이미지 생성 및 카드뉴스 제작
5. **카드뉴스 Slack 재전송** - 생성된 카드뉴스를 원본 메시지 스레드에 업로드

## 📁 프로젝트 구조

```
cardnews/
├── config.py                    # 설정 파일 (키워드, RSS 피드, Slack 설정)
├── step1_news_collector.py      # 1단계: 뉴스 기사 수집
├── step2_news_summarizer.py     # 2단계: 기사 요약
├── step3_slack_sender.py        # 3단계: Slack 메시지 전송
├── step3_slack_events.py        # 3단계 보조: 이모지 반응 감지
├── step4_cardnews_generator.py  # 4단계: 카드뉴스 생성
├── step5_slack_uploader.py      # 5단계: 카드뉴스 업로드
├── run_all.py                   # 전체 시스템 일괄 실행
├── requirements.txt             # 필요한 라이브러리
├── USER_GUIDE.md                # 사용자 가이드 (초보자용)
├── SLACK_SETUP_GUIDE.md         # Slack 설정 가이드 (상세)
├── data/                        # 데이터 저장 폴더
│   ├── articles.json           # 수집된 기사
│   ├── summaries.json          # 요약된 기사
│   ├── cardnews/                # 생성된 카드뉴스 이미지
│   └── ...
└── README.md                    # 이 파일
```

## 🚀 빠른 시작

### 1. Python 설치 확인
```bash
python3 --version  # Python 3.7 이상 필요
```

### 2. 라이브러리 설치
```bash
pip3 install -r requirements.txt
```

### 3. 설정 파일 확인
- `config.py`: 키워드, RSS 피드, Slack 채널명 수정
- `.env`: Slack 토큰 설정 (SLACK_SETUP_GUIDE.md 참고)

### 4. 실행
```bash
# 전체 시스템 일괄 실행
python3 run_all.py

# 또는 단계별 실행
python3 step1_news_collector.py
python3 step2_news_summarizer.py
python3 step3_slack_sender.py
python3 step4_cardnews_generator.py
python3 step5_slack_uploader.py
```

## 📖 상세 가이드

- **초보자용 가이드**: [USER_GUIDE.md](USER_GUIDE.md) - 단계별 상세 설명
- **Slack 설정 가이드**: [SLACK_SETUP_GUIDE.md](SLACK_SETUP_GUIDE.md) - Slack App 생성 및 설정

## ⚙️ 주요 기능

### 1단계: 뉴스 수집
- RSS 피드 자동 파싱 (네이버, 다음, 연합뉴스 등)
- 키워드 기반 필터링
- 중복 기사 자동 제외
- JSON 형식으로 저장

### 2단계: 기사 요약
- KoBART 모델 사용 (한국어 전용)
- 로컬 실행 (데이터 유출 없음)
- 요약 결과 JSON 저장

### 3단계: Slack 공유
- 요약된 기사 자동 전송
- 이모지 반응 감지 (Events API)
- 스레드 구조 유지

### 4단계: 카드뉴스 생성
- HuggingFace API로 이미지 생성
- Pillow로 카드뉴스 레이아웃 제작
- 1:1 비율 (1080x1080) 이미지

### 5단계: 카드뉴스 업로드
- 원본 메시지 스레드에 자동 업로드
- 중복 업로드 방지

## 🔧 설정

### config.py 주요 설정
```python
NEWS_KEYWORDS = ['경영', '예산', '리스크', ...]  # 검색 키워드
SLACK_CHANNEL = '#경영보고'  # Slack 채널명
SLACK_REACTION_EMOJI = 'white_check_mark'  # 트리거 이모지
```

### .env 파일 (필수)
```env
SLACK_BOT_TOKEN=xoxb-your-token
SLACK_APP_TOKEN=xapp-your-token
```

## 🔄 자동화 실행

### Mac/Linux (cron 사용)
```bash
# 매일 오전 9시 실행
0 9 * * * cd /path/to/cardnews && python3 run_all.py
```

### Windows (작업 스케줄러)
1. 작업 스케줄러 열기
2. 기본 작업 만들기
3. 트리거: 매일 특정 시간
4. 동작: 프로그램 시작
5. 프로그램: `python`
6. 인수: `run_all.py`
7. 시작 위치: 프로젝트 폴더 경로

## 📝 사용 흐름

1. **정기 실행**: `run_all.py` 또는 cron으로 1-3단계 자동 실행
2. **이모지 반응**: Slack에서 요약 메시지에 ✅ 이모지 추가
3. **카드뉴스 생성**: `step4_cardnews_generator.py` 실행 (또는 자동화)
4. **업로드**: `step5_slack_uploader.py` 실행 (또는 자동화)

## ⚠️ 주의사항

- **Slack Events API**: `step3_slack_events.py`는 계속 실행되어야 합니다 (백그라운드 권장)
- **모델 다운로드**: 2단계 첫 실행 시 KoBART 모델 다운로드 (약 1.5GB, 인터넷 필요)
- **API 제한**: HuggingFace 무료 API는 시간당 제한이 있을 수 있습니다

## 🆘 문제 해결

자세한 문제 해결 방법은 [USER_GUIDE.md](USER_GUIDE.md)의 "문제 해결 가이드" 섹션을 참고하세요.

## 📄 라이선스

이 프로젝트는 공공기관 내부 사용을 위한 것입니다.

