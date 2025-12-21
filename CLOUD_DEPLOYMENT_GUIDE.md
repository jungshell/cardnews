# 클라우드 배포 가이드 - PythonAnywhere & Railway

시스템이 꺼져있어도 실행되도록 클라우드에 배포하는 방법입니다.

---

## 🐍 PythonAnywhere 설정 가이드

### 1. 계정 생성
1. https://www.pythonanywhere.com 접속
2. "Sign up for free" 클릭
3. 무료 계정 생성 (Beginner 계정)

### 2. 파일 업로드

#### 방법 A: 웹 인터페이스 사용
1. **Files** 탭 클릭
2. `home/yourusername/` 디렉토리로 이동
3. **Upload a file** 클릭하여 다음 파일들 업로드:
   - `daily_fetch.py`
   - `send_slack_notification.sh` (또는 Python 스크립트로 변환)
   - `.env` 파일 (API 키 포함)
   - `requirements.txt`

#### 방법 B: Git 사용 (권장)
```bash
# PythonAnywhere Bash 콘솔에서
cd ~
git clone https://github.com/yourusername/cardnews_2.git
# 또는 직접 파일 복사
```

### 3. 가상환경 설정

PythonAnywhere Bash 콘솔에서:
```bash
cd ~/cardnews_2  # 또는 프로젝트 디렉토리
python3.10 -m venv venv
source venv/bin/activate
pip install --upgrade pip
pip install -r requirements.txt
```

### 4. 환경 변수 설정

#### 방법 A: .env 파일 사용
```bash
# .env 파일을 home 디렉토리에 업로드
# 또는 직접 생성
nano ~/.env
```

`.env` 파일 내용:
```
GEMINI_API_KEY_1=your_key_1
GEMINI_API_KEY_2=your_key_2
NAVER_CLIENT_ID=your_naver_id
NAVER_CLIENT_SECRET=your_naver_secret
SLACK_WEBHOOK_URL=your_webhook_url
TEST_MODE=False
```

#### 방법 B: PythonAnywhere 환경 변수 설정
1. **Web** 탭 → **Environment variables** 섹션
2. 각 환경 변수 추가:
   - `GEMINI_API_KEY_1`
   - `GEMINI_API_KEY_2`
   - `NAVER_CLIENT_ID`
   - `NAVER_CLIENT_SECRET`
   - `SLACK_WEBHOOK_URL`

### 5. 스케줄 작업 설정

#### 방법 A: Tasks 탭 사용 (권장)
1. **Tasks** 탭 클릭
2. **Create a new task** 클릭
3. 설정:
   - **Command**: 
     ```bash
     cd ~/cardnews_2 && source venv/bin/activate && python daily_fetch.py
     ```
   - **Hour**: `8` (오전 8시)
   - **Minute**: `55` (55분)
   - **Enabled**: 체크

4. 알림 전송 작업도 추가:
   - **Command**: 
     ```bash
     cd ~/cardnews_2 && source venv/bin/activate && python daily_fetch.py slack-only
     ```
   - **Hour**: `9` (오전 9시)
   - **Minute**: `0` (0분)
   - **Enabled**: 체크

#### 방법 B: crontab 사용
Bash 콘솔에서:
```bash
crontab -e
```

다음 내용 추가:
```cron
55 8 * * * cd ~/cardnews_2 && source venv/bin/activate && python daily_fetch.py >> ~/logs/daily_fetch.log 2>&1
0 9 * * * cd ~/cardnews_2 && source venv/bin/activate && python daily_fetch.py slack-only >> ~/logs/slack_notification.log 2>&1
```

### 6. 로그 디렉토리 생성
```bash
mkdir -p ~/logs
```

### 7. 테스트

Bash 콘솔에서 수동 실행:
```bash
cd ~/cardnews_2
source venv/bin/activate
python daily_fetch.py slack-only
```

### 8. 로그 확인
```bash
# 크롤링 로그
cat ~/logs/daily_fetch.log

# 알림 로그
cat ~/logs/slack_notification.log
```

### ⚠️ PythonAnywhere 제한사항
- **무료 계정**: CPU 시간 제한 (하루 100초)
- **무료 계정**: 외부 웹사이트 접근 제한 (화이트리스트 필요)
- **무료 계정**: 항상 켜져있지 않음 (요청 시만 활성화)

**해결책**: 
- 유료 계정 ($5/월)으로 업그레이드
- 또는 Railway 사용 (권장)

---

## 🚂 Railway 배포 가이드

Railway는 더 유연하고 강력한 옵션입니다.

### 1. 계정 생성
1. https://railway.app 접속
2. GitHub 계정으로 로그인
3. 무료 크레딧 $5 제공 (매월)

### 2. 프로젝트 생성

#### 방법 A: GitHub에서 배포 (권장)
1. 프로젝트를 GitHub에 푸시
2. Railway 대시보드에서 **New Project** 클릭
3. **Deploy from GitHub repo** 선택
4. 저장소 선택

#### 방법 B: 직접 배포
1. Railway 대시보드에서 **New Project** 클릭
2. **Empty Project** 선택
3. **Add Service** → **GitHub Repo** 선택

### 3. Railway 설정 파일 생성

프로젝트 루트에 `railway.json` 또는 `Procfile` 생성:

#### Procfile (권장)
```
worker: python daily_fetch.py
```

또는 스케줄러 사용을 위해 `railway.json`:
```json
{
  "$schema": "https://railway.app/railway.schema.json",
  "build": {
    "builder": "NIXPACKS"
  },
  "deploy": {
    "startCommand": "python daily_fetch.py",
    "restartPolicyType": "ON_FAILURE",
    "restartPolicyMaxRetries": 10
  }
}
```

