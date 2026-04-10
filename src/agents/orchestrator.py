"""Orchestrator Agent — 전체 워크플로우 조율

콘텐츠 생성 파이프라인:
1. Content Agent → 텍스트 생성
2. Media Agent → 이미지 생성
3. Review Agent → 자동 품질 체크
4. (검수 실패 시) 재생성 (최대 MAX_RETRIES회)

트리거:
- APScheduler cron 스케줄
- 웹 대시보드 수동 트리거 (FastAPI → Huey 태스크)
"""

import logging
from datetime import datetime, timezone

from sqlalchemy.orm import Session

from src.agents.content_agent import ContentAgent
from src.agents.media_agent import MediaAgent
from src.agents.review_agent import ReviewAgent
from src.models.content import Content
from src.models.task import Task
from src.services.notification.kakao_client import KakaoClient

logger = logging.getLogger(__name__)

MAX_RETRIES = 2  # 자동 재생성 최대 횟수


class OrchestratorAgent:
    """전체 콘텐츠 생성 파이프라인을 조율하는 오케스트레이터"""

    def __init__(self):
        self.content_agent = ContentAgent()
        self.media_agent = MediaAgent()
        self.review_agent = ReviewAgent()
        self.kakao = KakaoClient()

    async def run_pipeline(
        self,
        platform: str,
        content_type: str,
        db: Session,
        extra_data: dict | None = None,
    ) -> Content:
        """전체 파이프라인 실행: 텍스트 → 이미지 → 검수

        Args:
            platform: 대상 플랫폼 (naver_blog, instagram, youtube)
            content_type: 콘텐츠 유형 (시술후기, 뷰티팁, 이벤트공지, 샵소개)
            db: DB 세션
            extra_data: 추가 데이터 (시술 정보, 이벤트 정보 등)

        Returns:
            최종 콘텐츠 (reviewing 또는 draft 상태)
        """
        task = Task(
            agent="orchestrator",
            action=f"pipeline_{platform}_{content_type}",
            status="running",
            started_at=datetime.now(timezone.utc),
        )
        db.add(task)
        db.commit()

        content = None
        last_error = None

        for attempt in range(1, MAX_RETRIES + 2):  # 최초 1회 + 재시도
            try:
                logger.info(
                    f"Pipeline attempt {attempt}/{MAX_RETRIES + 1}: "
                    f"{platform}/{content_type}"
                )

                # ── Step 1: 텍스트 생성 ──
                content = await self._step_generate_text(
                    platform, content_type, db, extra_data
                )

                # ── Step 2: 미디어 생성 (이미지 또는 영상) ──
                media_paths = await self._step_generate_media(
                    content, platform, content_type, db
                )
                if media_paths:
                    content.media_paths = media_paths
                    db.commit()

                # ── Step 3: 자동 품질 검수 ──
                review_result = await self._step_review(content, db)

                if review_result.passed:
                    # 검수 통과 → 사용자 검수 대기
                    task.content_id = content.id
                    task.status = "success"
                    task.completed_at = datetime.now(timezone.utc)
                    db.commit()
                    logger.info(
                        f"Pipeline completed: {content.id} → reviewing "
                        f"(score: {review_result.score})"
                    )
                    return content

                # 검수 실패
                if attempt <= MAX_RETRIES:
                    logger.warning(
                        f"Review failed (attempt {attempt}), retrying. "
                        f"Issues: {review_result.issues}"
                    )
                    # 이전 콘텐츠를 rejected로 마킹
                    content.status = "rejected"
                    metadata = content.metadata_ or {}
                    metadata["rejected_reason"] = (
                        f"Auto-review failed (attempt {attempt}): "
                        + "; ".join(review_result.issues)
                    )
                    content.metadata_ = metadata
                    db.commit()
                    continue
                else:
                    # 최대 재시도 초과 → draft로 남기고 수동 검수 전환
                    logger.warning(
                        f"Max retries exceeded for {content.id}. "
                        f"Leaving as draft for manual review."
                    )
                    content.status = "draft"
                    metadata = content.metadata_ or {}
                    metadata["auto_review_exhausted"] = True
                    metadata["last_issues"] = review_result.issues
                    content.metadata_ = metadata
                    db.commit()

            except Exception as e:
                last_error = e
                logger.error(
                    f"Pipeline error (attempt {attempt}): {e}"
                )
                if attempt <= MAX_RETRIES:
                    continue
                break

        # 파이프라인 최종 실패
        error_msg = str(last_error) if last_error else "Review failed after max retries"
        task.content_id = content.id if content else None
        task.status = "failed"
        task.error_message = error_msg
        task.completed_at = datetime.now(timezone.utc)
        db.commit()

        # 카카오톡 에러 알림
        await self.kakao.notify_error(
            agent="orchestrator",
            action=f"pipeline_{platform}_{content_type}",
            error_message=error_msg,
        )

        if last_error:
            raise last_error

        return content

    async def _step_generate_text(
        self,
        platform: str,
        content_type: str,
        db: Session,
        extra_data: dict | None,
    ) -> Content:
        """Step 1: 텍스트 콘텐츠 생성"""
        logger.info(f"[Step 1] Generating text: {platform}/{content_type}")

        if platform == "naver_blog":
            content = await self.content_agent.generate_naver_blog(
                content_type=content_type,
                db=db,
                extra_data=extra_data,
            )
        else:
            # Phase 3+에서 인스타그램/유튜브 지원 추가
            raise ValueError(f"아직 지원하지 않는 플랫폼: {platform}")

        content.status = "generating"
        db.commit()
        return content

    async def _step_generate_media(
        self,
        content: Content,
        platform: str,
        content_type: str,
        db: Session,
    ) -> list[str]:
        """Step 2: 미디어 생성 (이미지 또는 영상)"""
        media_paths: list[str] = []

        try:
            if self.media_agent.is_video_content(content_type):
                # 영상 콘텐츠: 이미지(썸네일) + 영상 생성
                logger.info(f"[Step 2] Generating video for content {content.id}")

                # 썸네일 이미지 1장
                image_paths = await self.media_agent.generate_images(
                    content_id=content.id,
                    platform=platform,
                    content_type=content_type,
                    title=content.title,
                    db=db,
                )
                media_paths.extend(image_paths)

                # 영상 생성
                source_image = None
                if image_paths:
                    from src.core.config import PROJECT_ROOT
                    source_image = str(PROJECT_ROOT / image_paths[0])

                video_path = await self.media_agent.generate_video(
                    content_id=content.id,
                    content_type=content_type,
                    title=content.title,
                    db=db,
                    source_image_path=source_image,
                )
                if video_path:
                    media_paths.append(video_path)
            else:
                # 일반 콘텐츠: 이미지만 생성
                logger.info(f"[Step 2] Generating images for content {content.id}")
                image_paths = await self.media_agent.generate_images(
                    content_id=content.id,
                    platform=platform,
                    content_type=content_type,
                    title=content.title,
                    db=db,
                )
                media_paths.extend(image_paths)

        except Exception as e:
            # 미디어 생성 실패는 파이프라인을 중단하지 않음
            logger.warning(f"Media generation failed, continuing without media: {e}")

        return media_paths

    async def _step_review(self, content: Content, db: Session):
        """Step 3: 자동 품질 검수"""
        logger.info(f"[Step 3] Reviewing content {content.id}")
        return await self.review_agent.review_content(content.id, db)
