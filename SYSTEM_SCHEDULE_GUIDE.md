# 시스템이 꺼져있어도 실행되도록 설정하는 방법

## ⚠️ 중요 사항

**Mac이 완전히 꺼져있으면 어떤 방법도 작동하지 않습니다.** 하지만 다음 방법들을 사용할 수 있습니다:

## 방법 1: Mac을 항상 켜두기 (가장 간단)

### 설정 방법:
1. **시스템 설정** → **에너지 절약** (또는 **배터리**) 열기
2. **전원 어댑터 연결 시**:
   - "컴퓨터가 잠자기 모드로 전환되지 않도록 방지" 체크
   - "디스플레이 끄기"는 설정 가능 (화면만 꺼짐)
3. **배터리 사용 시**:
   - 가능하면 전원 어댑터 연결 권장

### 장점:
- 설정이 간단함
- 추가 소프트웨어 불필요
- launchd가 정상 작동

### 단점:
- 전력 소비 증가
- Mac이 항상 켜져있어야 함

---

## 방법 2: 클라우드 서버 사용 (권장)

### 옵션 A: 무료 클라우드 서비스

#### 1. **Heroku** (무료 티어 제한적)
```bash
# Heroku CLI 설치 후
heroku create cardnews-scheduler
git push heroku main
# Heroku Scheduler 애드온 사용
```

#### 2. **PythonAnywhere** (무료)
- 웹 인터페이스에서 스케줄 설정
- 매일 특정 시간에 Python 스크립트 실행

#### 3. **Google Cloud Functions** (무료 티어 있음)
- Cloud Scheduler로 매일 실행
- Functions는 실행 시간에만 과금

#### 4. **AWS Lambda** (무료 티어 있음)
- EventBridge로 스케줄 설정
- 실행 시간에만 과금

### 옵션 B: 저렴한 VPS 서버

#### 1. **DigitalOcean** ($5/월)
- Ubuntu 서버
- crontab 사용 가능

#### 2. **Linode** ($5/월)
- Linux 서버
- crontab 사용 가능

#### 3. **AWS EC2 t2.micro** (무료 티어 1년)
- Linux 서버
- crontab 사용 가능

### 장점:
- 시스템이 항상 켜져있음
- Mac이 꺼져있어도 작동
- 안정적

### 단점:
- 추가 비용 (일부 무료)
- 코드 배포 필요

---

## 방법 3: Mac 잠자기 모드에서 깨우기

### 설정 방법:
1. **시스템 설정** → **에너지 절약**
2. **"네트워크 접근 시 깨우기"** 활성화
3. launchd가 스케줄 시간에 Mac을 깨울 수 있도록 설정

### launchd plist 수정:
```xml
<key>KeepAlive</key>
<dict>
    <key>NetworkState</key>
    <true/>
</dict>
```

### 장점:
- 전력 절약
- 필요할 때만 깨어남

### 단점:
- 완전히 꺼져있으면 작동 안 함
- 네트워크 연결 필요

---

## 방법 4: 다른 항상 켜져있는 기기 사용

### 옵션:
1. **라즈베리파이** ($35~)
   - 저전력
   - 24시간 작동 가능
   - crontab 사용

2. **NAS (시놀로지, QNAP 등)**
   - 이미 있다면 활용
   - Task Scheduler 사용

3. **다른 Mac/PC**
   - 항상 켜져있는 다른 컴퓨터
   - 동일한 스크립트 실행

---

## 현재 설정 확인

현재 launchd가 등록되어 있습니다:
```bash
launchctl list | grep cardnews
```

등록된 작업:
- `com.cardnews.dailyfetch` - 크롤링 (매일 9시)
- `com.cardnews.workflow` - 워크플로우

---

## 추천 방법

**가장 실용적인 방법:**
1. **단기**: Mac을 항상 켜두기 (방법 1)
2. **장기**: PythonAnywhere 또는 AWS Lambda 사용 (방법 2)

**비용을 들이고 싶지 않다면:**
- Mac을 항상 켜두기
- 또는 라즈베리파이 구매 ($35)

---

## 테스트 방법

스크립트가 제대로 실행되는지 확인:
```bash
# 수동 실행
bash "/Volumes/Samsung USB/cardnews_2/send_slack_notification.sh"

# 로그 확인
cat /tmp/slack_notification_cardnews_2.log
cat /tmp/daily_fetch_cardnews_2.log
```

---

## 문제 해결

### 알림이 오지 않는 경우:
1. 로그 파일 확인: `/tmp/slack_notification_cardnews_2.log`
2. launchd 상태 확인: `launchctl list | grep cardnews`
3. Mac이 켜져있는지 확인
4. 수동 실행 테스트

### launchd 재등록:
```bash
# 제거
launchctl unload ~/Library/LaunchAgents/com.cardnews.dailyfetch.plist

# 재등록
launchctl load ~/Library/LaunchAgents/com.cardnews.dailyfetch.plist
```

