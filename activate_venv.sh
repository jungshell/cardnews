#!/bin/bash
# 가상 환경 활성화 스크립트

cd "/Volumes/Samsung USB/cardnews"
source venv/bin/activate

echo "✅ 가상 환경이 활성화되었습니다!"
echo "현재 Python: $(which python3)"
echo ""
echo "이제 다음 명령어를 실행할 수 있습니다:"
echo "  python3 step1_news_collector.py"
echo ""
echo "가상 환경을 비활성화하려면: deactivate"

