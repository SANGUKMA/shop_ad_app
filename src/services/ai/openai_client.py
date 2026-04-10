import openai

from src.core.config import settings
from src.services.ai.base import BaseTextAI


class OpenAIClient(BaseTextAI):
    """OpenAI GPT를 통한 텍스트 생성 (인스타 캡션, 해시태그, 짧은 카피)"""

    def __init__(self, model: str = "gpt-4o"):
        self.client = openai.AsyncOpenAI(api_key=settings.openai_api_key)
        self.model = model

    async def generate(self, prompt: str, system: str = "") -> str:
        messages = []
        if system:
            messages.append({"role": "system", "content": system})
        messages.append({"role": "user", "content": prompt})

        response = await self.client.chat.completions.create(
            model=self.model,
            messages=messages,
            max_tokens=2048,
        )
        return response.choices[0].message.content
