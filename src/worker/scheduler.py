"""APScheduler 기반 콘텐츠 자동 생성 스케줄러"""

import logging
from apscheduler.schedulers.background import BackgroundScheduler
from apscheduler.triggers.cron import CronTrigger

from src.core.config import shop_config
from src.worker.tasks import generate_content_task

logger = logging.getLogger(__name__)

scheduler = BackgroundScheduler()

# 요일 매핑 (shop_config → APScheduler)
DAY_MAP = {
    "mon": "mon", "tue": "tue", "wed": "wed",
    "thu": "thu", "fri": "fri", "sat": "sat", "sun": "sun",
}


def _parse_schedule(platform: str, config: dict):
    """플랫폼 스케줄 설정 → APScheduler 잡으로 변환"""
    days = config.get("days", [])
    time_str = config.get("time", "10:00")
    content_types = config.get("content_types", [])
    hour, minute = time_str.split(":")

    day_of_week = ",".join(DAY_MAP.get(d, d) for d in days)

    for i, ct in enumerate(content_types):
        job_id = f"{platform}_{ct}"
        # 콘텐츠 유형별로 시간을 10분씩 오프셋
        offset_minute = int(minute) + (i * 10)
        trigger = CronTrigger(
            day_of_week=day_of_week,
            hour=int(hour),
            minute=offset_minute % 60,
        )
        scheduler.add_job(
            generate_content_task,
            trigger=trigger,
            id=job_id,
            replace_existing=True,
            args=[platform, ct, None],
        )
        logger.info(f"Scheduled: {job_id} → {day_of_week} {hour}:{offset_minute:02d}")


def load_schedules():
    """shop_config.yaml의 스케줄을 모두 등록"""
    schedule_config = shop_config.schedule
    for platform, config in schedule_config.items():
        _parse_schedule(platform, config)
    logger.info(f"Loaded {len(scheduler.get_jobs())} scheduled jobs")


def start_scheduler():
    """스케줄러 시작"""
    load_schedules()
    scheduler.start()
    logger.info("APScheduler started")


def stop_scheduler():
    """스케줄러 중지"""
    scheduler.shutdown(wait=False)
    logger.info("APScheduler stopped")


def list_jobs() -> list[dict]:
    """등록된 잡 목록 반환"""
    return [
        {
            "id": job.id,
            "next_run": job.next_run_time.isoformat() if job.next_run_time else None,
            "trigger": str(job.trigger),
        }
        for job in scheduler.get_jobs()
    ]
