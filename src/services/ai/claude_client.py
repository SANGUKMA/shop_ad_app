import anthropic

from src.core.config import settings
from src.services.ai.base import BaseTextAI


class ClaudeClient(BaseTextAI):
    """Claude API를 통한 텍스트 생성 (블로그 장문, 전문적 뷰티 팁)"""

    def __init__(self, model: str = "claude-sonnet-4-20250514"):
        self.client = anthropic.AsyncAnthropic(api_key=settings.anthropic_api_key)
        self.model = model

    async def generate(self, prompt: str, system: str = "") -> str:
        messages = [{"role": "user", "content": prompt}]
        kwargs = {
            "model": self.model,
            "max_tokens": 4096,
            "messages": messages,
        }
        if system:
            kwargs["system"] = system

        response = await self.client.messages.create(**kwargs)
        return response.content[0].text
