"""네이버 블로그 API 클라이언트

네이버 블로그 글쓰기 API를 통한 HTML 포스팅.
- OAuth 2.0 Access Token 필요
- HTML 본문만 지원 (스마트에디터 고급 기능 불가)
- 이미지는 본문 HTML 내 <img> 태그로 삽입 (공개 URL 필요)

API 문서: https://developers.naver.com/docs/blog/post/
"""

import logging
from dataclasses import dataclass

import httpx

from src.core.config import settings

logger = logging.getLogger(__name__)

NAVER_BLOG_API_URL = "https://openapi.naver.com/blog/writePost.json"


@dataclass
class PublishResult:
    """게시 결과"""
    success: bool
    url: str | None = None
    error: str | None = None


class NaverBlogClient:
    """네이버 블로그 API 클라이언트"""

    def __init__(self):
        self._validate_config()

    def _validate_config(self):
        if not settings.naver_blog_access_token:
            logger.warning("NAVER_BLOG_ACCESS_TOKEN이 설정되지 않았습니다")

    def _get_headers(self) -> dict:
        return {
            "Authorization": f"Bearer {settings.naver_blog_access_token}",
        }

    def _inject_images(self, body: str, media_paths: list[str] | None, base_url: str) -> str:
        """본문의 [IMAGE_N] 플레이스홀더를 실제 이미지 태그로 교체"""
        if not media_paths:
            return body

        for i, path in enumerate(media_paths):
            placeholder = f"[IMAGE_{i + 1}]"
            # 경로를 공개 URL로 변환 (ngrok 또는 로컬 서버)
            img_url = f"{base_url}/{path}"
            img_tag = f'<img src="{img_url}" alt="image_{i + 1}" style="max-width:100%;" />'
            body = body.replace(placeholder, img_tag)

        return body

    async def publish(
        self,
        title: str,
        body: str,
        tags: list[str] | None = None,
        media_paths: list[str] | None = None,
        media_base_url: str = "http://localhost:8000",
    ) -> PublishResult:
        """네이버 블로그에 포스팅

        Args:
            title: 블로그 제목
            body: HTML 본문
            tags: 태그 목록
            media_paths: 이미지 상대 경로 목록
            media_base_url: 이미지 공개 URL 베이스

        Returns:
            PublishResult (성공 여부, URL, 에러)
        """
        if not settings.naver_blog_access_token:
            return PublishResult(success=False, error="NAVER_BLOG_ACCESS_TOKEN 미설정")

        # 이미지 플레이스홀더 치환
        final_body = self._inject_images(body, media_paths, media_base_url)

        # 태그를 쉼표 구분 문자열로
        tag_str = ",".join(tags) if tags else ""

        payload = {
            "title": title,
            "contents": final_body,
            "categoryNo": "",  # 기본 카테고리
        }
        if tag_str:
            payload["tag"] = tag_str

        try:
            async with httpx.AsyncClient(timeout=30) as client:
                response = await client.post(
                    NAVER_BLOG_API_URL,
                    headers=self._get_headers(),
                    data=payload,
                )

            if response.status_code == 200:
                data = response.json()
                post_url = data.get("message", {}).get("result", {}).get("postUrl")
                logger.info(f"Naver blog posted: {post_url}")
                return PublishResult(success=True, url=post_url)
            else:
                error_msg = f"HTTP {response.status_code}: {response.text}"
                logger.error(f"Naver blog post failed: {error_msg}")
                return PublishResult(success=False, error=error_msg)

        except Exception as e:
            logger.error(f"Naver blog post error: {e}")
            return PublishResult(success=False, error=str(e))
