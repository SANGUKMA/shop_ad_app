from pydantic import BaseModel


class GenerateRequest(BaseModel):
    platform: str = "naver_blog"
    content_type: str  # 시술후기, 뷰티팁, 이벤트공지, 샵소개
    extra_data: dict | None = None


class ContentResponse(BaseModel):
    id: str
    platform: str
    content_type: str
    title: str
    body: str
    metadata: dict | None
    status: str
    created_at: str | None
    published_at: str | None
    published_url: str | None


class ContentUpdateRequest(BaseModel):
    title: str | None = None
    body: str | None = None
    metadata: dict | None = None
