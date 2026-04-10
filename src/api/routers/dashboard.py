from fastapi import APIRouter, Depends
from sqlalchemy import func
from sqlalchemy.orm import Session

from src.core.database import get_db
from src.models.content import Content
from src.models.task import Task

router = APIRouter(prefix="/api/dashboard", tags=["dashboard"])


@router.get("/stats", summary="대시보드 통계", description="총 콘텐츠 수, 상태별/플랫폼별 집계를 반환합니다.")
def get_stats(db: Session = Depends(get_db)):
    total = db.query(func.count(Content.id)).scalar()
    by_status = dict(
        db.query(Content.status, func.count(Content.id))
        .group_by(Content.status)
        .all()
    )
    by_platform = dict(
        db.query(Content.platform, func.count(Content.id))
        .group_by(Content.platform)
        .all()
    )
    return {
        "total_contents": total,
        "by_status": by_status,
        "by_platform": by_platform,
    }


@router.get("/tasks", summary="최근 작업 이력", description="에이전트별 작업 기록을 최신순으로 조회합니다.")
def get_tasks(limit: int = 20, db: Session = Depends(get_db)):
    tasks = (
        db.query(Task).order_by(Task.started_at.desc()).limit(limit).all()
    )
    return [t.to_dict() for t in tasks]


@router.get("/errors", summary="에러 로그", description="실패(failed) 상태의 작업 목록을 최신순으로 조회합니다.")
def get_errors(limit: int = 20, db: Session = Depends(get_db)):
    errors = (
        db.query(Task)
        .filter(Task.status == "failed")
        .order_by(Task.completed_at.desc())
        .limit(limit)
        .all()
    )
    return [t.to_dict() for t in errors]
