import json
import logging
from datetime import datetime, timezone

from sqlalchemy.orm import Session

from src.agents.prompts import NAVER_BLOG_PROMPTS, SYSTEM_BEAUTY_EXPERT
from src.core.config import shop_config
from src.models.content import Content
from src.models.task import Task
from src.services.ai.claude_client import ClaudeClient
from src.services.ai.openai_client import OpenAIClient

logger = logging.getLogger(__name__)


class ContentAgent:
    """텍스트 콘텐츠 생성 에이전트

    - 네이버 블로그: Claude API (장문)
    - 인스타그램/유튜브: OpenAI GPT (짧은 카피) — Phase 2+에서 구현
    """

    def __init__(self):
        self.claude = ClaudeClient()
        self.gpt = OpenAIClient()

    def _build_system_prompt(self) -> str:
        tone = shop_config.tone
        return SYSTEM_BEAUTY_EXPERT.format(
            brand_voice=tone.get("brand_voice", "친근하고 전문적인"),
            formality=tone.get("formality", "존댓말"),
            target_audience=tone.get("target_audience", "20~40대 여성"),
            forbidden_words=", ".join(tone.get("forbidden_words", [])),
        )

    def _build_prompt(self, content_type: str, extra_data: dict) -> str:
        shop = shop_config.shop
        template = NAVER_BLOG_PROMPTS.get(content_type)
        if not template:
            raise ValueError(f"지원하지 않는 콘텐츠 유형: {content_type}")

        base_vars = {
            "shop_name": shop.get("name", ""),
            "shop_address": shop.get("address", ""),
            "shop_phone": shop.get("phone", ""),
            "shop_description": shop.get("description", ""),
        }

        if content_type == "시술후기":
            service = extra_data.get("service", {})
            base_vars.update({
                "service_name": service.get("name", ""),
                "service_description": service.get("description", ""),
                "service_price": service.get("price", ""),
            })
        elif content_type == "뷰티팁":
            base_vars.update({
                "category": extra_data.get("category", "스킨케어"),
                "keyword": extra_data.get("keyword", ""),
            })
        elif content_type == "이벤트공지":
            event = extra_data.get("event", {})
            base_vars.update({
                "event_name": event.get("name", ""),
                "event_description": event.get("description", ""),
                "event_period": event.get("period", ""),
                "event_benefit": event.get("benefit", ""),
            })
        elif content_type == "샵소개":
            services = shop.get("services", [])
            services_text = "\n".join(
                f"- {s.get('name', '')}: {s.get('price', '')}원 — {s.get('description', '')}"
                for s in (services or [])
            )
            base_vars["services_list"] = services_text or "시술 메뉴 정보 없음"

        return template.format(**base_vars)

    def _parse_response(self, text: str) -> dict:
        """AI 응답에서 JSON 추출"""
        text = text.strip()
        # JSON 블록 추출
        if "```json" in text:
            start = text.index("```json") + 7
            end = text.index("```", start)
            text = text[start:end].strip()
        elif "```" in text:
            start = text.index("```") + 3
            end = text.index("```", start)
            text = text[start:end].strip()

        return json.loads(text)

    async def generate_naver_blog(
        self, content_type: str, db: Session, extra_data: dict | None = None
    ) -> Content:
        """네이버 블로그 콘텐츠 생성"""
        extra_data = extra_data or {}

        # 작업 기록 시작
        task = Task(
            agent="content_agent",
            action=f"generate_naver_blog_{content_type}",
            status="running",
            started_at=datetime.now(timezone.utc),
        )
        db.add(task)
        db.commit()

        try:
            system_prompt = self._build_system_prompt()
            user_prompt = self._build_prompt(content_type, extra_data)

            logger.info(f"Generating naver_blog/{content_type} via Claude API")
            raw_response = await self.claude.generate(user_prompt, system=system_prompt)
            parsed = self._parse_response(raw_response)

            # 콘텐츠 저장
            content = Content(
                platform="naver_blog",
                content_type=content_type,
                title=parsed.get("title", ""),
                body=parsed.get("body", ""),
                metadata_={
                    "tags": parsed.get("tags", []),
                    "summary": parsed.get("summary", ""),
                },
                status="draft",
            )
            db.add(content)

            # 작업 완료
            task.content_id = content.id
            task.status = "success"
            task.completed_at = datetime.now(timezone.utc)
            db.commit()
            db.refresh(content)

            logger.info(f"Content created: {content.id} — {content.title}")
            return content

        except Exception as e:
            task.status = "failed"
            task.error_message = str(e)
            task.completed_at = datetime.now(timezone.utc)
            db.commit()
            logger.error(f"Content generation failed: {e}")
            raise
