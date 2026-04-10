"""카카오톡 메시지 트리거 웹훅

카카오톡 채널로 받은 메시지를 분석하여 콘텐츠 생성을 트리거한다.

지원 명령어:
- "블로그 시술후기" → naver_blog / 시술후기 생성
- "블로그 뷰티팁" → naver_blog / 뷰티팁 생성
- "블로그 이벤트" → naver_blog / 이벤트공지 생성
- "블로그 샵소개" → naver_blog / 샵소개 생성
- "상태" → 현재 콘텐츠 현황 반환
"""

import hashlib
import hmac
import logging

from fastapi import APIRouter, Depends, Header, HTTPException, Request
from sqlalchemy import func
from sqlalchemy.orm import Session

from src.core.config import settings
from src.core.database import get_db
from src.models.content import Content
from src.services.notification.kakao_client import KakaoClient
from src.worker.tasks import generate_content_task

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/webhook", tags=["webhook"])

kakao = KakaoClient()

# 명령어 → (platform, content_type) 매핑
COMMAND_MAP = {
    "블로그 시술후기": ("naver_blog", "시술후기"),
    "블로그 뷰티팁": ("naver_blog", "뷰티팁"),
    "블로그 이벤트": ("naver_blog", "이벤트공지"),
    "블로그 샵소개": ("naver_blog", "샵소개"),
    "시술후기": ("naver_blog", "시술후기"),
    "뷰티팁": ("naver_blog", "뷰티팁"),
    "이벤트공지": ("naver_blog", "이벤트공지"),
    "샵소개": ("naver_blog", "샵소개"),
}


def _parse_command(text: str) -> tuple[str, str] | None:
    """메시지 텍스트에서 명령어 파싱"""
    text = text.strip()
    for cmd, (platform, content_type) in COMMAND_MAP.items():
        if cmd in text:
            return platform, content_type
    return None


@router.post(
    "/kakao",
    summary="카카오톡 메시지 수신",
    description=(
        "카카오 챗봇 스킬 서버 엔드포인트.\n\n"
        "**지원 명령어:**\n"
        "- `시술후기` / `뷰티팁` / `이벤트공지` / `샵소개` → 콘텐츠 생성\n"
        "- `상태` → 현재 콘텐츠 현황 조회"
    ),
)
async def kakao_webhook(request: Request, db: Session = Depends(get_db)):
    try:
        body = await request.json()
    except Exception:
        raise HTTPException(400, "Invalid JSON")

    # 카카오 스킬 요청 형식에서 사용자 발화 추출
    user_request = body.get("userRequest", {})
    utterance = user_request.get("utterance", "").strip()

    if not utterance:
        return _skill_response("메시지를 이해하지 못했습니다.")

    logger.info(f"Kakao webhook received: {utterance}")

    # "상태" 명령어 처리
    if utterance == "상태":
        return await _handle_status(db)

    # 콘텐츠 생성 명령어 처리
    parsed = _parse_command(utterance)
    if parsed:
        platform, content_type = parsed
        return await _handle_generate(platform, content_type)

    # 도움말
    return _skill_response(
        "사용 가능한 명령어:\n"
        "- 시술후기\n"
        "- 뷰티팁\n"
        "- 이벤트공지\n"
        "- 샵소개\n"
        "- 상태"
    )


async def _handle_generate(platform: str, content_type: str) -> dict:
    """콘텐츠 생성 트리거"""
    try:
        generate_content_task(platform, content_type, None)
        logger.info(f"Kakao trigger: {platform}/{content_type}")

        await kakao.notify_review_request(
            content_id="(생성 중)",
            platform=platform,
            content_type=content_type,
            title=f"카카오톡 요청: {content_type}",
        )

        return _skill_response(
            f"{content_type} 콘텐츠 생성을 시작했습니다.\n"
            f"완료되면 알림을 보내드리겠습니다."
        )
    except Exception as e:
        logger.error(f"Kakao trigger failed: {e}")
        return _skill_response(f"생성 요청 실패: {str(e)[:100]}")


async def _handle_status(db: Session) -> dict:
    """현재 콘텐츠 현황 조회"""
    total = db.query(func.count(Content.id)).scalar() or 0
    by_status = dict(
        db.query(Content.status, func.count(Content.id))
        .group_by(Content.status)
        .all()
    )

    status_text = "\n".join(
        f"- {status}: {count}건"
        for status, count in sorted(by_status.items())
    )

    return _skill_response(
        f"콘텐츠 현황 (총 {total}건)\n\n{status_text or '아직 콘텐츠가 없습니다.'}"
    )


def _skill_response(text: str) -> dict:
    """카카오 스킬 응답 형식"""
    return {
        "version": "2.0",
        "template": {
            "outputs": [
                {
                    "simpleText": {
                        "text": text,
                    }
                }
            ]
        },
    }
