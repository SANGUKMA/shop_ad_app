"""Media Agent — 이미지/영상 생성 (Gemini 2.5 + Kling AI)

플랫폼/콘텐츠 유형에 맞는 미디어를 자동 생성한다.
- 이미지: Gemini 2.5 (프로모션, 카드뉴스, 썸네일)
- 영상: Kling AI (숏츠, 릴스, 시술 영상)
"""

import logging
from datetime import datetime, timezone
from pathlib import Path

from sqlalchemy.orm import Session

from src.core.config import PROJECT_ROOT, shop_config
from src.models.task import Task
from src.services.ai.gemini_client import GeminiImageClient
from src.services.ai.kling_client import KlingClient

logger = logging.getLogger(__name__)

MEDIA_DIR = PROJECT_ROOT / "storage" / "media" / "generated"

# 플랫폼별 이미지 규격
IMAGE_SPECS = {
    "naver_blog": {
        "aspect_ratio": "16:9",
        "resolution": "1200x675",
        "count": 3,
    },
    "instagram": {
        "aspect_ratio": "1:1",
        "resolution": "1080x1080",
        "count": 1,
    },
    "youtube": {
        "aspect_ratio": "16:9",
        "resolution": "1280x720",
        "count": 1,
    },
}

# 콘텐츠 유형별 이미지 스타일 가이드
STYLE_GUIDES = {
    "시술후기": {
        "style": "clean, professional beauty salon photography style",
        "elements": "beauty treatment result, salon interior, warm lighting",
    },
    "뷰티팁": {
        "style": "bright, editorial beauty magazine style",
        "elements": "skincare products, beauty tips infographic, soft pastel tones",
    },
    "이벤트공지": {
        "style": "vibrant promotional banner style",
        "elements": "sale badge, discount text area, celebratory elements, bold colors",
    },
    "샵소개": {
        "style": "welcoming, modern salon interior photography",
        "elements": "salon entrance, treatment room, elegant interior design",
    },
}

# 영상 콘텐츠 유형
VIDEO_CONTENT_TYPES = {"숏츠", "릴스", "시술영상", "뷰티팁영상"}

# 영상 규격
VIDEO_SPECS = {
    "숏츠": {"aspect_ratio": "9:16", "duration": 5},
    "릴스": {"aspect_ratio": "9:16", "duration": 5},
    "시술영상": {"aspect_ratio": "16:9", "duration": 5},
    "뷰티팁영상": {"aspect_ratio": "16:9", "duration": 5},
}


