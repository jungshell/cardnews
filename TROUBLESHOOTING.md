# 문제 해결 가이드

## 프로젝트 폴더로 이동 문제

### 문제: 경로 이동이 안 되거나 에러가 발생함

**원인:** 경로에 공백("Samsung USB")이 있어서 따옴표 없이 입력하면 명령어가 잘못 해석됩니다.

### 해결 방법

#### 방법 1: 따옴표 사용 (권장)
```bash
cd "/Volumes/Samsung USB/cardnews"
```

#### 방법 2: 백슬래시로 공백 이스케이프
```bash
cd /Volumes/Samsung\ USB/cardnews
```

#### 방법 3: 탭 자동완성 사용
```bash
cd /Volumes/Samsung[Tab키 누르기]
```
Tab 키를 누르면 자동으로 공백이 이스케이프됩니다.

### 현재 위치 확인
```bash
pwd
```

**정상 결과:**
```
/Volumes/Samsung USB/cardnews
```

### 파일 목록 확인
```bash
ls
```

**정상 결과:** 다음 파일들이 보여야 합니다:
- config.py
- step1_news_collector.py
- step2_news_summarizer.py
- requirements.txt
- 등등...

---

## zsh 관련 메시지가 나오는 경우

터미널에서 다음과 같은 메시지가 나와도 **정상**입니다:
```
The default interactive shell is now zsh.
To update your account to use zsh, please run `chsh -s /bin/zsh`.
```

**이것은 경고가 아닙니다!** 그냥 안내 메시지입니다. 무시하고 진행하세요.

---

## 다른 문제들

### 문제: "command not found: python3"
**해결:**
```bash
python --version  # python3 대신 python 시도
```

또는 Python 설치 확인

### 문제: "No such file or directory"
**해결:**
1. 경로가 정확한지 확인
2. 따옴표 사용 확인
3. `ls "/Volumes/Samsung USB"` 로 상위 폴더 확인

### 문제: "Permission denied"
**해결:**
- Mac: `sudo` 사용 (관리자 권한)
- 파일 권한 확인: `ls -la`

