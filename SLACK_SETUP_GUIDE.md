# Slack 설정 가이드 - 상세 설명

## 📋 목차
1. Slack App 생성
2. Bot Token 발급
3. 권한 설정
4. Events API 설정
5. 채널에 봇 초대
6. 환경변수 설정

---

## 1단계: Slack App 생성

### 1-1. Slack API 웹사이트 접속
1. 웹 브라우저에서 https://api.slack.com 접속
2. 오른쪽 상단 **"Your Apps"** 클릭
3. **"Create New App"** 버튼 클릭

### 1-2. App 생성
1. **"From scratch"** 선택
2. **App Name** 입력 (예: "카드뉴스봇")
3. **Workspace** 선택 (사용 중인 Slack 워크스페이스)
4. **"Create App"** 버튼 클릭

---

## 2단계: Bot Token 발급

### 2-1. OAuth & Permissions 메뉴
1. 왼쪽 메뉴에서 **"OAuth & Permissions"** 클릭

### 2-2. Bot Token Scopes 추가
아래 **"Scopes"** 섹션의 **"Bot Token Scopes"**에서 다음 권한 추가:

**필수 권한:**
- `chat:write` - 메시지 전송
- `files:write` - 파일 업로드
- `reactions:read` - 이모지 반응 읽기
- `channels:read` - 채널 정보 읽기
- `channels:history` - 채널 메시지 읽기

**추가 방법:**
1. **"Add an OAuth Scope"** 버튼 클릭
2. 위 권한들을 하나씩 검색하여 추가

### 2-3. App 설치
1. 페이지 상단으로 스크롤
2. **"Install to Workspace"** 버튼 클릭
3. 권한 확인 창에서 **"Allow"** 클릭

### 2-4. Bot Token 복사
1. 설치 완료 후 **"Bot User OAuth Token"** 섹션 확인
2. 토큰이 `xoxb-`로 시작하는 것을 확인
3. **"Copy"** 버튼 클릭하여 토큰 복사
4. ⚠️ **이 토큰을 안전하게 보관하세요!**

---

## 3단계: Events API 설정 (이모지 반응 감지용)

### 3-1. Event Subscriptions 활성화
1. 왼쪽 메뉴에서 **"Event Subscriptions"** 클릭
2. **"Enable Events"** 토글을 **ON**으로 변경

### 3-2. Subscribe to bot events
**"Subscribe to bot events"** 섹션에서 다음 이벤트 추가:
- `reaction_added` - 이모지 반응 추가
- `message.channels` - 채널 메시지 (선택사항)

### 3-3. Socket Mode 활성화 (로컬 테스트용)
1. 왼쪽 메뉴에서 **"Socket Mode"** 클릭
2. **"Enable Socket Mode"** 토글을 **ON**으로 변경
3. **"Create Token"** 버튼 클릭
4. 토큰 이름 입력 (예: "cardnews-socket-token")
5. **"Generate"** 클릭
6. **App-Level Token** 복사 (토큰이 `xapp-`로 시작)
7. ⚠️ **이 토큰도 안전하게 보관하세요!**

---

## 4단계: 채널에 봇 초대

### 4-1. Slack 앱에서 채널 열기
1. Slack 데스크톱 앱 또는 웹에서 작업할 채널 열기
2. 채널명 클릭 → **"Integrations"** 탭
3. **"Add apps"** 클릭
4. 방금 만든 앱 이름 검색하여 추가

또는 채널에서 직접:
```
/invite @카드뉴스봇
```
(앱 이름을 실제로 만든 이름으로 변경)

---

## 5단계: 환경변수 설정

### 5-1. .env 파일 생성
프로젝트 폴더(`/Volumes/Samsung USB/cardnews`)에서:

**Mac/Linux:**
```bash
touch .env
```

**Windows:**
- 메모장으로 새 파일 생성
- 파일명: `.env` (확장자 없음)
- 저장 위치: 프로젝트 폴더

