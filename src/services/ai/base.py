from abc import ABC, abstractmethod


class BaseTextAI(ABC):
    """텍스트 생성 AI 서비스 추상 인터페이스"""

    @abstractmethod
    async def generate(self, prompt: str, system: str = "") -> str:
        """프롬프트로 텍스트 생성"""
        ...
