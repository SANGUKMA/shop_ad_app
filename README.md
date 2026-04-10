# Beauty Shop Promo Agent

소규모 뷰티샵의 온라인 홍보를 자동화하는 멀티 에이전트 시스템.
네이버 블로그, 인스타그램, 유튜브에 콘텐츠를 자동 생성하고, 검수 후 업로드한다.

## 시스템 구성

```
트리거 (스케줄/수동/카카오톡)
  -> Orchestrator Agent
    -> Content Agent  (Claude/GPT -> 텍스트 생성)
    -> Media Agent    (Gemini 2.5 -> 이미지 / Kling AI -> 영상)
    -> Review Agent   (자동 품질 검수 -> 카카오톡 알림)
  -> 사용자 검수 (대시보드)
  -> Publisher Agent  (네이버/인스타/유튜브 업로드 -> 카카오톡 알림)
```

## 기술 스택

| 계층 | 기술 |
|------|------|
| 백엔드 | Python 3.12+, FastAPI, SQLAlchemy, SQLite |
| 프론트엔드 | Next.js 16, TypeScript, Tailwind CSS, shadcn/ui |
| 태스크 큐 | Huey (SQLite 브로커) |
| 스케줄러 | APScheduler |
| AI - 텍스트 | Claude API, OpenAI GPT |
| AI - 이미지 | Gemini 2.5 |
| AI - 영상 | Kling AI |
| 알림 | 카카오톡 "나에게 보내기" |
| 터널링 | ngrok (Instagram 이미지 공개 URL) |

## 설치

### 1. 백엔드

```bash
# Python 가상환경 생성 및 활성화
python -m venv .venv
.venv\Scripts\activate  # Windows
# source .venv/bin/activate  # macOS/Linux

# 의존성 설치
pip install -e .
```

### 2. 프론트엔드

```bash
cd dashboard
npm install
```

### 3. 환경 변수

`config/.env` 파일을 생성하고 API 키를 설정합니다:

```env
# AI API Keys (필수: 최소 1개)
ANTHROPIC_API_KEY=sk-ant-...
OPENAI_API_KEY=sk-...
GEMINI_API_KEY=AIza...
KLING_API_KEY=...

# 네이버 블로그 (Phase 3)
NAVER_CLIENT_ID=
NAVER_CLIENT_SECRET=
NAVER_BLOG_ACCESS_TOKEN=

# 인스타그램 (Phase 3)
INSTAGRAM_ACCESS_TOKEN=
INSTAGRAM_BUSINESS_ACCOUNT_ID=

# 유튜브 (Phase 3)
YOUTUBE_CLIENT_ID=
YOUTUBE_CLIENT_SECRET=
YOUTUBE_REFRESH_TOKEN=

# 카카오톡 알림 (Phase 5)
KAKAO_REST_API_KEY=
KAKAO_ACCESS_TOKEN=

# ngrok (Instagram용)
NGROK_AUTH_TOKEN=
```

각 플랫폼별 상세 설정 방법은 `docs/SETUP_GUIDE.md`를 참고하세요.

## 실행

### 백엔드 서버

```bash
# 백엔드 + 스케줄러 (프로젝트 루트에서)
uvicorn src.main:app --reload

# Huey 워커 (별도 터미널)
huey_consumer src.worker.huey
```

### 프론트엔드 대시보드

```bash
cd dashboard
npm run dev
```

- 백엔드: http://localhost:8000
- 대시보드: http://localhost:3000
- API 문서: http://localhost:8000/docs

## 사용법

### 대시보드

| 페이지 | 기능 |
|--------|------|
| `/` | 통계, 최근 작업, 활성 스케줄 |
| `/contents` | 콘텐츠 목록, 필터, 수동 생성 |
| `/contents/{id}` | 상세 보기, 편집, 승인/반려/게시 |
| `/schedules` | 스케줄 추가/수정/삭제, 활성 잡 확인 |
| `/settings` | 샵 정보, 톤앤매너, 시술 메뉴 관리 |

### 카카오톡 명령어

카카오톡 채널 웹훅(`/api/webhook/kakao`)으로 다음 명령어를 보낼 수 있습니다:

- `시술후기` - 네이버 블로그 시술후기 생성
- `뷰티팁` - 네이버 블로그 뷰티팁 생성
- `이벤트공지` - 네이버 블로그 이벤트공지 생성
- `샵소개` - 네이버 블로그 샵소개 생성
- `상태` - 현재 콘텐츠 현황 조회

### API 직접 호출

```bash
# 콘텐츠 생성
curl -X POST http://localhost:8000/api/contents/generate \
  -H "Content-Type: application/json" \
  -d '{"platform": "naver_blog", "content_type": "시술후기"}'

# 콘텐츠 승인
curl -X POST http://localhost:8000/api/contents/{id}/approve

# 콘텐츠 게시
curl -X POST http://localhost:8000/api/contents/{id}/publish
```

## 테스트

```bash
pytest tests/ -v
```

## 프로젝트 구조

```
ad_AI/
├── src/
│   ├── agents/             # 에이전트 (Orchestrator, Content, Media, Review, Publisher)
│   ├── adapters/           # 플랫폼 어댑터 (Naver, Instagram, YouTube)
│   ├── api/routers/        # FastAPI 라우터
│   ├── core/               # 설정, DB
│   ├── models/             # SQLAlchemy 모델
│   ├── services/
│   │   ├── ai/             # AI 클라이언트 (Claude, GPT, Gemini, Kling)
│   │   └── notification/   # 카카오톡 알림
│   ├── worker/             # Huey 태스크, APScheduler
│   └── main.py             # FastAPI 앱
├── dashboard/              # Next.js 프론트엔드
├── config/                 # YAML 설정, .env
├── tests/                  # pytest 테스트
├── logs/                   # 애플리케이션 로그
├── storage/media/          # 생성된 미디어 파일
└── docs/                   # 설계 문서
```

## 문서

- `ARCHITECTURE.md` - 시스템 아키텍처
- `AGENTS.md` - 에이전트 상세 설계
- `docs/PLANS.md` - 구현 로드맵
- `docs/DESIGN.md` - 설계 원칙
- `docs/FRONTEND.md` - 대시보드 UI 설계
- `docs/SETUP_GUIDE.md` - 플랫폼별 사전 작업 가이드
