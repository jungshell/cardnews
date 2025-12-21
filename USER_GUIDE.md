# 사용자 가이드 - 초보자용

## 🎯 1단계: 뉴스 기사 자동 수집 완료 가이드

### ✅ 이미 완료된 작업
- 뉴스 수집 코드 작성 완료
- 설정 파일 생성 완료
- 필요한 라이브러리 목록 작성 완료

---

## 📋 당신이 해야 할 작업 (단계별)

### 1단계: Python 설치 확인

#### Mac 사용자:
1. 터미널(Terminal) 앱을 엽니다.
2. 다음 명령어를 입력하고 Enter 키를 누릅니다:
   ```bash
   python3 --version
   ```
3. **결과 확인:**
   - `Python 3.7.0` 이상이 나오면 ✅ 설치 완료
   - `command not found` 나오면 ❌ Python 설치 필요

#### Windows 사용자:
1. 명령 프롬프트(CMD) 또는 PowerShell을 엽니다.
2. 다음 명령어를 입력하고 Enter 키를 누릅니다:
   ```bash
   python --version
   ```
3. **결과 확인:**
   - `Python 3.7.0` 이상이 나오면 ✅ 설치 완료
   - `'python'은(는) 내부 또는 외부 명령...` 나오면 ❌ Python 설치 필요

#### Python이 설치되어 있지 않은 경우:
- **Mac:** https://www.python.org/downloads/ 에서 다운로드
- **Windows:** https://www.python.org/downloads/ 에서 다운로드
  - ⚠️ 설치 시 "Add Python to PATH" 체크박스 반드시 선택!

---

### 2단계: 프로젝트 폴더로 이동

터미널(또는 명령 프롬프트)에서 다음 명령어를 실행하세요:

```bash
cd "/Volumes/Samsung USB/cardnews"
```

**확인 방법:**
- 명령어 실행 후 `pwd` (Mac) 또는 `cd` (Windows) 입력
- `/Volumes/Samsung USB/cardnews` 경로가 나오면 ✅ 성공

---

### 3단계: 필요한 라이브러리 설치

프로젝트 폴더에서 다음 명령어를 실행하세요:

#### Mac 사용자:
```bash
pip3 install -r requirements.txt
```

#### Windows 사용자:
```bash
pip install -r requirements.txt
```

**설치 중 화면 예시:**
```
Collecting feedparser==6.0.10
  Downloading feedparser-6.0.10-py3-none-any.whl
...
Successfully installed feedparser-6.0.10 requests-2.31.0 ...
```

**에러가 발생하는 경우:**
- `pip3: command not found` → `pip install -r requirements.txt` 시도
- `Permission denied` → 명령어 앞에 `sudo` 추가 (Mac만)
  ```bash
  sudo pip3 install -r requirements.txt
  ```

---

### 4단계: 설정 파일 확인 및 수정 (선택사항)

`config.py` 파일을 열어서 다음을 확인/수정할 수 있습니다:

#### 키워드 변경하기:
```python
NEWS_KEYWORDS = [
    '경영',      # 원하는 키워드로 변경
    '예산',      # 원하는 키워드로 변경
    '리스크',    # 원하는 키워드로 변경
]
```

#### RSS 피드 추가/제거:
```python
RSS_FEEDS = {
    '네이버_경제': 'https://news.naver.com/main/rss/section.naver?sid=101',
    # 원하는 RSS 피드 추가 가능
}
```

**파일 수정 방법:**
- 텍스트 에디터(메모장, TextEdit, VS Code 등)로 열기
- 수정 후 저장

---

### 5단계: 뉴스 수집 실행

프로젝트 폴더에서 다음 명령어를 실행하세요:

#### Mac 사용자:
```bash
python3 step1_news_collector.py
```

#### Windows 사용자:
```bash
python step1_news_collector.py
```

**실행 중 화면 예시:**
```
============================================================
뉴스 기사 자동 수집 시작
============================================================
검색 키워드: 경영, 예산, 리스크, 경영기획, 재무, 예산안
RSS 피드 수: 6개

[네이버_경제] 피드 수집 중...
  📰 기사 수집 중: 경영기획실 예산안 심의...
  ✅ 3개 기사 수집 완료

[다음_경제] 피드 수집 중...
  📰 기사 수집 중: 리스크 관리 강화 방안...
  ✅ 2개 기사 수집 완료

============================================================
✅ 총 5개 새 기사 추가
✅ 전체 5개 기사 저장 완료
📁 저장 위치: data/articles.json
============================================================
```

