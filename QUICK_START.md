# 빠른 시작 가이드 - 당신이 해야 할 일만 정리

## ✅ 이미 완료된 작업
- 모든 코드 작성 완료
- 설정 파일 생성 완료
- 필요한 라이브러리 목록 작성 완료

---

## 📋 당신이 해야 할 작업 (순서대로)

### 1️⃣ Python 설치 확인

터미널(또는 명령 프롬프트) 열기:

**Mac:**
```bash
python3 --version
```

**Windows:**
```bash
python --version
```

**결과:** `Python 3.7.0` 이상이 나와야 합니다.

**설치 안 되어 있으면:**
- https://www.python.org/downloads/ 에서 다운로드
- Windows는 설치 시 "Add Python to PATH" 체크!

---

### 2️⃣ 프로젝트 폴더로 이동

터미널에서:
```bash
cd "/Volumes/Samsung USB/cardnews"
```

**⚠️ 중요:** 경로에 공백이 있으므로 반드시 **따옴표("")로 감싸야** 합니다!

**현재 위치 확인:**
```bash
pwd
```
결과가 `/Volumes/Samsung USB/cardnews` 이면 성공!

**파일 목록 확인:**
```bash
ls
```
파일 목록이 보이면 정상입니다.

---

### 3️⃣ 가상 환경 생성 및 라이브러리 설치

**⚠️ 중요:** macOS에서 Python 3.13을 사용하는 경우 가상 환경이 필요합니다!

터미널에서:
```bash
# 1. 가상 환경 생성
python3 -m venv venv

# 2. 가상 환경 활성화
source venv/bin/activate

# 3. 라이브러리 설치
pip install -r requirements.txt
```

**가상 환경 활성화 확인:**
- 프롬프트 앞에 `(venv)`가 보이면 성공!

**가상 환경 비활성화:**
```bash
deactivate
```

**다음 실행 시:**
- 매번 `source venv/bin/activate` 실행 필요
- 또는 `activate_venv.sh` 스크립트 사용:
  ```bash
  source activate_venv.sh
  ```

---

### 4️⃣ Slack 설정 (가장 중요!)

**SLACK_SETUP_GUIDE.md 파일을 열어서 단계별로 따라하세요!**

**요약:**
1. https://api.slack.com 접속
2. "Create New App" 클릭
3. Bot Token 발급 및 복사
4. App Token 발급 및 복사 (Socket Mode)
5. 권한 설정 (chat:write, files:write 등)
6. 채널에 봇 초대

**상세한 방법은 SLACK_SETUP_GUIDE.md 참고!**

---

### 5️⃣ .env 파일 생성

프로젝트 폴더에 `.env` 파일 만들기:

**Mac/Linux:**
```bash
touch .env
```

**Windows:**
- 메모장으로 새 파일 생성
- 파일명: `.env` (확장자 없음!)
- 저장 위치: 프로젝트 폴더

**.env 파일 내용:**
```env
SLACK_BOT_TOKEN=xoxb-your-bot-token-here
SLACK_APP_TOKEN=xapp-your-app-token-here
```

**⚠️ 토큰은 4단계에서 복사한 실제 토큰으로 변경!**

---

### 6️⃣ config.py 확인

`config.py` 파일 열기:

**채널명 확인:**
```python
SLACK_CHANNEL = '#경영보고'  # 실제 채널명으로 변경
```

**이모지 확인 (선택사항):**
```python
SLACK_REACTION_EMOJI = 'white_check_mark'  # ✅ 이모지
```

---

### 7️⃣ 테스트 실행

**⚠️ 중요:** 실행 전에 가상 환경을 활성화해야 합니다!

```bash
source venv/bin/activate
```

**1단계 테스트:**
```bash
python3 step1_news_collector.py
```

**결과 확인:**
- `data/articles.json` 파일이 생성되면 성공!

**2단계 테스트:**
```bash
python3 step2_news_summarizer.py
```

**⚠️ 첫 실행 시 모델 다운로드 시간 걸림 (약 1.5GB)**

**3단계 테스트:**
```bash
python3 step3_slack_sender.py
```

**결과 확인:**
- "✅ Slack 연결 성공!" 메시지 나오면 성공!
- Slack 채널에 메시지가 전송되면 완벽!

---

### 8️⃣ 정기 실행 설정

**수동 실행 (가상 환경 활성화 후):**
```bash
source venv/bin/activate
python3 run_all.py
```

**자동 실행 (선택사항):**

**Mac/Linux:**
```bash
crontab -e
```
다음 추가:
```
0 9 * * * cd "/Volumes/Samsung USB/cardnews" && python3 run_all.py
```

**Windows:**
- 작업 스케줄러 사용
- USER_GUIDE.md 참고

---

### 9️⃣ 이모지 반응 감지 (카드뉴스 생성용)

**백그라운드 실행:**
```bash
python3 step3_slack_events.py
```

**또는 백그라운드로:**
```bash
nohup python3 step3_slack_events.py > slack_events.log 2>&1 &
```

**이 프로그램은 계속 실행되어야 합니다!**

---

### 🔟 카드뉴스 생성 (이모지 반응 후)

Slack에서 요약 메시지에 ✅ 이모지 추가하면:

```bash
python3 step4_cardnews_generator.py  # 카드뉴스 생성
python3 step5_slack_uploader.py      # 업로드
```

---

## ✅ 체크리스트

- [ ] Python 설치 확인 완료
- [ ] 라이브러리 설치 완료
- [ ] Slack App 생성 완료
- [ ] Bot Token 발급 완료
- [ ] App Token 발급 완료
- [ ] .env 파일 생성 및 토큰 입력 완료
- [ ] config.py 채널명 확인 완료
- [ ] 1단계 테스트 성공
- [ ] 2단계 테스트 성공
- [ ] 3단계 테스트 성공 (Slack 메시지 전송 확인)
- [ ] 이모지 반응 감지 프로그램 실행 중

---

## 🆘 문제 발생 시

1. **USER_GUIDE.md**의 "문제 해결 가이드" 섹션 확인
2. **SLACK_SETUP_GUIDE.md**의 "문제 해결" 섹션 확인
3. 에러 메시지를 복사해서 보관

---

## 📚 더 자세한 정보

- **초보자용 상세 가이드**: USER_GUIDE.md
- **Slack 설정 상세 가이드**: SLACK_SETUP_GUIDE.md
- **전체 시스템 설명**: README.md

---

## 💡 팁

- 처음에는 단계별로 하나씩 실행하면서 테스트하세요
- 모든 단계가 정상 작동하면 `run_all.py`로 일괄 실행하세요
- 이모지 반응 감지는 백그라운드에서 계속 실행해야 합니다
- 정기 실행은 cron(Mac/Linux) 또는 작업 스케줄러(Windows) 사용


