# Slack `/cardnews` 명령어 설정 가이드

## 1단계: Slack App 생성

1. **Slack API 웹사이트 접속**
   - https://api.slack.com/apps 접속
   - "Create New App" 클릭
   - "From scratch" 선택

2. **앱 정보 입력**
   - App Name: `Cardnews Bot` (원하는 이름)
   - Pick a workspace: 본인의 워크스페이스 선택
   - "Create App" 클릭

## 2단계: Slash Command 등록

1. **왼쪽 메뉴에서 "Slash Commands" 클릭**
   - Features → Slash Commands

2. **"Create New Command" 클릭**

3. **명령어 정보 입력**
   - Command: `/cardnews`
   - Short Description: `오늘의 추천 기사로 카드뉴스 문구 생성`
   - Usage Hint: `기사번호 (예: 1, 2, 3)`

4. **Request URL 설정**
   - 로컬 테스트: `http://localhost:8000/slack/cardnews` (임시)
   - 실제 사용: ngrok 등으로 공개 URL 생성 후 설정
   - 나중에 실제 URL로 변경 예정

5. **"Save" 클릭**

## 3단계: OAuth & Permissions 설정

1. **왼쪽 메뉴에서 "OAuth & Permissions" 클릭**

2. **Scopes 섹션에서 "Bot Token Scopes" 추가**
   - `commands` (자동 추가됨)
   - `chat:write` (메시지 전송용)

3. **"Install to Workspace" 클릭**
   - 권한 승인 후 "Bot User OAuth Token"이 생성됨
   - 이 토큰은 나중에 필요할 수 있으니 복사해두기 (지금은 Webhook만 사용)

## 3-1단계: Interactive Components 설정 (버튼 클릭 기능)

1. **왼쪽 메뉴에서 "Interactivity & Shortcuts" 클릭**

2. **"Interactivity" 토글을 ON으로 설정**

3. **Request URL 설정**
   - ngrok URL을 사용: `https://xxxxx.ngrok.io/slack/interactive`
   - (xxxxx 부분을 실제 ngrok URL로 교체)

4. **"Save Changes" 클릭**

## 4단계: 봇 서버 실행 (로컬 테스트)

### 4-1. 로컬에서 서버 실행

```bash
cd "/Volumes/Samsung USB/cardnews_2"
source venv/bin/activate
python slack_cardnews_bot.py
```

서버가 `http://localhost:8000`에서 실행됩니다.

### 4-2. ngrok으로 공개 URL 생성 (외부 접근용)

1. **ngrok 설치** (없는 경우)
   ```bash
   brew install ngrok
   ```

2. **ngrok 실행**
   ```bash
   ngrok http 8000
   ```

3. **Forwarding URL 복사**
   - 예: `https://xxxxx.ngrok.io`
   - 이 URL을 Slack App의 Request URL로 설정

### 4-3. Slack App Request URL 업데이트

1. Slack API 웹사이트 → 본인의 App → Slash Commands
2. `/cardnews` 명령어 편집
3. Request URL을 `https://xxxxx.ngrok.io/slack/cardnews`로 변경
4. "Save" 클릭

## 5단계: 테스트

1. **Slack 워크스페이스에서 테스트**
   ```
   /cardnews 1
   ```

2. **응답 확인**
   - 기사 제목, 링크, 요약, 카드뉴스 문구가 슬랙에 표시되어야 함

## 6단계: 서버를 항상 실행하도록 설정 (선택사항)

### 방법 1: launchd 사용 (맥)

```bash
# plist 파일 생성 (예시)
cat > ~/Library/LaunchAgents/com.cardnews.slackbot.plist << EOF
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0">
<dict>
    <key>Label</key>
    <string>com.cardnews.slackbot</string>
    <key>ProgramArguments</key>
    <array>
        <string>/Volumes/Samsung USB/cardnews_2/venv/bin/python</string>
        <string>/Volumes/Samsung USB/cardnews_2/slack_cardnews_bot.py</string>
    </array>
    <key>WorkingDirectory</key>
    <string>/Volumes/Samsung USB/cardnews_2</string>
    <key>RunAtLoad</key>
    <true/>
    <key>KeepAlive</key>
    <true/>
    <key>StandardOutPath</key>
    <string>/tmp/slack_cardnews_bot.log</string>
    <key>StandardErrorPath</key>
    <string>/tmp/slack_cardnews_bot.log</string>
</dict>
</plist>
EOF

# 등록
launchctl load ~/Library/LaunchAgents/com.cardnews.slackbot.plist
```

### 방법 2: 간단한 스크립트로 백그라운드 실행

```bash
nohup python slack_cardnews_bot.py > /tmp/slack_cardnews_bot.log 2>&1 &
```

## 문제 해결

### "Request URL verification failed"
- ngrok이 실행 중인지 확인
- Request URL이 정확한지 확인 (`/slack/cardnews` 포함)

### "No data found"
- `data/daily_recommendations.json` 파일이 있는지 확인
- 오늘 아침 크롤링이 완료되었는지 확인

### "Gemini API 오류"
- `.env` 파일에 `GEMINI_API_KEY`가 설정되어 있는지 확인
- 여러 키가 있다면 `GEMINI_API_KEY_2`, `GEMINI_API_KEY_3`, `GEMINI_API_KEY_4`도 확인

## 다음 단계

- 버튼 클릭 이벤트 처리 (Interactive Components)
- 이미지 생성 기능 추가
- 에러 처리 개선