---

### 6단계: 결과 확인

#### 수집된 기사 확인하기:
1. `data` 폴더를 엽니다.
2. `articles.json` 파일을 엽니다.
3. JSON 형식으로 저장된 기사 목록을 확인할 수 있습니다.

**JSON 파일 보기:**
- 텍스트 에디터로 열기
- 또는 온라인 JSON 뷰어 사용 (https://jsonviewer.stack.hu/)

---

## ❓ 문제 해결 가이드

### 문제 1: "ModuleNotFoundError: No module named 'feedparser'"
**해결:** 라이브러리 설치가 안 된 것입니다.
```bash
pip3 install -r requirements.txt
```
또는
```bash
pip install -r requirements.txt
```

### 문제 2: "Permission denied"
**해결 (Mac):** sudo 사용
```bash
sudo pip3 install -r requirements.txt
```

### 문제 3: "No articles collected" 또는 기사가 수집되지 않음
**원인:**
- 키워드와 맞는 기사가 없을 수 있습니다.
- RSS 피드 URL이 변경되었을 수 있습니다.

**해결:**
- `config.py`에서 키워드를 더 일반적인 것으로 변경
- RSS 피드 URL 확인

### 문제 4: 본문이 비어있음
**원인:** 일부 뉴스 사이트는 본문 추출이 어려울 수 있습니다.
**해결:** 요약(summary) 필드에 내용이 있으면 정상입니다.

---

## ✅ 1단계 완료 체크리스트

- [ ] Python 설치 확인 완료
- [ ] 프로젝트 폴더로 이동 완료
- [ ] 라이브러리 설치 완료
- [ ] 뉴스 수집 실행 완료
- [ ] `data/articles.json` 파일 생성 확인
- [ ] 수집된 기사 내용 확인

---

## 🚀 2단계: 기사 요약 자동화

### 실행 방법

프로젝트 폴더에서 다음 명령어를 실행하세요:

#### Mac 사용자:
```bash
python3 step2_news_summarizer.py
```

#### Windows 사용자:
```bash
python step2_news_summarizer.py
```

**⚠️ 중요:**
- **처음 실행 시:** KoBART 모델을 다운로드하므로 시간이 걸립니다 (약 1.5GB, 인터넷 연결 필요)
- **두 번째 실행부터:** 이미 다운로드된 모델을 사용하므로 빠릅니다

**실행 중 화면 예시:**
```
🤖 KoBART 모델 로딩 중... (처음 실행 시 다운로드 시간이 걸릴 수 있습니다)
Downloading tokenizer_config.json: 100%|████████| 1.23k/1.23k [00:00<00:00, 2.45kB/s]
...
✅ 모델 로딩 완료 (사용 장치: cpu)

============================================================
기사 요약 시작
============================================================
총 5개 기사 발견

[1/5] 📝 요약 중: 경영기획실 예산안 심의...
[2/5] 📝 요약 중: 리스크 관리 강화 방안...
...

============================================================
✅ 새로 요약: 5개
⏭️  스킵: 0개
📊 전체 요약: 5개
============================================================

✅ 요약 결과 저장 완료: data/summaries.json
```

### 결과 확인

`data/summaries.json` 파일에 요약된 기사가 저장됩니다.

### 문제 해결

**문제: 모델 다운로드 실패**
- 인터넷 연결 확인
- 방화벽 설정 확인 (공공기관 네트워크의 경우)

**문제: 메모리 부족 오류**
- 기사를 하나씩 요약하도록 코드 수정 가능
- 또는 더 작은 모델 사용 가능

---

## 🚀 3단계: Slack 자동 공유

### ⚠️ 먼저 해야 할 작업

**Slack 설정이 필요합니다!** 
- **SLACK_SETUP_GUIDE.md** 파일을 열어서 단계별로 따라하세요.
- Slack App 생성, Bot Token 발급, 권한 설정이 모두 필요합니다.

### 3-1. 환경변수 파일(.env) 생성

프로젝트 폴더에 `.env` 파일을 만들고 다음 내용을 입력하세요:

```env
SLACK_BOT_TOKEN=xoxb-your-bot-token-here
SLACK_APP_TOKEN=xapp-your-app-token-here
```

**토큰은 어디서 구하나요?**
- SLACK_SETUP_GUIDE.md 파일의 2단계와 3단계를 참고하세요.

### 3-2. Slack 메시지 전송 실행

```bash
python3 step3_slack_sender.py
```

**실행 결과:**
- 요약된 기사가 Slack 채널에 자동으로 전송됩니다.
- `data/sent_messages.json`에 전송 정보가 저장됩니다.

### 3-3. 이모지 반응 감지 (선택사항, 카드뉴스 생성용)

**백그라운드에서 계속 실행해야 합니다:**

```bash
python3 step3_slack_events.py
```

**실행 방법:**
- 터미널을 열어두고 계속 실행
- 또는 백그라운드 실행:
  ```bash
  nohup python3 step3_slack_events.py > slack_events.log 2>&1 &
  ```

**동작:**
- Slack에서 요약 메시지에 ✅ 이모지를 추가하면
- 카드뉴스 생성을 트리거합니다.

---

## 🚀 4단계: 카드뉴스 생성

### 실행 방법

```bash
python3 step4_cardnews_generator.py
```

**동작:**
- 3단계에서 이모지 반응이 추가된 메시지를 찾습니다.
- 해당 기사의 요약을 바탕으로 이미지를 생성합니다.
- 이미지와 요약 텍스트를 결합하여 카드뉴스를 만듭니다.
- `data/cardnews/` 폴더에 저장됩니다.

**⚠️ 주의:**
- HuggingFace API 사용 (무료 티어)
- 처음 실행 시 모델 로딩 시간이 걸릴 수 있습니다.
- 인터넷 연결 필요

---

## 🚀 5단계: 카드뉴스 Slack 업로드

### 실행 방법

```bash
python3 step5_slack_uploader.py
```

**동작:**
- 생성된 카드뉴스를 찾습니다.
- 원본 Slack 메시지의 스레드에 이미지를 업로드합니다.
- 중복 업로드를 방지합니다.

---

## 🚀 전체 시스템 일괄 실행

모든 단계를 한 번에 실행하려면:

```bash
python3 run_all.py
```

**주의:**
- 3단계 Events API 리스너(`step3_slack_events.py`)는 별도로 실행해야 합니다.
- 이 스크립트는 1회성 실행용입니다.

---

## 📋 전체 사용 흐름 요약

1. **초기 설정** (1회만)
   - [ ] Python 설치 확인
   - [ ] 라이브러리 설치 (`pip3 install -r requirements.txt`)
   - [ ] Slack 설정 (SLACK_SETUP_GUIDE.md 참고)
   - [ ] .env 파일 생성 및 토큰 입력
   - [ ] config.py에서 채널명 확인

2. **정기 실행** (매일 또는 주기적으로)
   ```bash
   python3 run_all.py
   ```
   또는 단계별:
   ```bash
   python3 step1_news_collector.py  # 뉴스 수집
   python3 step2_news_summarizer.py  # 요약
   python3 step3_slack_sender.py     # Slack 전송
   ```

3. **이모지 반응 감지** (백그라운드 실행)
   ```bash
   python3 step3_slack_events.py
   ```
   - 이 프로그램은 계속 실행되어야 합니다.

4. **카드뉴스 생성 및 업로드** (이모지 반응 후)
   ```bash
   python3 step4_cardnews_generator.py  # 카드뉴스 생성
   python3 step5_slack_uploader.py      # 업로드
   ```

---

## 🔄 자동화 설정 (선택사항)

### Mac/Linux - cron 설정

터미널에서 다음 명령어 실행:
```bash
crontab -e
```

다음 내용 추가 (매일 오전 9시 실행):
```
0 9 * * * cd "/Volumes/Samsung USB/cardnews" && /usr/bin/python3 run_all.py >> /tmp/cardnews.log 2>&1
```

### Windows - 작업 스케줄러

1. 작업 스케줄러 열기
2. 기본 작업 만들기
3. 트리거: 매일 특정 시간
4. 동작: 프로그램 시작
   - 프로그램: `python` (또는 `python3`)
   - 인수: `run_all.py`
   - 시작 위치: 프로젝트 폴더 경로

---

## 📞 추가 도움이 필요한 경우

- 코드는 이미 작성되어 있으므로 위 단계만 따라하시면 됩니다.
- 문제가 발생하면 에러 메시지를 복사해서 알려주세요.

