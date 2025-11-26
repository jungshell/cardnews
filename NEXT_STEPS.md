# 다음 단계 가이드

## ✅ 완료한 작업
- Python 설치 확인
- 라이브러리 설치 완료
- 가상 환경 설정 완료

---

## 🎯 지금 해야 할 일: Slack 설정

### 단계별 진행

#### 1️⃣ Slack App 생성

1. **웹 브라우저에서 접속**
   - https://api.slack.com 또는 https://docs.slack.dev/ 접속
   - (두 주소 모두 같은 사이트입니다, 정상입니다!)

2. **앱 생성**
   - 오른쪽 상단 **"Your Apps"** 클릭
   - **"Create New App"** 버튼 클릭
   - **"From scratch"** 선택
   - **App Name**: `카드뉴스봇` (또는 원하는 이름)
   - **Workspace**: 사용 중인 Slack 워크스페이스 선택
   - **"Create App"** 클릭

#### 2️⃣ Bot Token 발급

1. **OAuth & Permissions 메뉴**
   - 왼쪽 메뉴에서 **"OAuth & Permissions"** 클릭

2. **권한 추가**
   - **"Bot Token Scopes"** 섹션에서 **"Add an OAuth Scope"** 클릭
   - 다음 권한들을 하나씩 추가:
     - `chat:write` (메시지 전송)
     - `files:write` (파일 업로드)
     - `reactions:read` (이모지 반응 읽기)
     - `channels:read` (채널 정보 읽기)
     - `channels:history` (채널 메시지 읽기)

3. **앱 설치**
   - 페이지 상단으로 스크롤
   - **"Install to Workspace"** 버튼 클릭
   - 권한 확인 창에서 **"Allow"** 클릭

4. **Bot Token 복사**
   - **"Bot User OAuth Token"** 섹션에서 토큰 확인
   - 토큰이 `xoxb-`로 시작하는지 확인
   - **"Copy"** 버튼 클릭하여 복사
   - ⚠️ **이 토큰을 메모장에 임시 저장하세요!**

#### 3️⃣ Socket Mode 설정 (이모지 반응 감지용)

1. **Socket Mode 활성화**
   - 왼쪽 메뉴에서 **"Socket Mode"** 클릭
   - **"Enable Socket Mode"** 토글을 **ON**으로 변경

2. **App Token 생성**
   - **"Create Token"** 버튼 클릭
   - 토큰 이름 입력: `cardnews-socket-token`
   - **"Generate"** 클릭

3. **App Token 복사**
   - **App-Level Token** 복사 (토큰이 `xapp-`로 시작)
   - ⚠️ **이 토큰도 메모장에 임시 저장하세요!**

#### 4️⃣ Events API 설정 (선택사항, 카드뉴스 자동 생성용)

1. **Event Subscriptions 활성화**
   - 왼쪽 메뉴에서 **"Event Subscriptions"** 클릭
   - **"Enable Events"** 토글을 **ON**으로 변경

2. **Bot Events 추가**
   - **"Subscribe to bot events"** 섹션에서
   - **"Add Bot User Event"** 클릭
   - `reaction_added` 추가 (이모지 반응 감지)

#### 5️⃣ 채널에 봇 초대

1. **Slack 앱에서 채널 열기**
   - 사용할 채널 열기 (예: #경영보고)

2. **봇 초대**
   - 채널에서 다음 명령어 입력:
   ```
   /invite @카드뉴스봇
   ```
   (실제 앱 이름으로 변경)

   또는
   - 채널명 클릭 → **"Integrations"** 탭
   - **"Add apps"** 클릭
   - 앱 이름 검색하여 추가

---

## 📝 .env 파일 생성

### 1. 파일 생성

터미널에서:
```bash
cd "/Volumes/Samsung USB/cardnews"
touch .env
```

### 2. 파일 내용 입력

`.env` 파일을 열고 다음 내용 입력:

```env
SLACK_BOT_TOKEN=xoxb-여기에-복사한-토큰-붙여넣기
SLACK_APP_TOKEN=xapp-여기에-복사한-토큰-붙여넣기
```

**⚠️ 중요:**
- `xoxb-`로 시작하는 토큰을 `SLACK_BOT_TOKEN`에 입력
- `xapp-`로 시작하는 토큰을 `SLACK_APP_TOKEN`에 입력
- 따옴표 없이 입력!

---

## ⚙️ config.py 확인

`config.py` 파일을 열어서:

```python
SLACK_CHANNEL = '#경영보고'  # 실제 채널명으로 변경
```

**채널명 변경 방법:**
- `#경영보고`를 실제 사용할 채널명으로 변경
- 예: `#general`, `#news`, `#경영기획` 등
- `#` 기호는 유지!

---

## ✅ 설정 완료 체크리스트

- [ ] Slack App 생성 완료
- [ ] Bot Token 발급 및 복사 완료
- [ ] Socket Mode 활성화 및 App Token 발급 완료
- [ ] 권한 설정 완료 (chat:write, files:write 등)
- [ ] 채널에 봇 초대 완료
- [ ] .env 파일 생성 및 토큰 입력 완료
- [ ] config.py에서 채널명 확인 완료

---

## 🧪 테스트

설정이 완료되면:

```bash
# 가상 환경 활성화
source venv/bin/activate

# Slack 연결 테스트
python3 step3_slack_sender.py
```

**성공 메시지:**
```
✅ Slack 연결 성공!
   봇 이름: 카드뉴스봇
```

---

## 📚 더 자세한 설명

- **SLACK_SETUP_GUIDE.md** - 단계별 상세 가이드
- **QUICK_START.md** - 빠른 시작 가이드

---

## 🆘 문제 발생 시

- **"invalid_auth"** → 토큰이 잘못되었거나 만료됨
- **"channel_not_found"** → 채널명 확인 또는 봇 초대 확인
- **"missing_scope"** → 권한 설정 확인

**TROUBLESHOOTING.md** 파일 참고!

