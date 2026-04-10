import logging
import logging.handlers
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles

from src.api.routers import contents, dashboard, kakao_webhook, schedules, shop
from src.core.config import PROJECT_ROOT
from src.core.database import init_db
from src.worker.scheduler import start_scheduler, stop_scheduler

# ── 로깅 설정 ──
LOG_DIR = PROJECT_ROOT / "logs"
LOG_DIR.mkdir(exist_ok=True)

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    handlers=[
        logging.StreamHandler(),
        logging.handlers.RotatingFileHandler(
            LOG_DIR / "app.log",
            maxBytes=5 * 1024 * 1024,  # 5MB
            backupCount=5,
            encoding="utf-8",
        ),
    ],
)
logger = logging.getLogger(__name__)

MEDIA_DIR = PROJECT_ROOT / "storage" / "media"
MEDIA_DIR.mkdir(parents=True, exist_ok=True)


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    start_scheduler()
    logger.info("DB initialized, scheduler started, server ready")
    yield
    stop_scheduler()


app = FastAPI(
    title="Beauty Shop Promo Agent",
    description=(
        "## 소규모 뷰티샵 홍보 자동화 에이전트\n\n"
        "AI로 네이버 블로그 / 인스타그램 / 유튜브 콘텐츠를 자동 생성하고, "
        "검수 후 플랫폼에 게시합니다.\n\n"
        "### 파이프라인 흐름\n"
        "1. **콘텐츠 생성** — Claude/GPT로 텍스트, Gemini로 이미지, Kling AI로 영상\n"
        "2. **자동 검수** — 금칙어, 본문 길이, 브랜드 가이드라인 체크\n"
        "3. **사용자 승인** — 대시보드에서 확인 후 승인/반려\n"
        "4. **플랫폼 게시** — 네이버 블로그, 인스타그램, 유튜브 자동 업로드\n"
    ),
    version="0.1.0",
    lifespan=lifespan,
    openapi_tags=[
        {
            "name": "contents",
            "description": "콘텐츠 생성 / 조회 / 수정 / 승인 / 반려 / 게시",
        },
        {
            "name": "schedules",
            "description": "자동 스케줄 관리 (cron 기반) 및 APScheduler 잡 조회",
        },
        {
            "name": "shop",
            "description": "샵 기본 정보, 톤앤매너, 시술 메뉴, 사진 관리",
        },
        {
            "name": "dashboard",
            "description": "통계, 작업 이력, 에러 로그 조회",
        },
        {
            "name": "webhook",
            "description": "카카오톡 메시지 트리거 (챗봇 스킬 서버)",
        },
    ],
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ── 글로벌 예외 핸들러 ──
@app.exception_handler(ValueError)
async def value_error_handler(request: Request, exc: ValueError):
    logger.warning(f"ValueError: {exc} | path={request.url.path}")
    return JSONResponse(status_code=400, content={"detail": str(exc)})


@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    logger.error(f"Unhandled error: {type(exc).__name__}: {exc} | path={request.url.path}")
    return JSONResponse(
        status_code=500,
        content={"detail": "서버 내부 오류가 발생했습니다. 로그를 확인해주세요."},
    )


# 미디어 파일 정적 서빙 (Instagram 공개 URL 용)
app.mount("/media", StaticFiles(directory=str(MEDIA_DIR)), name="media")

app.include_router(contents.router)
app.include_router(schedules.router)
app.include_router(shop.router)
app.include_router(dashboard.router)
app.include_router(kakao_webhook.router)


@app.get("/health", summary="서버 상태 확인", tags=["system"])
def health():
    """서버가 정상 동작 중인지 확인합니다."""
    return {"status": "ok"}
