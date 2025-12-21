"""카드뉴스 생성 테스트 스크립트"""
import os
import sys
from dotenv import load_dotenv

# 환경 변수 로드
BASE_DIR = os.path.dirname(__file__)
env_path = os.path.join(BASE_DIR, ".env")
load_dotenv(env_path, override=True)

GROQ_API_KEY = os.getenv("GROQ_API_KEY", "").strip()

# app.py의 함수들을 import
sys.path.insert(0, BASE_DIR)
from app import summarize_news, generate_cardnews_with_groq, generate_enhanced_cardnews_template

# 테스트용 샘플 기사
test_title = "남서울대 JOBGO 인턴십, '산·학 협력 창업성장캠프' 최우수상 등 수상"
test_description = """남서울대학교(총장 이정우) JOBGO 인턴십 학생들이 충남콘텐츠진흥원이 주최한 '2025 산·학 협력 창업성장캠프'에서 최우수상과 우수상을 수상했다고 10일 밝혔다.

이번 캠프는 충남콘텐츠진흥원이 주최하고, 남서울대학교가 협력하여 진행된 프로그램으로, 학생들의 창업 역량 강화와 산학협력 활성화를 목적으로 했다.

JOBGO 인턴십 학생들은 학교 기업 활동을 통해 창업 아이디어를 발전시켜 왔으며, 이번 캠프에서 그 성과를 인정받았다."""

print("=" * 60)
print("카드뉴스 생성 테스트")
print("=" * 60)
print(f"\n1. GROQ_API_KEY 확인:")
print(f"   - 설정 여부: {'✅ 설정됨' if GROQ_API_KEY else '❌ 설정 안 됨'}")
print(f"   - 키 길이: {len(GROQ_API_KEY)}자")
if GROQ_API_KEY:
    print(f"   - 키 앞 10자: {GROQ_API_KEY[:10]}...")

print(f"\n2. 테스트 기사:")
print(f"   - 제목: {test_title}")
print(f"   - 내용 길이: {len(test_description)}자")

print(f"\n3. generate_cardnews_with_groq 테스트:")
try:
    groq_result = generate_cardnews_with_groq(test_description, test_title)
    if groq_result:
        print(f"   ✅ 성공: {len(groq_result)}자 생성")
        print(f"   앞 200자: {groq_result[:200]}...")
    else:
        print(f"   ❌ 실패: None 반환")
except Exception as e:
    print(f"   ❌ 오류 발생: {e}")
    import traceback
    traceback.print_exc()

print(f"\n4. summarize_news 테스트:")
try:
    result = summarize_news(test_description, test_title)
    print(f"   ✅ 성공: {len(result)}자 생성")
    print(f"   반환 타입: {type(result)}")
    print(f"   앞 200자: {result[:200]}...")
except Exception as e:
    print(f"   ❌ 오류 발생: {e}")
    import traceback
    traceback.print_exc()

print(f"\n5. generate_enhanced_cardnews_template 테스트:")
try:
    template_result = generate_enhanced_cardnews_template(test_description, test_title)
    print(f"   ✅ 성공: {len(template_result)}자 생성")
    print(f"   앞 200자: {template_result[:200]}...")
except Exception as e:
    print(f"   ❌ 오류 발생: {e}")
    import traceback
    traceback.print_exc()

print("\n" + "=" * 60)
print("테스트 완료")
print("=" * 60)








