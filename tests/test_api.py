"""FastAPI 라우터 테스트"""

import pytest
from fastapi.testclient import TestClient

from src.core.database import Base, engine
from src.main import app


@pytest.fixture(autouse=True)
def setup_db():
    """각 테스트 전 DB 초기화"""
    Base.metadata.create_all(bind=engine)
    yield
    Base.metadata.drop_all(bind=engine)


client = TestClient(app)


def test_health():
    """헬스체크 엔드포인트"""
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_get_stats():
    """대시보드 통계 조회"""
    response = client.get("/api/dashboard/stats")
    assert response.status_code == 200
    data = response.json()
    assert "total_contents" in data
    assert "by_status" in data
    assert "by_platform" in data


def test_list_contents_empty():
    """콘텐츠 목록 빈 상태"""
    response = client.get("/api/contents")
    assert response.status_code == 200
    assert response.json() == []


def test_get_shop_config():
    """샵 설정 조회"""
    response = client.get("/api/shop")
    assert response.status_code == 200
    data = response.json()
    assert "shop" in data
    assert "tone" in data
    assert "schedule" in data


def test_list_schedules_empty():
    """스케줄 목록 빈 상태"""
    response = client.get("/api/schedules")
    assert response.status_code == 200
    assert response.json() == []


def test_get_schedule_jobs():
    """APScheduler 잡 목록"""
    response = client.get("/api/schedules/jobs")
    assert response.status_code == 200
    assert isinstance(response.json(), list)


def test_get_tasks_empty():
    """작업 이력 빈 상태"""
    response = client.get("/api/dashboard/tasks")
    assert response.status_code == 200
    assert response.json() == []


def test_get_errors_empty():
    """에러 로그 빈 상태"""
    response = client.get("/api/dashboard/errors")
    assert response.status_code == 200
    assert response.json() == []


def test_content_not_found():
    """존재하지 않는 콘텐츠 조회 시 404"""
    response = client.get("/api/contents/nonexistent-id")
    assert response.status_code == 404


def test_create_and_manage_schedule():
    """스케줄 CRUD"""
    # 생성
    response = client.post(
        "/api/schedules",
        json={
            "platform": "naver_blog",
            "content_type": "시술후기",
            "cron_expression": "0 10 * * 1,3,5",
        },
    )
    assert response.status_code == 200
    schedule = response.json()
    sid = schedule["id"]
    assert schedule["platform"] == "naver_blog"
    assert schedule["is_active"] is True

    # 수정
    response = client.put(
        f"/api/schedules/{sid}",
        json={"is_active": False},
    )
    assert response.status_code == 200
    assert response.json()["is_active"] is False

    # 삭제
    response = client.delete(f"/api/schedules/{sid}")
    assert response.status_code == 200
    assert response.json()["status"] == "deleted"


def test_kakao_webhook_help():
    """카카오 웹훅 도움말"""
    response = client.post(
        "/api/webhook/kakao",
        json={"userRequest": {"utterance": "도움말"}},
    )
    assert response.status_code == 200
    data = response.json()
    assert "template" in data
    text = data["template"]["outputs"][0]["simpleText"]["text"]
    assert "시술후기" in text


def test_kakao_webhook_status():
    """카카오 웹훅 상태 조회"""
    response = client.post(
        "/api/webhook/kakao",
        json={"userRequest": {"utterance": "상태"}},
    )
    assert response.status_code == 200
    data = response.json()
    text = data["template"]["outputs"][0]["simpleText"]["text"]
    assert "콘텐츠 현황" in text
