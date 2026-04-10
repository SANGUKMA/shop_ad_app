from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.orm import Session

from src.core.database import get_db
from src.models.schedule import Schedule
from src.worker.scheduler import list_jobs

router = APIRouter(prefix="/api/schedules", tags=["schedules"])


class ScheduleCreateRequest(BaseModel):
    platform: str
    content_type: str
    cron_expression: str
    is_active: bool = True


class ScheduleUpdateRequest(BaseModel):
    cron_expression: str | None = None
    is_active: bool | None = None


@router.get("", summary="스케줄 목록 조회")
def list_schedules(db: Session = Depends(get_db)):
    items = db.query(Schedule).all()
    return [s.to_dict() for s in items]


@router.post("", summary="스케줄 생성", description="cron 표현식으로 자동 콘텐츠 생성 스케줄을 등록합니다. 예: `0 10 * * 1,3,5` = 매주 월/수/금 10:00")
def create_schedule(req: ScheduleCreateRequest, db: Session = Depends(get_db)):
    schedule = Schedule(
        platform=req.platform,
        content_type=req.content_type,
        cron_expression=req.cron_expression,
        is_active=req.is_active,
    )
    db.add(schedule)
    db.commit()
    db.refresh(schedule)
    return schedule.to_dict()


@router.put("/{schedule_id}", summary="스케줄 수정")
def update_schedule(
    schedule_id: str, req: ScheduleUpdateRequest, db: Session = Depends(get_db)
):
    """cron 표현식 또는 활성 상태를 수정합니다."""
    schedule = db.query(Schedule).filter(Schedule.id == schedule_id).first()
    if not schedule:
        raise HTTPException(404, "스케줄을 찾을 수 없습니다")
    if req.cron_expression is not None:
        schedule.cron_expression = req.cron_expression
    if req.is_active is not None:
        schedule.is_active = req.is_active
    db.commit()
    db.refresh(schedule)
    return schedule.to_dict()


@router.delete("/{schedule_id}", summary="스케줄 삭제")
def delete_schedule(schedule_id: str, db: Session = Depends(get_db)):
    schedule = db.query(Schedule).filter(Schedule.id == schedule_id).first()
    if not schedule:
        raise HTTPException(404, "스케줄을 찾을 수 없습니다")
    db.delete(schedule)
    db.commit()
    return {"status": "deleted"}


@router.get("/jobs", summary="APScheduler 활성 잡 목록", description="현재 등록된 APScheduler 잡과 다음 실행 시각을 반환합니다.")
def get_active_jobs():
    return list_jobs()
