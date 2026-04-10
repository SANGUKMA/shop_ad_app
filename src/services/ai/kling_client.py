"""Kling AI 영상 생성 클라이언트

Kling AI REST API를 통한 영상 생성.
- 텍스트→영상 (text-to-video)
- 이미지→영상 (image-to-video)
- 비동기 폴링 방식 (생성 요청 → 완료 대기 → 다운로드)
- 크레딧 기반 과금

API 문서: https://docs.klingai.com
"""

import asyncio
import hashlib
import hmac
import json
import logging
import time
from pathlib import Path

import httpx

from src.core.config import settings, PROJECT_ROOT

logger = logging.getLogger(__name__)

KLING_API_BASE = "https://api.klingai.com/v1"
MEDIA_DIR = PROJECT_ROOT / "storage" / "media" / "videos"
MEDIA_DIR.mkdir(parents=True, exist_ok=True)

# 폴링 설정
POLL_INTERVAL = 10  # 초
MAX_POLL_ATTEMPTS = 60  # 최대 10분 대기


class KlingClient:
    """Kling AI 영상 생성 클라이언트 (Access/Secret 키 JWT 인증)"""

    def __init__(self):
        self._token: str | None = None
        self._token_exp: float = 0

    def _generate_jwt(self) -> str:
        """Access Key + Secret Key로 JWT 토큰 생성"""
        if not settings.kling_access_key or not settings.kling_secret_key:
            raise ValueError(
                "KLING_ACCESS_KEY / KLING_SECRET_KEY가 설정되지 않았습니다"
            )

        import base64

        now = int(time.time())
        exp = now + 1800  # 30분 유효

        # JWT Header
        header = base64.urlsafe_b64encode(
            json.dumps({"alg": "HS256", "typ": "JWT"}).encode()
        ).rstrip(b"=").decode()

        # JWT Payload
        payload = base64.urlsafe_b64encode(
            json.dumps({
                "iss": settings.kling_access_key,
                "exp": exp,
                "nbf": now - 5,
                "iat": now,
            }).encode()
        ).rstrip(b"=").decode()

        # JWT Signature
        signing_input = f"{header}.{payload}"
        signature = base64.urlsafe_b64encode(
            hmac.new(
                settings.kling_secret_key.encode(),
                signing_input.encode(),
                hashlib.sha256,
            ).digest()
        ).rstrip(b"=").decode()

        token = f"{header}.{payload}.{signature}"
        self._token = token
        self._token_exp = exp
        return token

    @property
    def token(self) -> str:
        """유효한 JWT 토큰 반환 (만료 시 자동 갱신)"""
        if not self._token or time.time() > self._token_exp - 60:
            return self._generate_jwt()
        return self._token

    def _get_headers(self) -> dict:
        return {
            "Authorization": f"Bearer {self.token}",
            "Content-Type": "application/json",
        }

    async def _create_task(
        self,
        endpoint: str,
        payload: dict,
    ) -> str | None:
        """영상 생성 태스크 생성 → task_id 반환"""
        try:
            async with httpx.AsyncClient(timeout=30) as client:
                response = await client.post(
                    f"{KLING_API_BASE}{endpoint}",
                    headers=self._get_headers(),
                    json=payload,
                )

            if response.status_code == 200:
                data = response.json()
                task_id = data.get("data", {}).get("task_id")
                logger.info(f"Kling task created: {task_id}")
                return task_id
            else:
                logger.error(
                    f"Kling task creation failed: {response.status_code} {response.text}"
                )
                return None
        except Exception as e:
            logger.error(f"Kling API error: {e}")
            return None

    async def _poll_task(self, task_id: str) -> dict | None:
        """태스크 완료 대기 (폴링)"""
        for attempt in range(MAX_POLL_ATTEMPTS):
            try:
                async with httpx.AsyncClient(timeout=15) as client:
                    response = await client.get(
                        f"{KLING_API_BASE}/videos/tasks/{task_id}",
                        headers=self._get_headers(),
                    )

                if response.status_code != 200:
                    logger.warning(f"Kling poll error: {response.status_code}")
                    await asyncio.sleep(POLL_INTERVAL)
                    continue

                data = response.json().get("data", {})
                status = data.get("status")

                if status == "completed":
                    logger.info(f"Kling task completed: {task_id}")
                    return data
                elif status == "failed":
                    error = data.get("error", "unknown error")
                    logger.error(f"Kling task failed: {error}")
                    return None
                else:
                    # processing / pending
                    logger.debug(
                        f"Kling task {task_id} status: {status} "
                        f"(attempt {attempt + 1}/{MAX_POLL_ATTEMPTS})"
                    )
                    await asyncio.sleep(POLL_INTERVAL)

            except Exception as e:
                logger.warning(f"Kling poll exception: {e}")
                await asyncio.sleep(POLL_INTERVAL)

        logger.error(f"Kling task timed out: {task_id}")
        return None

    async def _download_video(
        self, video_url: str, filename: str, output_dir: Path | None = None
    ) -> Path | None:
        """생성된 영상 다운로드"""
        save_dir = output_dir or MEDIA_DIR
        save_dir.mkdir(parents=True, exist_ok=True)
        file_path = save_dir / f"{filename}.mp4"

        try:
            async with httpx.AsyncClient(timeout=120) as client:
                response = await client.get(video_url)

            if response.status_code == 200:
                file_path.write_bytes(response.content)
                logger.info(f"Video downloaded: {file_path}")
                return file_path
            else:
                logger.error(f"Video download failed: {response.status_code}")
                return None
        except Exception as e:
            logger.error(f"Video download error: {e}")
            return None

    async def text_to_video(
        self,
        prompt: str,
        filename: str,
        duration: int = 5,
        aspect_ratio: str = "9:16",
        output_dir: Path | None = None,
    ) -> Path | None:
        """텍스트→영상 생성

        Args:
            prompt: 영상 생성 프롬프트 (영문 권장)
            filename: 저장할 파일명 (확장자 제외)
            duration: 영상 길이 (초, 기본 5초)
            aspect_ratio: 화면 비율 ("9:16" 숏츠, "16:9" 일반)
            output_dir: 저장 디렉토리

        Returns:
            저장된 영상 파일 Path, 실패 시 None
        """
        payload = {
            "prompt": prompt,
            "duration": duration,
            "aspect_ratio": aspect_ratio,
        }

        task_id = await self._create_task("/videos/text2video", payload)
        if not task_id:
            return None

        result = await self._poll_task(task_id)
        if not result:
            return None

        # 결과에서 영상 URL 추출
        videos = result.get("videos", [])
        if not videos:
            logger.error("No video in Kling result")
            return None

        video_url = videos[0].get("url")
        if not video_url:
            return None

        return await self._download_video(video_url, filename, output_dir)

    async def image_to_video(
        self,
        image_path: str,
        prompt: str,
        filename: str,
        duration: int = 5,
        output_dir: Path | None = None,
    ) -> Path | None:
        """이미지→영상 생성

        Args:
            image_path: 입력 이미지 파일 경로
            prompt: 영상 생성 프롬프트
            filename: 저장할 파일명 (확장자 제외)
            duration: 영상 길이 (초)
            output_dir: 저장 디렉토리

        Returns:
            저장된 영상 파일 Path, 실패 시 None
        """
        import base64

        path = Path(image_path)
        if not path.exists():
            logger.error(f"Image file not found: {image_path}")
            return None

        image_b64 = base64.b64encode(path.read_bytes()).decode()

        payload = {
            "prompt": prompt,
            "duration": duration,
            "image": image_b64,
        }

        task_id = await self._create_task("/videos/image2video", payload)
        if not task_id:
            return None

        result = await self._poll_task(task_id)
        if not result:
            return None

        videos = result.get("videos", [])
        if not videos:
            logger.error("No video in Kling result")
            return None

        video_url = videos[0].get("url")
        if not video_url:
            return None

        return await self._download_video(video_url, filename, output_dir)
