"""ReviewAgent 테스트"""

from src.agents.review_agent import ReviewAgent, PASS_THRESHOLD
from src.models.content import Content


def _make_content(
    title: str = "강남 뷰티샵 시술후기 추천",
    body: str = "",
    content_type: str = "시술후기",
    tags: list[str] | None = None,
) -> Content:
    """테스트용 Content 객체 생성"""
    if not body:
        body = "좋은 시술 경험이었습니다. " * 100  # ~1300자
    c = Content(
        id="test-id",
        platform="naver_blog",
        content_type=content_type,
        title=title,
        body=body,
        status="draft",
    )
    c.metadata_ = {"tags": tags if tags is not None else ["뷰티", "강남", "시술후기"]}
    return c


def test_review_pass():
    """정상 콘텐츠는 검수 통과"""
    agent = ReviewAgent()
    content = _make_content()
    result = agent.review(content)

    assert result.passed is True
    assert result.score >= PASS_THRESHOLD
    assert len(result.issues) == 0


def test_review_fail_short_body():
    """본문이 짧으면 이슈 발생"""
    agent = ReviewAgent()
    content = _make_content(body="짧은 본문입니다." * 5)  # ~50자
    result = agent.review(content)

    # 본문 짧음 + 필수 필드(본문 100자 미만) = 이슈 2건, 점수 60 (경계)
    assert any("짧습니다" in issue for issue in result.issues)


def test_review_fail_short_title():
    """제목이 짧으면 이슈 발생"""
    agent = ReviewAgent()
    content = _make_content(title="안녕")
    result = agent.review(content)

    assert any("제목" in issue for issue in result.issues)
    assert result.score < 100


def test_review_fail_forbidden_words():
    """금칙어가 포함되면 검수 실패"""
    agent = ReviewAgent()
    body = "이 시술은 최저가로 제공됩니다. " * 100
    content = _make_content(body=body)
    result = agent.review(content)

    assert any("금칙어" in issue for issue in result.issues)


def test_review_fail_no_tags():
    """태그가 부족하면 검수 실패"""
    agent = ReviewAgent()
    content = _make_content(tags=[])
    result = agent.review(content)

    assert any("태그" in issue for issue in result.issues)


def test_review_score_calculation():
    """점수 계산 검증"""
    agent = ReviewAgent()
    # 이슈 0, 경고 0 → 100점
    content = _make_content()
    result = agent.review(content)
    assert result.score == 100

    # 제목 짧으면 이슈 1건 → -20점
    content2 = _make_content(title="안녕")
    result2 = agent.review(content2)
    assert result2.score < 100
