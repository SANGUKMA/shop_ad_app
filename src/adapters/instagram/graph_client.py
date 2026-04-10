"""Instagram Graph API 클라이언트

Instagram Graph API를 통한 이미지/캐러셀 게시.
- 비즈니스 또는 크리에이터 계정 필요
- 이미지는 공개 URL로만 전달 가능 (ngrok 활용)
- 24시간 내 25건 게시 제한

API 문서: https://developers.facebook.com/docs/instagram-platform/instagram-api-with-instagram-login/content-publishing
"""

import logging
from dataclasses import dataclass

import httpx

from src.core.config import settings

logger = logging.getLogger(__name__)

GRAPH_API_BASE = "https://graph.instagram.com/v21.0"


@dataclass
class PublishResult:
    """게시 결과"""
    success: bool
    url: str | None = None
    post_id: str | None = None
    error: str | None = None


class InstagramClient:
    """Instagram Graph API 클라이언트"""

    def __init__(self):
        self._validate_config()

    def _validate_config(self):
        if not settings.instagram_access_token:
            logger.warning("INSTAGRAM_ACCESS_TOKEN이 설정되지 않았습니다")
        if not settings.instagram_business_account_id:
            logger.warning("INSTAGRAM_BUSINESS_ACCOUNT_ID가 설정되지 않았습니다")

    @property
    def _account_id(self) -> str:
        return settings.instagram_business_account_id

    @property
    def _token(self) -> str:
        return settings.instagram_access_token

    async def _create_media_container(
        self,
        image_url: str,
        caption: str,
    ) -> str | None:
        """미디어 컨테이너 생성 (Step 1)"""
        url = f"{GRAPH_API_BASE}/{self._account_id}/media"
        params = {
            "image_url": image_url,
            "caption": caption,
            "access_token": self._token,
        }

        async with httpx.AsyncClient(timeout=30) as client:
            response = await client.post(url, params=params)

        if response.status_code == 200:
            container_id = response.json().get("id")
            logger.info(f"Instagram media container created: {container_id}")
            return container_id
        else:
            logger.error(f"Container creation failed: {response.status_code} {response.text}")
            return None

    async def _publish_media(self, container_id: str) -> dict | None:
        """미디어 게시 (Step 2)"""
        url = f"{GRAPH_API_BASE}/{self._account_id}/media_publish"
        params = {
            "creation_id": container_id,
            "access_token": self._token,
        }

        async with httpx.AsyncClient(timeout=60) as client:
            response = await client.post(url, params=params)

        if response.status_code == 200:
            data = response.json()
            logger.info(f"Instagram media published: {data.get('id')}")
            return data
        else:
            logger.error(f"Media publish failed: {response.status_code} {response.text}")
            return None

    async def publish(
        self,
        caption: str,
        image_url: str,
        hashtags: list[str] | None = None,
    ) -> PublishResult:
        """인스타그램에 이미지 게시

        Args:
            caption: 게시물 캡션
            image_url: 이미지 공개 URL (ngrok 등)
            hashtags: 해시태그 목록 (캡션에 자동 추가)

        Returns:
            PublishResult
        """
        if not self._token or not self._account_id:
            return PublishResult(
                success=False,
                error="Instagram 인증 정보 미설정 (ACCESS_TOKEN, BUSINESS_ACCOUNT_ID)",
            )

        # 해시태그를 캡션에 추가
        full_caption = caption
        if hashtags:
            tag_str = " ".join(f"#{tag}" for tag in hashtags)
            full_caption = f"{caption}\n\n{tag_str}"

        try:
            # Step 1: 미디어 컨테이너 생성
            container_id = await self._create_media_container(image_url, full_caption)
            if not container_id:
                return PublishResult(success=False, error="미디어 컨테이너 생성 실패")

            # Step 2: 게시
            result = await self._publish_media(container_id)
            if not result:
                return PublishResult(success=False, error="미디어 게시 실패")

            post_id = result.get("id")
            post_url = f"https://www.instagram.com/p/{post_id}/" if post_id else None

            return PublishResult(success=True, url=post_url, post_id=post_id)

        except Exception as e:
            logger.error(f"Instagram publish error: {e}")
            return PublishResult(success=False, error=str(e))
