"""DB 모델 테스트"""

from datetime import datetime, timezone

from src.models.content import Content
from src.models.task import Task
from src.models.schedule import Schedule
from src.models.shop import ShopInfo


def test_content_create_and_dict(db):
    """Content 생성 및 to_dict 변환"""
    content = Content(
        platform="naver_blog",
        content_type="시술후기",
        title="테스트 제목",
        body="<p>테스트 본문</p>",
        metadata_={"tags": ["테스트"]},
        status="draft",
    )
    db.add(content)
    db.commit()
    db.refresh(content)

    assert content.id is not None
    d = content.to_dict()
    assert d["platform"] == "naver_blog"
    assert d["title"] == "테스트 제목"
    assert d["metadata"]["tags"] == ["테스트"]
    assert d["status"] == "draft"


def test_task_create_and_dict(db):
    """Task 생성 및 to_dict 변환"""
    task = Task(
        agent="content_agent",
        action="generate_naver_blog_시술후기",
        status="running",
        started_at=datetime.now(timezone.utc),
    )
    db.add(task)
    db.commit()
    db.refresh(task)

    assert task.id is not None
    d = task.to_dict()
    assert d["agent"] == "content_agent"
    assert d["status"] == "running"


def test_schedule_create_and_dict(db):
    """Schedule 생성 및 to_dict 변환"""
    schedule = Schedule(
        platform="naver_blog",
        content_type="시술후기",
        cron_expression="0 10 * * 1,3,5",
        is_active=True,
    )
    db.add(schedule)
    db.commit()
    db.refresh(schedule)

    d = schedule.to_dict()
    assert d["platform"] == "naver_blog"
    assert d["cron_expression"] == "0 10 * * 1,3,5"
    assert d["is_active"] is True


def test_shop_info_create(db):
    """ShopInfo 생성"""
    shop = ShopInfo(
        name="테스트샵",
        address="서울시 강남구",
        phone="02-1234-5678",
        services=[{"name": "커트", "price": 20000}],
    )
    db.add(shop)
    db.commit()
    db.refresh(shop)

    d = shop.to_dict()
    assert d["name"] == "테스트샵"
    assert d["services"][0]["name"] == "커트"


def test_content_status_transitions(db):
    """Content 상태 전환"""
    content = Content(
        platform="naver_blog",
        content_type="시술후기",
        title="상태 테스트",
        body="본문",
        status="draft",
    )
    db.add(content)
    db.commit()

    for status in ["generating", "reviewing", "approved", "publishing", "published"]:
        content.status = status
        db.commit()
        db.refresh(content)
        assert content.status == status