### 4. 환경 변수 설정

Railway 대시보드에서:
1. 프로젝트 → **Variables** 탭
2. 다음 환경 변수 추가:
   - `GEMINI_API_KEY_1`
   - `GEMINI_API_KEY_2`
   - `NAVER_CLIENT_ID`
   - `NAVER_CLIENT_SECRET`
   - `SLACK_WEBHOOK_URL`
   - `TEST_MODE=False`

### 5. 스케줄 작업 설정

Railway는 **Cron Jobs** 기능을 제공합니다:

#### 방법 A: Railway Cron Jobs (유료 기능)
1. 프로젝트 → **Cron Jobs** 탭
2. **Add Cron Job** 클릭
3. 설정:
   - **Schedule**: `55 8 * * *` (매일 오전 8시 55분)
   - **Command**: `python daily_fetch.py`
4. 알림 작업도 추가:
   - **Schedule**: `0 9 * * *` (매일 오전 9시)
   - **Command**: `python daily_fetch.py slack-only`

#### 방법 B: 외부 Cron 서비스 사용 (무료)
**Cron-job.org** 또는 **EasyCron** 사용:

1. https://cron-job.org 접속 (무료)
2. 계정 생성
3. **Create cronjob** 클릭
4. 설정:
   - **Title**: Cardnews Daily Fetch
   - **URL**: Railway에서 제공하는 HTTP 엔드포인트 (필요시 생성)
   - **Schedule**: `55 8 * * *`
5. Railway에 HTTP 엔드포인트 추가 필요

#### 방법 C: Python 스크립트로 스케줄링 (권장)
`daily_fetch_scheduler.py` 파일 생성:

```python
import schedule
import time
import subprocess
import os
from datetime import datetime

def run_daily_fetch():
    """크롤링 실행"""
    print(f"[{datetime.now()}] 크롤링 시작...")
    subprocess.run(["python", "daily_fetch.py"], cwd=os.path.dirname(__file__))

def run_slack_notification():
    """알림 전송"""
    print(f"[{datetime.now()}] 알림 전송...")
    subprocess.run(["python", "daily_fetch.py", "slack-only"], cwd=os.path.dirname(__file__))

# 스케줄 설정
schedule.every().day.at("08:55").do(run_daily_fetch)
schedule.every().day.at("09:00").do(run_slack_notification)

if __name__ == "__main__":
    print("스케줄러 시작...")
    while True:
        schedule.run_pending()
        time.sleep(60)  # 1분마다 확인
```

`Procfile` 수정:
```
worker: python daily_fetch_scheduler.py
```

`requirements.txt`에 추가:
```
schedule
```

### 6. 배포 및 실행

Railway는 자동으로 배포합니다:
1. GitHub에 푸시하면 자동 배포
2. 또는 Railway CLI 사용:
   ```bash
   railway login
   railway init
   railway up
   ```

### 7. 로그 확인

Railway 대시보드에서:
1. 프로젝트 → **Deployments** 탭
2. 최신 배포 클릭
3. **Logs** 탭에서 실시간 로그 확인

### 8. 모니터링

Railway는 다음을 제공합니다:
- 실시간 로그
- 리소스 사용량 모니터링
- 자동 재시작
- 알림 설정

---

## 📊 비교표

| 기능 | PythonAnywhere | Railway |
|------|----------------|---------|
| 무료 티어 | ✅ 있음 (제한적) | ✅ 있음 ($5/월 크레딧) |
| 항상 켜져있음 | ❌ (무료) | ✅ |
| 외부 접근 | ⚠️ 제한적 (무료) | ✅ |
| 스케줄링 | ✅ Tasks 탭 | ⚠️ 유료 또는 외부 서비스 |
| 로그 | ✅ | ✅ |
| 배포 난이도 | ⭐⭐ 쉬움 | ⭐⭐⭐ 보통 |
| 추천도 | ⭐⭐⭐ | ⭐⭐⭐⭐⭐ |

---

## 🎯 추천 방법

### 예산이 없다면:
1. **PythonAnywhere 무료 계정** + **외부 Cron 서비스** (cron-job.org)
   - PythonAnywhere에서 스크립트 실행
   - cron-job.org에서 HTTP 요청으로 트리거

### 예산이 있다면 ($5-10/월):
1. **Railway** (가장 추천)
   - 항상 켜져있음
   - 자동 배포
   - 좋은 모니터링

2. **PythonAnywhere 유료 계정** ($5/월)
   - 간단한 설정
   - Tasks 탭으로 스케줄링

### 완전 무료로 하려면:
1. **Railway 무료 크레딧** + **Python 스크립트 스케줄링**
   - `schedule` 라이브러리 사용
   - 항상 실행되는 worker 프로세스

---

## 🔧 문제 해결

### PythonAnywhere
- **외부 접근 차단**: 화이트리스트에 도메인 추가 필요
- **CPU 시간 초과**: 유료 계정으로 업그레이드
- **로그 확인**: `~/logs/` 디렉토리 확인

### Railway
- **배포 실패**: 로그 확인, 환경 변수 확인
- **스케줄 작동 안 함**: Cron 설정 확인 또는 Python 스케줄러 사용
- **비용 초과**: 사용량 모니터링, 필요시 유료 플랜

---

## 📝 다음 단계

1. 선택한 플랫폼으로 계정 생성
2. 파일 업로드/배포
3. 환경 변수 설정
4. 스케줄 작업 설정
5. 테스트 실행
6. 로그 확인 및 모니터링

추가 도움이 필요하면 알려주세요!

