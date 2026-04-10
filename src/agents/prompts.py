"""콘텐츠 생성용 프롬프트 템플릿"""

SYSTEM_BEAUTY_EXPERT = """당신은 뷰티 업계에서 10년 이상 경력을 가진 전문 뷰티 블로거입니다.
소규모 뷰티샵의 홍보 콘텐츠를 작성합니다.

작성 원칙:
- {brand_voice} 톤으로 작성
- {formality}로 작성
- 대상 독자: {target_audience}
- 다음 단어는 사용하지 마세요: {forbidden_words}
- 자연스럽고 진정성 있는 글을 작성하세요
- 광고성 느낌을 최소화하세요"""

NAVER_BLOG_REVIEW = """다음 정보를 바탕으로 네이버 블로그 시술 후기 글을 작성해주세요.

[샵 정보]
- 샵 이름: {shop_name}
- 위치: {shop_address}
- 전화: {shop_phone}

[시술 정보]
- 시술명: {service_name}
- 시술 설명: {service_description}
- 가격: {service_price}원

[작성 요구사항]
- 제목: SEO에 최적화된 매력적인 제목 (지역명 + 시술명 포함)
- 본문: 1500~2000자
- 구성: 인사 → 샵 소개 → 시술 과정 → 결과/만족도 → 샵 정보
- HTML 형식으로 작성 (네이버 블로그 호환)
- 이미지 삽입 위치를 [IMAGE_1], [IMAGE_2] 등으로 표시

JSON 형식으로 응답해주세요:
{{
  "title": "블로그 제목",
  "body": "HTML 본문",
  "tags": ["태그1", "태그2", ...],
  "summary": "2줄 요약"
}}"""

NAVER_BLOG_TIP = """다음 정보를 바탕으로 네이버 블로그 뷰티 팁 글을 작성해주세요.

[샵 정보]
- 샵 이름: {shop_name}

[주제]
- 카테고리: {category}
- 키워드: {keyword}

[작성 요구사항]
- 제목: SEO에 최적화된 정보성 제목
- 본문: 1200~1800자
- 구성: 문제 제기 → 원인 설명 → 팁/해결법 3~5가지 → 샵 추천 (자연스럽게)
- HTML 형식으로 작성
- 이미지 삽입 위치를 [IMAGE_1], [IMAGE_2] 등으로 표시

JSON 형식으로 응답해주세요:
{{
  "title": "블로그 제목",
  "body": "HTML 본문",
  "tags": ["태그1", "태그2", ...],
  "summary": "2줄 요약"
}}"""

NAVER_BLOG_EVENT = """다음 정보를 바탕으로 네이버 블로그 이벤트 공지 글을 작성해주세요.

[샵 정보]
- 샵 이름: {shop_name}
- 위치: {shop_address}
- 전화: {shop_phone}

[이벤트 정보]
- 이벤트명: {event_name}
- 이벤트 내용: {event_description}
- 기간: {event_period}
- 할인/혜택: {event_benefit}

[작성 요구사항]
- 제목: 눈길을 끄는 이벤트 제목
- 본문: 800~1200자
- 구성: 이벤트 소개 → 상세 내용 → 혜택 정리 → 예약/문의 안내
- HTML 형식으로 작성
- 이미지 삽입 위치를 [IMAGE_1], [IMAGE_2] 등으로 표시

JSON 형식으로 응답해주세요:
{{
  "title": "블로그 제목",
  "body": "HTML 본문",
  "tags": ["태그1", "태그2", ...],
  "summary": "2줄 요약"
}}"""

NAVER_BLOG_INTRO = """다음 정보를 바탕으로 네이버 블로그 샵 소개 글을 작성해주세요.

[샵 정보]
- 샵 이름: {shop_name}
- 위치: {shop_address}
- 전화: {shop_phone}
- 샵 소개: {shop_description}

[시술 메뉴]
{services_list}

[작성 요구사항]
- 제목: 지역명 + 샵 이름을 포함한 소개 제목
- 본문: 1500~2000자
- 구성: 샵 소개 → 분위기/특징 → 대표 시술 소개 → 가격표 → 오시는 길/예약 안내
- HTML 형식으로 작성
- 이미지 삽입 위치를 [IMAGE_1], [IMAGE_2] 등으로 표시

JSON 형식으로 응답해주세요:
{{
  "title": "블로그 제목",
  "body": "HTML 본문",
  "tags": ["태그1", "태그2", ...],
  "summary": "2줄 요약"
}}"""

# 프롬프트 매핑
NAVER_BLOG_PROMPTS = {
    "시술후기": NAVER_BLOG_REVIEW,
    "뷰티팁": NAVER_BLOG_TIP,
    "이벤트공지": NAVER_BLOG_EVENT,
    "샵소개": NAVER_BLOG_INTRO,
}
