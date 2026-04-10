from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from src.agents.orchestrator import OrchestratorAgent
from src.agents.publisher_agent import PublisherAgent
from src.api.schemas import ContentResponse, ContentUpdateRequest, GenerateRequest
from src.core.database import get_db
from src.models.content import Content

router = APIRouter(prefix="/api/contents", tags=["contents"])
orchestrator = OrchestratorAgent()
publisher = PublisherAgent()


@router.post(
    "/generate",
    response_model=ContentResponse,
    summary="콘텐츠 생성",
    description=(
        "AI 파이프라인으로 콘텐츠를 생성합니다.\n\n"
        "**흐름:** 텍스트 생성(Claude) → 이미지 생성(Gemini) → 자동 품질 검수\n\n"
        "- `platform`: naver_blog / instagram / youtube\n"
        "- `content_type`: 시술후기 / 뷰티팁 / 이벤트공지 / 샵소개\n"
        "- 생성 완료 후 status가 `reviewing`(검수 대기)이 됩니다."
    ),
)
async def generate_content(req: GenerateRequest, db: Session = Depends(get_db)):
    if req.platform not in ("naver_blog",):
        raise HTTPException(400, f"현재 naver_blog만 지원합니다: {req.platform}")

    content = await orchestrator.run_pipeline(
        platform=req.platform,
        content_type=req.content_type,
        db=db,
        extra_data=req.extra_data,
    )
    return content.to_dict()


@router.get(
    "",
    response_model=list[ContentResponse],
    summary="콘텐츠 목록 조회",
    description="필터 조건으로 콘텐츠 목록을 조회합니다. platform, status로 필터링 가능.",
)
def list_contents(
    platform: str | None = None,
    status: str | None = None,
    limit: int = 20,
    offset: int = 0,
    db: Session = Depends(get_db),
):
    query = db.query(Content)
    if platform:
        query = query.filter(Content.platform == platform)
    if status:
        query = query.filter(Content.status == status)
    query = query.order_by(Content.created_at.desc())
    items = query.offset(offset).limit(limit).all()
    return [c.to_dict() for c in items]


@router.get(
    "/{content_id}",
    response_model=ContentResponse,
    summary="콘텐츠 상세 조회",
)
def get_content(content_id: str, db: Session = Depends(get_db)):
    content = db.query(Content).filter(Content.id == content_id).first()
    if not content:
        raise HTTPException(404, "콘텐츠를 찾을 수 없습니다")
    return content.to_dict()


@router.put(
    "/{content_id}",
    response_model=ContentResponse,
    summary="콘텐츠 수정",
    description="제목, 본문, 메타데이터를 수정합니다. 변경할 필드만 전달하면 됩니다.",
)
def update_content(
    content_id: str, req: ContentUpdateRequest, db: Session = Depends(get_db)
):
    content = db.query(Content).filter(Content.id == content_id).first()
    if not content:
        raise HTTPException(404, "콘텐츠를 찾을 수 없습니다")

    if req.title is not None:
        content.title = req.title
    if req.body is not None:
        content.body = req.body
    if req.metadata is not None:
        content.metadata_ = req.metadata

    db.commit()
    db.refresh(content)
    return content.to_dict()


@router.post(
    "/{content_id}/approve",
    response_model=ContentResponse,
    summary="콘텐츠 승인",
    description="검수 대기(reviewing) 상태의 콘텐츠를 승인합니다. 승인 후 '즉시 게시'가 가능합니다.",
)
def approve_content(content_id: str, db: Session = Depends(get_db)):
    content = db.query(Content).filter(Content.id == content_id).first()
    if not content:
        raise HTTPException(404, "콘텐츠를 찾을 수 없습니다")
    content.status = "approved"
    db.commit()
    db.refresh(content)
    return content.to_dict()


@router.post(
    "/{content_id}/reject",
    response_model=ContentResponse,
    summary="콘텐츠 반려",
    description="콘텐츠를 반려합니다. status가 `rejected`로 변경됩니다.",
)
def reject_content(content_id: str, db: Session = Depends(get_db)):
    content = db.query(Content).filter(Content.id == content_id).first()
    if not content:
        raise HTTPException(404, "콘텐츠를 찾을 수 없습니다")
    content.status = "rejected"
    db.commit()
    db.refresh(content)
    return content.to_dict()


@router.post(
    "/{content_id}/publish",
    response_model=ContentResponse,
    summary="콘텐츠 즉시 게시",
    description=(
        "승인된 콘텐츠를 해당 플랫폼에 즉시 게시합니다.\n\n"
        "- 승인(approved) 상태에서만 실행 가능\n"
        "- 최대 3회 재시도 후 실패 시 approved로 복귀\n"
        "- 성공 시 published_url에 게시 URL 저장"
    ),
)
async def publish_content(content_id: str, db: Session = Depends(get_db)):
    content = db.query(Content).filter(Content.id == content_id).first()
    if not content:
        raise HTTPException(404, "콘텐츠를 찾을 수 없습니다")
    if content.status != "approved":
        raise HTTPException(400, f"승인된 콘텐츠만 게시 가능합니다 (현재: {content.status})")

    content = await publisher.publish_content(content_id, db)
    return content.to_dict()
