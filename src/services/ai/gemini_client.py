"""Gemini 2.5 이미지 생성 클라이언트"""

import base64
import logging
from pathlib import Path

from google import genai
from google.genai import types

from src.core.config import settings, PROJECT_ROOT

logger = logging.getLogger(__name__)

MEDIA_DIR = PROJECT_ROOT / "storage" / "media" / "generated"
MEDIA_DIR.mkdir(parents=True, exist_ok=True)


class GeminiImageClient:
    """Gemini 2.5 Flash를 통한 이미지 생성"""

    def __init__(self, model: str = "gemini-2.0-flash-exp"):
        self._client = None
        self.model = model

    @property
    def client(self) -> genai.Client:
        """API 호출 시점에 클라이언트를 생성 (lazy init)"""
        if self._client is None:
            if not settings.gemini_api_key:
                raise ValueError("GEMINI_API_KEY가 설정되지 않았습니다")
            self._client = genai.Client(api_key=settings.gemini_api_key)
        return self._client

    async def generate_image(
        self,
        prompt: str,
        filename: str,
        output_dir: Path | None = None,
    ) -> Path | None:
        """프롬프트로 이미지 생성 → 파일 저장 → 경로 반환

        Args:
            prompt: 이미지 생성 프롬프트 (영문 권장)
            filename: 저장할 파일명 (확장자 제외)
            output_dir: 저장 디렉토리 (기본: storage/media/generated)

        Returns:
            저장된 이미지 파일의 Path, 실패 시 None
        """
        save_dir = output_dir or MEDIA_DIR
        save_dir.mkdir(parents=True, exist_ok=True)

        try:
            response = await self.client.aio.models.generate_content(
                model=self.model,
                contents=prompt,
                config=types.GenerateContentConfig(
                    response_modalities=["TEXT", "IMAGE"],
                ),
            )

            # 응답에서 이미지 파트 추출
            for part in response.candidates[0].content.parts:
                if part.inline_data and part.inline_data.mime_type.startswith("image/"):
                    ext = part.inline_data.mime_type.split("/")[-1]
                    if ext == "jpeg":
                        ext = "jpg"
                    file_path = save_dir / f"{filename}.{ext}"
                    file_path.write_bytes(part.inline_data.data)
                    logger.info(f"Image saved: {file_path}")
                    return file_path

            logger.warning("No image found in Gemini response")
            return None

        except Exception as e:
            logger.error(f"Gemini image generation failed: {e}")
            raise

    async def generate_images(
        self,
        prompts: list[dict],
        output_dir: Path | None = None,
    ) -> list[Path]:
        """여러 이미지를 순차 생성

        Args:
            prompts: [{"prompt": "...", "filename": "..."}, ...]
            output_dir: 저장 디렉토리

        Returns:
            성공한 이미지 파일 경로 목록
        """
        results = []
        for item in prompts:
            path = await self.generate_image(
                prompt=item["prompt"],
                filename=item["filename"],
                output_dir=output_dir,
            )
            if path:
                results.append(path)
        return results
