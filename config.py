"""
설정 파일
키워드, RSS 피드 URL, 저장 경로 등을 관리합니다.
"""

# 검색할 뉴스 키워드 리스트
NEWS_KEYWORDS = [
    '충남콘텐츠진흥원',
    '천안 스타트업타운',
    '김곡미 원장',
    '원장 김곡미',
]

# RSS 피드 URL 리스트
RSS_FEEDS = {
    # 네이버
    '네이버_경제': 'https://news.naver.com/main/rss/section.naver?sid=101',
    '네이버_사회': 'https://news.naver.com/main/rss/section.naver?sid=102',
    '네이버_생활문화': 'https://news.naver.com/main/rss/section.naver?sid=103',
    '네이버_IT과학': 'https://news.naver.com/main/rss/section.naver?sid=105',
    # 다음
    '다음_경제': 'https://news.daum.net/rss/economic',
    '다음_사회': 'https://news.daum.net/rss/society',
    '다음_문화': 'https://news.daum.net/rss/culture',
    '다음_IT': 'https://news.daum.net/rss/digital',
    # 연합뉴스
    '연합뉴스_경제': 'https://www.yna.co.kr/rss/economy.xml',
    '연합뉴스_사회': 'https://www.yna.co.kr/rss/society.xml',
    '연합뉴스_문화연예': 'https://www.yna.co.kr/rss/culture.xml',
    '연합뉴스_IT과학': 'https://www.yna.co.kr/rss/it.xml',
    '연합뉴스_지역': 'https://www.yna.co.kr/rss/local.xml',
    # 지역/기타 언론
    '충청투데이': 'https://www.cctoday.co.kr/rss/allArticle.xml',
    '대전일보': 'http://www.daejonilbo.com/rss/rss1.xml',
    '중도일보': 'https://www.joongdo.co.kr/rss/index.xml',
    '디트뉴스24': 'https://www.dtnews24.com/rss/allArticle.xml',
}

# 데이터 저장 경로
DATA_DIR = 'data'
ARTICLES_FILE = 'articles.json'
SUMMARIES_FILE = 'summaries.json'

# 수집할 최대 기사 수 (각 피드당)
MAX_ARTICLES_PER_FEED = 20

# 중복 체크를 위한 해시 저장 파일
HASH_FILE = 'article_hashes.txt'

# Slack 설정
SLACK_CHANNEL = '#경영혁신본부 카드뉴스'  # 메시지를 보낼 채널명
SLACK_REACTION_EMOJI = 'white_check_mark'  # 카드뉴스 생성을 트리거할 이모지 (예: ✅)

