"""Publisher Agent — 플랫폼별 콘텐츠 업로드

승인된 콘텐츠를 해당 플랫폼 어댑터로 전달하여 게시한다.
- 재시도 최대 3회 (exponential backoff)
- 게시 성공 시 URL 저장 + status → published
- 게시 실패 시 status → approved로 복귀 (재시도 가능)
"""

import asyncio
import logging
from datetime import datetime, timezone

from sqlalchemy.orm import Session

from src.adapters.instagram.graph_client import InstagramClient
from src.adapters.naver.blog_client import NaverBlogClient
from src.adapters.youtube.data_client import YouTubeClient
from src.core.config import PROJECT_ROOT, settings
from src.models.content import Content
from src.models.task import Task
from src.services.notification.kakao_client import KakaoClient

logger = logging.getLogger(__name__)

MAX_PUBLISH_RETRIES = 3
RETRY_DELAYS = [2, 5, 10]  # 초 단위 backoff


class PublisherAgent:
    """승인된 콘텐츠를 플랫폼에 게시하는 에이전트"""

    def __init__(self):
        self.naver = NaverBlogClient()
        self.instagram = InstagramClient()
        self.youtube = YouTubeClient()
        self.kakao = KakaoClient()

    def _get_media_base_url(self) -> str:
        """미디어 파일 공개 URL 베이스 (ngrok 또는 로컬)"""
        if settings.ngrok_auth_token:
            # ngrok 터널이 활성화된 경우 — 실제 URL은 런타임에 결정
            # main.py에서 ngrok 터널 시작 시 설정되는 값을 사용
            return getattr(settings, "_ngrok_url", "http://localhost:8000")
        return "http://localhost:8000"

    async def _publish_naver(self, content: Content) -> tuple[bool, str | None, str | None]:
        """네이버 블로그 게시"""
        metadata = content.metadata_ or {}
        tags = metadata.get("tags", [])

        result = await self.naver.publish(
            title=content.title,
            body=content.body,
            tags=tags,
            media_paths=content.media_paths,
            media_base_url=self._get_media_base_url(),
        )
        return result.success, result.url, result.error

    async def _publish_instagram(self, content: Content) -> tuple[bool, str | None, str | None]:
        """인스타그램 게시"""
        metadata = content.metadata_ or {}
        hashtags = metadata.get("tags", [])

        # 첫 번째 이미지를 게시 이미지로 사용
        base_url = self._get_media_base_url()
        image_url = None
        if content.media_paths:
            image_url = f"{base_url}/{content.media_paths[0]}"

        if not image_url:
            return False, None, "게시할 이미지가 없습니다"

        # 본문에서 HTML 태그 제거하여 캡션으로 사용
        import re
        caption = re.sub(r"<[^>]+>", "", content.body)
        caption = re.sub(r"\s+", " ", caption).strip()
        # 인스타 캡션은 2200자 제한
        if len(caption) > 2000:
            caption = caption[:2000] + "..."

        result = await self.instagram.publish(
            caption=caption,
            image_url=image_url,
            hashtags=hashtags,
        )
        return result.success, result.url, result.error

    async def _publish_youtube(self, content: Content) -> tuple[bool, str | None, str | None]:
        """유튜브 게시"""
        metadata = content.metadata_ or {}
        tags = metadata.get("tags", [])

        # 영상 파일 경로 확인
        video_path = None
        thumbnail_path = None
        if content.media_paths:
            for path in content.media_paths:
                if path.endswith((".mp4", ".mov", ".avi", ".mkv")):
                    video_path = str(PROJECT_ROOT / path)
                elif path.endswith((".jpg", ".png", ".jpeg")):
                    thumbnail_path = str(PROJECT_ROOT / path)

        if not video_path:
            return False, None, "게시할 영상 파일이 없습니다"

        is_shorts = content.content_type in ("숏츠", "릴스")

        result = await self.youtube.publish(
            video_path=video_path,
            title=content.title,
            description=content.body if len(content.body) < 5000 else content.body[:5000],
            tags=tags,
            is_shorts=is_shorts,
            thumbnail_path=thumbnail_path,
        )
        return result.success, result.url, result.error

    async def publish_content(
        self,
        content_id: str,
        db: Session,
    ) -> Content:
        """콘텐츠를 해당 플랫폼에 게시

        Args:
            content_id: 게시할 콘텐츠 ID
            db: DB 세션

        Returns:
            업데이트된 Content 객체
        """
        content = db.query(Content).filter(Content.id == content_id).first()
        if not content:
            raise ValueError(f"콘텐츠를 찾을 수 없습니다: {content_id}")

        if content.status != "approved":
            raise ValueError(f"승인된 콘텐츠만 게시 가능합니다 (현재: {content.status})")

        task = Task(
            content_id=content_id,
            agent="publisher_agent",
            action=f"publish_{content.platform}",
            status="running",
            started_at=datetime.now(timezone.utc),
        )
        db.add(task)
        content.status = "publishing"
        db.commit()

        # 플랫폼별 게시 함수 매핑
        publish_fn = {
            "naver_blog": self._publish_naver,
            "instagram": self._publish_instagram,
            "youtube": self._publish_youtube,
        }.get(content.platform)

        if not publish_fn:
            task.status = "failed"
            task.error_message = f"지원하지 않는 플랫폼: {content.platform}"
            task.completed_at = datetime.now(timezone.utc)
            content.status = "approved"  # 복귀
            db.commit()
            raise ValueError(task.error_message)

        # 재시도 로직
        last_error = None
        for attempt in range(1, MAX_PUBLISH_RETRIES + 1):
            logger.info(
                f"Publishing {content.platform} (attempt {attempt}/{MAX_PUBLISH_RETRIES}): "
                f"{content.id}"
            )

            success, url, error = await publish_fn(content)

            if success:
                content.status = "published"
                content.published_at = datetime.now(timezone.utc)
                content.published_url = url
                task.status = "success"
                task.completed_at = datetime.now(timezone.utc)
                db.commit()
                db.refresh(content)

                logger.info(f"Published: {content.id} → {url}")

                # 카카오톡 게시 완료 알림
                await self.kakao.notify_published(
                    platform=content.platform,
                    title=content.title,
                    published_url=url,
                )

                return content

            last_error = error
            logger.warning(f"Publish attempt {attempt} failed: {error}")

            if attempt < MAX_PUBLISH_RETRIES:
                delay = RETRY_DELAYS[attempt - 1]
                logger.info(f"Retrying in {delay}s...")
                await asyncio.sleep(delay)

        # 모든 재시도 실패
        content.status = "approved"  # 복귀하여 재시도 가능
        task.status = "failed"
        task.error_message = f"게시 실패 ({MAX_PUBLISH_RETRIES}회 시도): {last_error}"
        task.completed_at = datetime.now(timezone.utc)
        db.commit()
        db.refresh(content)

        logger.error(f"Publishing failed after {MAX_PUBLISH_RETRIES} attempts: {content.id}")
        return content
