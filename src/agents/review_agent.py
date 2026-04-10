"""Review Agent — 콘텐츠 품질 검수 및 승인 관리

자동 품질 체크:
- 금칙어 검사
- 본문 길이 검증
- 필수 요소 확인 (제목, 본문, 태그)
- 브랜드 가이드라인 준수 여부

통과 → status를 'reviewing'으로 전환 (사용자 검수 대기)
실패 → 실패 사유 반환 (Orchestrator가 재생성 결정)
"""

import logging
import re
from dataclasses import dataclass, field
from datetime import datetime, timezone

from sqlalchemy.orm import Session

from src.core.config import shop_config
from src.models.content import Content
from src.models.task import Task
from src.services.notification.kakao_client import KakaoClient

logger = logging.getLogger(__name__)


@dataclass
class ReviewResult:
    """품질 검수 결과"""
    passed: bool
    score: int  # 0~100
    issues: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)

    def to_dict(self) -> dict:
        return {
            "passed": self.passed,
            "score": self.score,
            "issues": self.issues,
            "warnings": self.warnings,
        }


# 콘텐츠 유형별 본문 길이 기준 (최소, 최대)
LENGTH_REQUIREMENTS = {
    "시술후기": (1200, 2500),
    "뷰티팁": (1000, 2200),
    "이벤트공지": (600, 1500),
    "샵소개": (1200, 2500),
}

# 통과 기준 점수
PASS_THRESHOLD = 60


class ReviewAgent:
    """콘텐츠 품질 검수 에이전트"""

    def __init__(self):
        self.kakao = KakaoClient()

    def _check_forbidden_words(self, text: str) -> list[str]:
        """금칙어 검사"""
        forbidden = shop_config.tone.get("forbidden_words", [])
        found = []
        for word in forbidden:
            if word in text:
                found.append(f"금칙어 발견: '{word}'")
        return found

    def _check_length(self, body: str, content_type: str) -> list[str]:
        """본문 길이 검증"""
        issues = []
        # HTML 태그 제거 후 순수 텍스트 길이 측정
        plain_text = re.sub(r"<[^>]+>", "", body)
        plain_text = re.sub(r"\s+", " ", plain_text).strip()
        length = len(plain_text)

        min_len, max_len = LENGTH_REQUIREMENTS.get(content_type, (500, 3000))

        if length < min_len:
            issues.append(f"본문이 너무 짧습니다 ({length}자, 최소 {min_len}자)")
        elif length > max_len:
            issues.append(f"본문이 너무 깁니다 ({length}자, 최대 {max_len}자)")

        return issues

    def _check_required_fields(self, content: Content) -> list[str]:
        """필수 필드 검증"""
        issues = []
        if not content.title or len(content.title.strip()) < 5:
            issues.append("제목이 없거나 너무 짧습니다 (최소 5자)")
        if not content.body or len(content.body.strip()) < 100:
            issues.append("본문이 없거나 너무 짧습니다 (최소 100자)")

        metadata = content.metadata_ or {}
        tags = metadata.get("tags", [])
        if len(tags) < 2:
            issues.append(f"태그가 부족합니다 ({len(tags)}개, 최소 2개)")

        return issues

    def _check_brand_guidelines(self, text: str) -> list[str]:
        """브랜드 가이드라인 검사"""
        warnings = []
        tone = shop_config.tone

        # 존댓말 검사 (간단한 휴리스틱)
        if tone.get("formality") == "존댓말":
            # 반말 패턴 감지
            casual_patterns = [
                r"[가-힣]+야\b",
                r"[가-힣]+냐\b",
                r"[가-힣]+해라\b",
                r"\b알겠지\b",
            ]
            for pattern in casual_patterns:
                if re.search(pattern, text):
                    warnings.append("반말 표현이 감지되었습니다 (존댓말 설정)")
                    break

        return warnings

    def _calculate_score(self, issues: list[str], warnings: list[str]) -> int:
        """품질 점수 산출 (100점 만점)"""
        score = 100
        score -= len(issues) * 20      # 이슈 1건당 -20점
        score -= len(warnings) * 5     # 경고 1건당 -5점
        return max(0, min(100, score))

    def review(self, content: Content) -> ReviewResult:
        """콘텐츠 자동 품질 검수

        Args:
            content: 검수 대상 콘텐츠

        Returns:
            ReviewResult (통과 여부, 점수, 이슈 목록)
        """
        full_text = f"{content.title} {content.body}"
        issues = []
        warnings = []

        # 1. 필수 필드 검증
        issues.extend(self._check_required_fields(content))

        # 2. 금칙어 검사
        issues.extend(self._check_forbidden_words(full_text))

        # 3. 본문 길이 검증
        issues.extend(self._check_length(content.body, content.content_type))

        # 4. 브랜드 가이드라인
        warnings.extend(self._check_brand_guidelines(full_text))

        score = self._calculate_score(issues, warnings)
        passed = score >= PASS_THRESHOLD

        return ReviewResult(
            passed=passed,
            score=score,
            issues=issues,
            warnings=warnings,
        )

    async def review_content(
        self,
        content_id: str,
        db: Session,
    ) -> ReviewResult:
        """콘텐츠를 검수하고 상태를 업데이트

        Args:
            content_id: 검수 대상 콘텐츠 ID
            db: DB 세션

        Returns:
            ReviewResult
        """
        task = Task(
            content_id=content_id,
            agent="review_agent",
            action="auto_review",
            status="running",
            started_at=datetime.now(timezone.utc),
        )
        db.add(task)
        db.commit()

        try:
            content = db.query(Content).filter(Content.id == content_id).first()
            if not content:
                raise ValueError(f"콘텐츠를 찾을 수 없습니다: {content_id}")

            result = self.review(content)

            # 검수 결과를 메타데이터에 저장
            metadata = content.metadata_ or {}
            metadata["review"] = result.to_dict()
            content.metadata_ = metadata

            if result.passed:
                content.status = "reviewing"  # 사용자 검수 대기
                logger.info(
                    f"Content {content_id} passed auto-review "
                    f"(score: {result.score}, warnings: {len(result.warnings)})"
                )
                # 카카오톡 검수 요청 알림
                await self.kakao.notify_review_request(
                    content_id=content.id,
                    platform=content.platform,
                    content_type=content.content_type,
                    title=content.title,
                )
            else:
                logger.warning(
                    f"Content {content_id} failed auto-review "
                    f"(score: {result.score}, issues: {result.issues})"
                )

            task.status = "success"
            task.completed_at = datetime.now(timezone.utc)
            db.commit()
            db.refresh(content)

            return result

        except Exception as e:
            task.status = "failed"
            task.error_message = str(e)
            task.completed_at = datetime.now(timezone.utc)
            db.commit()
            logger.error(f"Review failed for {content_id}: {e}")
            raise
