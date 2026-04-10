"""카카오톡 "나에게 보내기" 알림 클라이언트

카카오톡 REST API를 통해 나에게 메시지를 보낸다.
- 검수 요청 알림: 새 콘텐츠가 검수 대기 상태일 때
- 게시 완료 알림: 콘텐츠가 플랫폼에 게시되었을 때
- 에러 알림: 파이프라인 실패 시

API 문서: https://developers.kakao.com/docs/latest/ko/message/rest-api#default-template-msg-me
"""

import logging

import httpx

from src.core.config import settings

logger = logging.getLogger(__name__)

KAKAO_SEND_ME_URL = "https://kapi.kakao.com/v2/api/talk/memo/default/send"
KAKAO_TOKEN_REFRESH_URL = "https://kauth.kakao.com/oauth/token"


class KakaoClient:
    """카카오톡 "나에게 보내기" 클라이언트"""

    def __init__(self):
        self._access_token = settings.kakao_access_token

    @property
    def _available(self) -> bool:
        return bool(self._access_token)

    def _get_headers(self) -> dict:
        return {"Authorization": f"Bearer {self._access_token}"}

    async def _refresh_token(self) -> bool:
        """Access Token 갱신 (Refresh Token 사용)"""
        refresh_token = getattr(settings, "kakao_refresh_token", "")
        if not refresh_token or not settings.kakao_rest_api_key:
            return False

        try:
            async with httpx.AsyncClient(timeout=10) as client:
                response = await client.post(
                    KAKAO_TOKEN_REFRESH_URL,
                    data={
                        "grant_type": "refresh_token",
                        "client_id": settings.kakao_rest_api_key,
                        "refresh_token": refresh_token,
                    },
                )
            if response.status_code == 200:
                data = response.json()
                self._access_token = data.get("access_token", "")
                logger.info("Kakao access token refreshed")
                return True
            else:
                logger.error(f"Kakao token refresh failed: {response.status_code}")
                return False
        except Exception as e:
            logger.error(f"Kakao token refresh error: {e}")
            return False

    async def _send_text(self, text: str, link_url: str | None = None) -> bool:
        """텍스트 메시지 전송"""
        if not self._available:
            logger.warning("카카오톡 알림 건너뜀: KAKAO_ACCESS_TOKEN 미설정")
            return False

        import json

        template = {
            "object_type": "text",
            "text": text,
            "link": {
                "web_url": link_url or "http://localhost:3000",
                "mobile_web_url": link_url or "http://localhost:3000",
            },
            "button_title": "대시보드 열기" if not link_url else "확인하기",
        }

        try:
            async with httpx.AsyncClient(timeout=10) as client:
                response = await client.post(
                    KAKAO_SEND_ME_URL,
                    headers=self._get_headers(),
                    data={"template_object": json.dumps(template)},
                )

            if response.status_code == 200:
                logger.info(f"Kakao notification sent: {text[:50]}...")
                return True
            elif response.status_code == 401:
                # 토큰 만료 → 갱신 후 재시도
                if await self._refresh_token():
                    return await self._send_text(text, link_url)
                logger.error("Kakao auth failed after token refresh")
                return False
            else:
                logger.error(
                    f"Kakao send failed: {response.status_code} {response.text}"
                )
                return False

        except Exception as e:
            logger.error(f"Kakao send error: {e}")
            return False

    async def notify_review_request(
        self,
        content_id: str,
        platform: str,
        content_type: str,
        title: str,
    ) -> bool:
        """검수 요청 알림"""
        text = (
            f"[검수 요청] 새 콘텐츠가 생성되었습니다.\n\n"
            f"플랫폼: {platform}\n"
            f"유형: {content_type}\n"
            f"제목: {title}\n\n"
            f"대시보드에서 검수해주세요."
        )
        return await self._send_text(
            text, f"http://localhost:3000/contents/{content_id}"
        )

    async def notify_published(
        self,
        platform: str,
        title: str,
        published_url: str | None = None,
    ) -> bool:
        """게시 완료 알림"""
        text = (
            f"[게시 완료] 콘텐츠가 업로드되었습니다.\n\n"
            f"플랫폼: {platform}\n"
            f"제목: {title}"
        )
        if published_url:
            text += f"\n\n{published_url}"
        return await self._send_text(text, published_url)

    async def notify_error(
        self,
        agent: str,
        action: str,
        error_message: str,
    ) -> bool:
        """에러 알림"""
        text = (
            f"[에러 발생] 작업이 실패했습니다.\n\n"
            f"에이전트: {agent}\n"
            f"작업: {action}\n"
            f"에러: {error_message[:200]}"
        )
        return await self._send_text(text)
