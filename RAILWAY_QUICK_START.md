# Railway 빠른 시작 가이드 (가장 추천)

## 🎯 목표
시스템이 꺼져있어도 매일 자동으로 크롤링과 알림이 실행되도록 설정

## ⏱️ 소요 시간
약 30분

## 📋 준비물
- GitHub 계정
- Railway 계정 (GitHub로 가입)

---

## 🚀 단계별 설정

### 1단계: GitHub에 코드 업로드 (5분)

#### 방법 A: 새 저장소 생성
1. GitHub.com 접속
2. **New repository** 클릭
3. 저장소 이름: `cardnews_2` (또는 원하는 이름)
4. **Create repository** 클릭
5. 로컬에서 실행:
   ```bash
   cd "/Volumes/Samsung USB/cardnews_2"
   git init
   git add .
   git commit -m "Initial commit"
   git branch -M main
   git remote add origin https://github.com/yourusername/cardnews_2.git
   git push -u origin main
   ```

#### 방법 B: 기존 저장소 사용
이미 GitHub에 저장소가 있다면:
```bash
cd "/Volumes/Samsung USB/cardnews_2"
git add .
git commit -m "Add Railway scheduler"
git push
```

### 2단계: Railway 계정 생성 (2분)

1. https://railway.app 접속
2. **Login** 클릭
3. **GitHub**로 로그인
4. 권한 승인

### 3단계: Railway 프로젝트 생성 (3분)

1. Railway 대시보드에서 **New Project** 클릭
2. **Deploy from GitHub repo** 선택
3. 방금 업로드한 저장소 선택
4. 자동으로 배포 시작됨

### 4단계: 환경 변수 설정 (5분)

1. Railway 프로젝트에서 **Variables** 탭 클릭
2. 다음 환경 변수 추가:

```
GEMINI_API_KEY_1=your_key_1
GEMINI_API_KEY_2=your_key_2
NAVER_CLIENT_ID=your_naver_id
NAVER_CLIENT_SECRET=your_naver_secret
SLACK_WEBHOOK_URL=your_webhook_url
TEST_MODE=False
```

**주의**: `.env` 파일의 내용을 그대로 복사해서 추가하세요.

### 5단계: Procfile 생성 (2분)

프로젝트 루트에 `Procfile` 파일 생성 (확장자 없음):

```
worker: python daily_fetch_scheduler.py
```

GitHub에 푸시:
```bash
git add Procfile
git commit -m "Add Procfile for Railway"
git push
```

Railway가 자동으로 재배포합니다.

### 6단계: requirements.txt 확인 (2분)

`requirements.txt`에 다음이 있는지 확인:
```
schedule
```

없으면 추가:
```bash
echo "schedule" >> requirements.txt
git add requirements.txt
git commit -m "Add schedule library"
git push
```

### 7단계: 테스트 (5분)

1. Railway 대시보드에서 **Deployments** 탭 클릭
2. 최신 배포 클릭
3. **Logs** 탭에서 로그 확인
4. 다음 메시지가 보이면 성공:
   ```
   🚀 카드뉴스 스케줄러 시작
   스케줄러 실행 중...
   ```

### 8단계: 시간대 확인 (3분)

Railway는 UTC 시간을 사용합니다. 한국 시간으로 조정하려면:

1. `daily_fetch_scheduler.py` 파일 열기
2. 시간 확인:
   - 한국 08:55 = UTC 23:55 (전날)
   - 한국 09:00 = UTC 00:00

필요시 수정:
```python
# 한국 시간 기준
schedule.every().day.at("08:55").do(run_daily_fetch)
schedule.every().day.at("09:00").do(run_slack_notification)
```

그리고 Railway의 타임존을 한국 시간으로 설정하거나, UTC 시간을 그대로 사용하세요.

---

## ✅ 완료!

이제 시스템이 꺼져있어도 매일 자동으로:
- 08:55에 크롤링 실행
- 09:00에 알림 전송

## 📊 모니터링

Railway 대시보드에서:
- **Logs**: 실시간 로그 확인
- **Metrics**: 리소스 사용량 확인
- **Deployments**: 배포 이력 확인

## 🔧 문제 해결

### 배포 실패
- 로그 확인: **Deployments** → 최신 배포 → **Logs**
- 환경 변수 확인: **Variables** 탭
- `requirements.txt` 확인

### 스케줄이 작동하지 않음
- 로그에서 "스케줄러 시작" 메시지 확인
- 시간대 확인 (UTC vs 한국 시간)
- `daily_fetch_scheduler.py` 파일 확인

### 비용 걱정
- Railway는 매월 $5 무료 크레딧 제공
- 스케줄링 작업은 매우 적은 리소스 사용
- $5로 충분히 사용 가능

## 💡 팁

1. **로그 확인**: 매일 아침 로그를 확인하여 정상 작동 여부 확인
2. **알림 설정**: Railway에서 알림 설정하여 오류 발생 시 이메일 받기
3. **백업**: GitHub에 코드가 있으므로 언제든 복구 가능

---

## 🎉 성공!

이제 시스템이 꺼져있어도 자동으로 작동합니다!

추가 도움이 필요하면 알려주세요.