### 5-2. .env 파일 내용 작성
`.env` 파일을 열고 다음 내용 입력:

```env
# Slack Bot Token (2단계에서 복사한 토큰)
SLACK_BOT_TOKEN=xoxb-your-bot-token-here

# Slack App Token (3단계에서 복사한 토큰, Socket Mode용)
SLACK_APP_TOKEN=xapp-your-app-token-here

# HuggingFace API Key (선택사항, 이미지 생성 품질 향상용)
# HUGGINGFACE_API_KEY=your-hf-token-here
```

**⚠️ 중요:**
- `xoxb-your-bot-token-here`를 실제 Bot Token으로 변경
- `xapp-your-app-token-here`를 실제 App Token으로 변경
- 토큰 앞뒤에 따옴표 없이 입력

### 5-3. .env 파일 보안
- `.env` 파일은 절대 공유하지 마세요
- Git에 업로드하지 마세요 (이미 .gitignore에 포함됨)

---

## 6단계: 설정 확인

### 6-1. config.py 확인
`config.py` 파일을 열어서 다음 설정 확인:

```python
SLACK_CHANNEL = '#경영보고'  # 실제 채널명으로 변경
SLACK_REACTION_EMOJI = 'white_check_mark'  # 원하는 이모지로 변경
```

**채널명 변경 방법:**
- `#경영보고`를 실제 채널명으로 변경 (예: `#general`, `#news`)
- `#` 기호는 유지

**이모지 변경 방법:**
- `white_check_mark`는 ✅ 이모지
- 다른 이모지 사용 시: https://www.webfx.com/tools/emoji-cheat-sheet/ 참고
- 이모지 이름만 입력 (예: `fire`, `thumbsup`)

---

## ✅ 설정 완료 체크리스트

- [ ] Slack App 생성 완료
- [ ] Bot Token 발급 및 복사 완료
- [ ] 필요한 권한(Scopes) 추가 완료
- [ ] App 설치 완료
- [ ] Socket Mode 활성화 및 App Token 발급 완료
- [ ] 채널에 봇 초대 완료
- [ ] .env 파일 생성 및 토큰 입력 완료
- [ ] config.py에서 채널명 및 이모지 설정 완료

---

## 🧪 테스트 방법

### 테스트 1: Slack 연결 확인
```bash
python3 step3_slack_sender.py
```
- "✅ Slack 연결 성공!" 메시지가 나오면 성공

### 테스트 2: Events API 리스너 실행
```bash
python3 step3_slack_events.py
```
- "Slack Events API 리스너 시작" 메시지가 나오면 성공
- 이 프로그램은 계속 실행되어야 합니다 (백그라운드 실행 권장)

---

## ❓ 문제 해결

### 문제 1: "invalid_auth" 오류
**원인:** Bot Token이 잘못되었거나 만료됨
**해결:**
1. Slack API 웹사이트에서 Bot Token 다시 확인
2. .env 파일의 토큰이 정확한지 확인 (공백, 따옴표 없이)

### 문제 2: "channel_not_found" 오류
**원인:** 채널명이 잘못되었거나 봇이 채널에 없음
**해결:**
1. config.py의 채널명 확인
2. Slack에서 봇을 채널에 초대했는지 확인

### 문제 3: "missing_scope" 오류
**원인:** 필요한 권한이 없음
**해결:**
1. Slack API 웹사이트 → OAuth & Permissions
2. 필요한 권한이 모두 추가되었는지 확인
3. "Reinstall to Workspace" 클릭하여 재설치

### 문제 4: Events API가 작동하지 않음
**원인:** Socket Mode가 활성화되지 않았거나 App Token이 없음
**해결:**
1. Socket Mode가 활성화되었는지 확인
2. App Token이 .env 파일에 올바르게 입력되었는지 확인

---

## 📞 추가 도움

- Slack API 문서: https://api.slack.com/docs
- Slack Bolt Python 문서: https://slack.dev/bolt-python/