class MediaAgent:
    """이미지/영상 생성 에이전트"""

    def __init__(self):
        self.gemini = GeminiImageClient()
        self.kling = KlingClient()

    def _build_image_prompt(
        self,
        content_type: str,
        platform: str,
        title: str,
        image_index: int,
    ) -> str:
        """콘텐츠 유형 + 플랫폼에 맞는 이미지 생성 프롬프트 작성"""
        spec = IMAGE_SPECS.get(platform, IMAGE_SPECS["naver_blog"])
        guide = STYLE_GUIDES.get(content_type, STYLE_GUIDES["시술후기"])
        shop_name = shop_config.shop.get("name", "Beauty Salon")

        prompt = (
            f"Create a high-quality {guide['style']} image for a Korean beauty salon blog post.\n"
            f"Blog title: \"{title}\"\n"
            f"Salon name: \"{shop_name}\"\n"
            f"Image elements: {guide['elements']}\n"
            f"Aspect ratio: {spec['aspect_ratio']}\n"
            f"This is image {image_index + 1} of {spec['count']} for the post.\n"
            f"Style: Professional, modern Korean beauty aesthetic. "
            f"No text overlay. No watermarks. Photorealistic quality."
        )

        if image_index == 0:
            prompt += "\nThis is the main/hero image — make it the most visually striking."
        elif platform == "naver_blog" and image_index == spec["count"] - 1:
            prompt += "\nThis is the closing image — warm and inviting atmosphere."

        return prompt

    def _build_video_prompt(
        self,
        content_type: str,
        title: str,
    ) -> str:
        """영상 생성 프롬프트 작성"""
        shop_name = shop_config.shop.get("name", "Beauty Salon")

        prompts_by_type = {
            "숏츠": (
                f"A short vertical video for a Korean beauty salon '{shop_name}'. "
                f"Topic: '{title}'. "
                f"Show a smooth, cinematic beauty treatment scene. "
                f"Warm salon lighting, clean aesthetic, modern Korean beauty style. "
                f"Camera slowly pans across the treatment. 5 seconds."
            ),
            "릴스": (
                f"A vertical Instagram Reel for beauty salon '{shop_name}'. "
                f"Topic: '{title}'. "
                f"Dynamic, trendy beauty content with smooth transitions. "
                f"Modern Korean salon aesthetic, warm tones. 5 seconds."
            ),
            "시술영상": (
                f"A horizontal beauty treatment video for '{shop_name}'. "
                f"Topic: '{title}'. "
                f"Professional beauty procedure demonstration. "
                f"Clean, clinical yet welcoming atmosphere. Steady camera. 5 seconds."
            ),
            "뷰티팁영상": (
                f"A horizontal beauty tip tutorial video for '{shop_name}'. "
                f"Topic: '{title}'. "
                f"Step-by-step skincare or beauty routine demonstration. "
                f"Bright, editorial lighting. Product closeups. 5 seconds."
            ),
        }

        return prompts_by_type.get(content_type, prompts_by_type["숏츠"])

    async def generate_images(
        self,
        content_id: str,
        platform: str,
        content_type: str,
        title: str,
        db: Session,
    ) -> list[str]:
        """콘텐츠에 맞는 이미지 세트를 생성

        Returns:
            생성된 이미지 파일의 상대 경로 목록
        """
        task = Task(
            content_id=content_id,
            agent="media_agent",
            action=f"generate_images_{platform}_{content_type}",
            status="running",
            started_at=datetime.now(timezone.utc),
        )
        db.add(task)
        db.commit()

        try:
            spec = IMAGE_SPECS.get(platform, IMAGE_SPECS["naver_blog"])
            count = spec["count"]

            output_dir = MEDIA_DIR / content_id
            output_dir.mkdir(parents=True, exist_ok=True)

            prompts = []
            for i in range(count):
                prompt = self._build_image_prompt(content_type, platform, title, i)
                prompts.append({
                    "prompt": prompt,
                    "filename": f"image_{i + 1}",
                })

            logger.info(f"Generating {count} images for {platform}/{content_type}")
            paths = await self.gemini.generate_images(prompts, output_dir=output_dir)

            relative_paths = [
                str(p.relative_to(PROJECT_ROOT)) for p in paths
            ]

            task.status = "success"
            task.completed_at = datetime.now(timezone.utc)
            db.commit()

            logger.info(f"Generated {len(relative_paths)} images for content {content_id}")
            return relative_paths

        except Exception as e:
            task.status = "failed"
            task.error_message = str(e)
            task.completed_at = datetime.now(timezone.utc)
            db.commit()
            logger.error(f"Image generation failed for {content_id}: {e}")
            raise

    async def generate_video(
        self,
        content_id: str,
        content_type: str,
        title: str,
        db: Session,
        source_image_path: str | None = None,
    ) -> str | None:
        """콘텐츠에 맞는 영상을 생성

        Args:
            content_id: 연결할 콘텐츠 ID
            content_type: 영상 콘텐츠 유형 (숏츠, 릴스, 시술영상, 뷰티팁영상)
            title: 콘텐츠 제목
            db: DB 세션
            source_image_path: 이미지→영상 변환 시 원본 이미지 경로

        Returns:
            생성된 영상의 상대 경로, 실패 시 None
        """
        task = Task(
            content_id=content_id,
            agent="media_agent",
            action=f"generate_video_{content_type}",
            status="running",
            started_at=datetime.now(timezone.utc),
        )
        db.add(task)
        db.commit()

        try:
            output_dir = MEDIA_DIR / content_id
            output_dir.mkdir(parents=True, exist_ok=True)

            spec = VIDEO_SPECS.get(content_type, VIDEO_SPECS["숏츠"])
            prompt = self._build_video_prompt(content_type, title)

            if source_image_path:
                # 이미지→영상
                logger.info(f"Generating video from image for {content_type}")
                path = await self.kling.image_to_video(
                    image_path=source_image_path,
                    prompt=prompt,
                    filename="video_1",
                    duration=spec["duration"],
                    output_dir=output_dir,
                )
            else:
                # 텍스트→영상
                logger.info(f"Generating video from text for {content_type}")
                path = await self.kling.text_to_video(
                    prompt=prompt,
                    filename="video_1",
                    duration=spec["duration"],
                    aspect_ratio=spec["aspect_ratio"],
                    output_dir=output_dir,
                )

            if path:
                relative_path = str(path.relative_to(PROJECT_ROOT))
                task.status = "success"
                task.completed_at = datetime.now(timezone.utc)
                db.commit()
                logger.info(f"Video generated for content {content_id}: {relative_path}")
                return relative_path
            else:
                task.status = "failed"
                task.error_message = "영상 생성 결과 없음"
                task.completed_at = datetime.now(timezone.utc)
                db.commit()
                return None

        except Exception as e:
            task.status = "failed"
            task.error_message = str(e)
            task.completed_at = datetime.now(timezone.utc)
            db.commit()
            logger.error(f"Video generation failed for {content_id}: {e}")
            raise

    def is_video_content(self, content_type: str) -> bool:
        """영상 콘텐츠 유형인지 확인"""
        return content_type in VIDEO_CONTENT_TYPES
