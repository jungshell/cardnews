# .env 파일 설정 가이드

## ✅ .env 파일이 생성되었습니다!

이제 실제 Slack 토큰을 입력해야 합니다.

---

## 📝 .env 파일 수정 방법

### 방법 1: 텍스트 에디터로 열기

1. 프로젝트 폴더에서 `.env` 파일 찾기
2. 텍스트 에디터로 열기 (메모장, TextEdit, VS Code 등)
3. 다음 내용을 실제 토큰으로 변경:

```env
SLACK_BOT_TOKEN=xoxb-여기에-실제-토큰-붙여넣기
SLACK_APP_TOKEN=xapp-여기에-실제-토큰-붙여넣기
```

### 방법 2: 터미널에서 직접 수정

```bash
nano .env
```

또는

```bash
open -a TextEdit .env
```

---

## 🔑 토큰은 어디서 구하나요?

### Bot Token (xoxb-로 시작)

1. https://api.slack.com 접속
2. "Your Apps" 클릭
3. 만든 앱 선택
4. "OAuth & Permissions" 메뉴 클릭
5. "Bot User OAuth Token" 섹션에서 토큰 복사

### App Token (xapp-로 시작)

1. https://api.slack.com 접속
2. "Your Apps" 클릭
3. 만든 앱 선택
4. "Socket Mode" 메뉴 클릭
5. "App-Level Tokens" 섹션에서 토큰 복사

---

## ⚠️ 중요 사항

1. **따옴표 없이 입력**
   - ❌ 잘못된 예: `SLACK_BOT_TOKEN="xoxb-..."` 
   - ✅ 올바른 예: `SLACK_BOT_TOKEN=xoxb-...`

2. **공백 없이 입력**
   - `=` 앞뒤에 공백 없이

3. **실제 토큰으로 변경**
   - `xoxb-your-token-here` → 실제 토큰으로 변경
   - `xapp-your-token-here` → 실제 토큰으로 변경

---

## ✅ 설정 확인

토큰 입력 후 테스트:

```bash
source venv/bin/activate
python3 step3_slack_sender.py
```

**성공 메시지:**
```
✅ Slack 연결 성공!
   봇 이름: 카드뉴스봇
```

**실패 메시지:**
```
❌ 설정 오류: SLACK_BOT_TOKEN 환경변수가 설정되지 않았습니다.
```
→ .env 파일을 다시 확인하세요!

---

## 📋 체크리스트

- [ ] .env 파일 열기
- [ ] SLACK_BOT_TOKEN에 실제 토큰 입력 (xoxb-로 시작)
- [ ] SLACK_APP_TOKEN에 실제 토큰 입력 (xapp-로 시작)
- [ ] 따옴표 없이 입력 확인
- [ ] 공백 없이 입력 확인
- [ ] 파일 저장
- [ ] 테스트 실행

