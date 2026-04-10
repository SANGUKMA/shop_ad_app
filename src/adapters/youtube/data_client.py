"""YouTube Data API v3 클라이언트

YouTube Data API를 통한 영상/숏츠 업로드.
- OAuth 2.0 인증 필요 (youtube.upload 스코프)
- 기본 쿼터 10,000 units/일, 업로드 1회 = 1,600 units (하루 ~6회)
- Shorts: 세로형(9:16) 60초 이하 + #Shorts 태그로 자동 분류

API 문서: https://developers.google.com/youtube/v3/docs/videos/insert
"""

import logging
from dataclasses import dataclass
from pathlib import Path

import httpx

from src.core.config import settings

logger = logging.getLogger(__name__)

YOUTUBE_API_BASE = "https://www.googleapis.com/youtube/v3"
YOUTUBE_UPLOAD_URL = "https://www.googleapis.com/upload/youtube/v3/videos"
GOOGLE_TOKEN_URL = "https://oauth2.googleapis.com/token"


@dataclass
class PublishResult:
    """게시 결과"""
    success: bool
    url: str | None = None
    video_id: str | None = None
    error: str | None = None


class YouTubeClient:
    """YouTube Data API v3 클라이언트"""

    def __init__(self):
        self._access_token: str | None = None
        self._validate_config()

    def _validate_config(self):
        if not settings.youtube_client_id:
            logger.warning("YOUTUBE_CLIENT_ID가 설정되지 않았습니다")
        if not settings.youtube_refresh_token:
            logger.warning("YOUTUBE_REFRESH_TOKEN이 설정되지 않았습니다")

    async def _refresh_access_token(self) -> str | None:
        """Refresh Token으로 Access Token 갱신"""
        if not settings.youtube_client_id or not settings.youtube_refresh_token:
            return None

        payload = {
            "client_id": settings.youtube_client_id,
            "client_secret": settings.youtube_client_secret,
            "refresh_token": settings.youtube_refresh_token,
            "grant_type": "refresh_token",
        }

        try:
            async with httpx.AsyncClient(timeout=15) as client:
                response = await client.post(GOOGLE_TOKEN_URL, data=payload)

            if response.status_code == 200:
                self._access_token = response.json().get("access_token")
                logger.info("YouTube access token refreshed")
                return self._access_token
            else:
                logger.error(f"Token refresh failed: {response.status_code} {response.text}")
                return None
        except Exception as e:
            logger.error(f"Token refresh error: {e}")
            return None

    async def _ensure_token(self) -> str | None:
        """유효한 Access Token 확보"""
        if not self._access_token:
            return await self._refresh_access_token()
        return self._access_token

    async def publish(
        self,
        video_path: str,
        title: str,
        description: str,
        tags: list[str] | None = None,
        is_shorts: bool = False,
        thumbnail_path: str | None = None,
    ) -> PublishResult:
        """YouTube에 영상 업로드

        Args:
            video_path: 영상 파일 경로
            title: 영상 제목
            description: 영상 설명
            tags: 태그 목록
            is_shorts: Shorts 여부 (True면 #Shorts 태그 자동 추가)
            thumbnail_path: 커스텀 썸네일 파일 경로

        Returns:
            PublishResult
        """
        token = await self._ensure_token()
        if not token:
            return PublishResult(
                success=False,
                error="YouTube 인증 실패 (토큰 갱신 불가)",
            )

        file_path = Path(video_path)
        if not file_path.exists():
            return PublishResult(success=False, error=f"영상 파일 없음: {video_path}")

        # Shorts는 #Shorts 태그 추가
        all_tags = list(tags or [])
        if is_shorts and "Shorts" not in all_tags:
            all_tags.append("Shorts")

        # 메타데이터
        metadata = {
            "snippet": {
                "title": title,
                "description": description,
                "tags": all_tags,
                "categoryId": "26",  # Howto & Style
            },
            "status": {
                "privacyStatus": "public",
                "selfDeclaredMadeForKids": False,
            },
        }

        headers = {
            "Authorization": f"Bearer {token}",
        }

        try:
            # Resumable upload: initiate
            async with httpx.AsyncClient(timeout=30) as client:
                init_response = await client.post(
                    YOUTUBE_UPLOAD_URL,
                    params={
                        "uploadType": "resumable",
                        "part": "snippet,status",
                    },
                    headers={
                        **headers,
                        "Content-Type": "application/json; charset=UTF-8",
                        "X-Upload-Content-Type": "video/*",
                        "X-Upload-Content-Length": str(file_path.stat().st_size),
                    },
                    json=metadata,
                )

            if init_response.status_code not in (200, 308):
                error_msg = f"Upload init failed: {init_response.status_code} {init_response.text}"
                logger.error(error_msg)
                return PublishResult(success=False, error=error_msg)

            upload_url = init_response.headers.get("Location")
            if not upload_url:
                return PublishResult(success=False, error="Upload URL을 받지 못했습니다")

            # Resumable upload: send video
            video_bytes = file_path.read_bytes()
            async with httpx.AsyncClient(timeout=300) as client:
                upload_response = await client.put(
                    upload_url,
                    headers={
                        **headers,
                        "Content-Type": "video/*",
                    },
                    content=video_bytes,
                )

            if upload_response.status_code in (200, 201):
                data = upload_response.json()
                video_id = data.get("id")
                video_url = f"https://www.youtube.com/watch?v={video_id}" if video_id else None

                # 썸네일 설정 (선택)
                if thumbnail_path and video_id:
                    await self._set_thumbnail(video_id, thumbnail_path, token)

                logger.info(f"YouTube video uploaded: {video_url}")
                return PublishResult(success=True, url=video_url, video_id=video_id)
            else:
                error_msg = f"Upload failed: {upload_response.status_code} {upload_response.text}"
                logger.error(error_msg)
                return PublishResult(success=False, error=error_msg)

        except Exception as e:
            logger.error(f"YouTube upload error: {e}")
            return PublishResult(success=False, error=str(e))

    async def _set_thumbnail(self, video_id: str, thumbnail_path: str, token: str):
        """커스텀 썸네일 설정"""
        path = Path(thumbnail_path)
        if not path.exists():
            logger.warning(f"Thumbnail file not found: {thumbnail_path}")
            return

        try:
            async with httpx.AsyncClient(timeout=30) as client:
                await client.post(
                    f"{YOUTUBE_API_BASE}/thumbnails/set",
                    params={"videoId": video_id},
                    headers={
                        "Authorization": f"Bearer {token}",
                        "Content-Type": "image/png",
                    },
                    content=path.read_bytes(),
                )
            logger.info(f"Thumbnail set for video {video_id}")
        except Exception as e:
            logger.warning(f"Thumbnail upload failed (non-critical): {e}")
