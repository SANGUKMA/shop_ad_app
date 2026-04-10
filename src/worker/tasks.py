"""Huey 비동기 태스크 정의"""

import asyncio
import logging

from src.worker import huey
from src.agents.orchestrator import OrchestratorAgent
from src.core.database import SessionLocal

logger = logging.getLogger(__name__)


def _run_async(coro):
    """동기 컨텍스트에서 async 함수 실행"""
    loop = asyncio.new_event_loop()
    try:
        return loop.run_until_complete(coro)
    finally:
        loop.close()


@huey.task()
def generate_content_task(platform: str, content_type: str, extra_data: dict | None = None):
    """콘텐츠 생성 파이프라인 백그라운드 태스크

    Orchestrator를 통해 텍스트 → 이미지 → 검수 전체 파이프라인 실행
    """
    logger.info(f"[Task] Starting pipeline: {platform}/{content_type}")
    db = SessionLocal()
    try:
        orchestrator = OrchestratorAgent()
        content = _run_async(
            orchestrator.run_pipeline(platform, content_type, db, extra_data)
        )
        logger.info(f"[Task] Pipeline completed: {content.id} (status: {content.status})")
        return content.id
    except Exception as e:
        logger.error(f"[Task] Pipeline failed: {e}")
        raise
    finally:
        db.close()
