# ✅ 설치 완료!

## 🎉 라이브러리 설치가 완료되었습니다!

### 다음 단계

1. **가상 환경 활성화** (매번 실행 전 필요)
   ```bash
   source venv/bin/activate
   ```
   
   프롬프트에 `(venv)`가 보이면 성공!

2. **테스트 실행**
   ```bash
   python3 step1_news_collector.py
   ```

3. **Slack 설정** (아직 안 했다면)
   - `SLACK_SETUP_GUIDE.md` 파일 참고

---

## 💡 가상 환경 사용법

### 활성화
```bash
source venv/bin/activate
```

### 비활성화
```bash
deactivate
```

### 빠른 활성화 (스크립트 사용)
```bash
source activate_venv.sh
```

---

## ⚠️ 중요 사항

- **매번 실행 전에 가상 환경을 활성화해야 합니다!**
- 가상 환경이 활성화되지 않으면 `ModuleNotFoundError` 오류가 발생합니다.
- 프롬프트에 `(venv)`가 보이면 활성화된 상태입니다.

---

## 📋 다음 할 일

1. ✅ Python 설치 확인
2. ✅ 라이브러리 설치 완료
3. ⬜ Slack 설정 (SLACK_SETUP_GUIDE.md 참고)
4. ⬜ .env 파일 생성
5. ⬜ 테스트 실행

---

## 🆘 문제 발생 시

- **"ModuleNotFoundError"** → 가상 환경 활성화 확인
- **"command not found"** → `source venv/bin/activate` 실행
- 기타 문제 → `TROUBLESHOOTING.md` 참고

