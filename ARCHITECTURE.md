# ARCHITECTURE.md — 시스템 아키텍처

## 시스템 개요

뷰티샵 홍보 에이전트는 Python 기반의 멀티 에이전트 시스템으로,
로컬 PC에서 실행되며 웹 대시보드와 카카오톡을 통해 관리한다.

---

## 기술 스택

| 계층 | 기술 | 용도 |
|------|------|------|
| **런타임** | Python 3.12+ | 메인 에이전트 로직 |
| **웹 프레임워크** | FastAPI | 대시보드 백엔드 API |
| **프론트엔드** | Next.js (TypeScript) | 웹 대시보드 UI |
| **태스크 큐** | Huey (SQLite 브로커) | 비동기 작업 처리 (Windows 호환) |
| **데이터베이스** | SQLite | 콘텐츠/작업 이력 저장 |
| **AI - 텍스트** | Claude API, OpenAI GPT | 텍스트 콘텐츠 생성 |
| **AI - 이미지** | Gemini 2.5 | 이미지 생성 |
| **AI - 영상** | Kling AI | 영상 생성 |
| **알림** | 카카오톡 API | 검수 알림, 업로드 알림 |
| **스케줄러** | APScheduler | cron 기반 자동 스케줄링 (Windows 호환) |
| **터널링** | ngrok (pyngrok) | Instagram 이미지 공개 URL 서빙 |

---

## 계층 구조

```
┌─────────────────────────────────────────────┐
│              Presentation Layer              │
│  ┌─────────────────┐  ┌──────────────────┐  │
│  │  Web Dashboard  │  │  KakaoTalk Bot   │  │
│  │  (Next.js)      │  │  (Webhook)       │  │
│  └────────┬────────┘  └────────┬─────────┘  │
└───────────┼────────────────────┼────────────┘
            │                    │
┌───────────▼────────────────────▼────────────┐
│               API Layer (FastAPI)            │
│  ┌──────────┐ ┌──────────┐ ┌─────────────┐  │
│  │ Content  │ │ Schedule │ │   Shop      │  │
│  │ API      │ │ API      │ │   Config API│  │
│  └──────────┘ └──────────┘ └─────────────┘  │
└─────────────────────┬───────────────────────┘
                      │
┌─────────────────────▼───────────────────────┐
│             Agent Layer (Core)               │
│  ┌──────────────────────────────────────┐    │
│  │         Orchestrator Agent           │    │
│  └──┬──────────┬──────────┬─────────────┘    │
│     │          │          │                  │
│  ┌──▼───┐  ┌──▼───┐  ┌───▼────┐             │
│  │Content│  │Media │  │Review  │             │
│  │Agent  │  │Agent │  │Agent   │             │
│  └──┬────┘  └──┬───┘  └───┬────┘             │
│     └──────────┴───────────┘                 │
│                │                             │
│  ┌─────────────▼────────────────┐            │
│  │      Publisher Agent         │            │
│  └──┬──────────┬──────────┬─────┘            │
│     │          │          │                  │
│  ┌──▼───┐  ┌──▼───┐  ┌───▼────┐             │
│  │Naver │  │Insta │  │YouTube │             │
│  └──────┘  └──────┘  └────────┘             │
└─────────────────────────────────────────────┘
                      │
┌─────────────────────▼───────────────────────┐
│           Infrastructure Layer               │
│  ┌────────┐  ┌────────┐  ┌────────────────┐│
│  │ SQLite │  │ Huey   │  │ File Storage   ││
│  │ (DB)   │  │(SQLite)│  │ (미디어 파일)  ││
│  └────────┘  └────────┘  └────────────────┘│
└─────────────────────────────────────────────┘
                      │
┌─────────────────────▼───────────────────────┐
│           External Services                  │
│  ┌────────┐ ┌──────┐ ┌───────┐ ┌─────────┐  │
│  │Claude  │ │GPT   │ │Gemini │ │Kling AI │  │
│  │API     │ │API   │ │2.5    │ │         │  │
│  └────────┘ └──────┘ └───────┘ └─────────┘  │
│  ┌────────┐ ┌──────────┐ ┌──────────────┐   │
│  │Naver   │ │Instagram │ │YouTube       │   │
│  │Blog API│ │Graph API │ │Data API v3   │   │
│  └────────┘ └──────────┘ └──────────────┘   │
│  ┌──────────────┐                            │
│  │KakaoTalk API │                            │
│  └──────────────┘                            │
└─────────────────────────────────────────────┘
```

---

## 데이터 모델

### contents (콘텐츠)

| 필드 | 타입 | 설명 |
|------|------|------|
| id | UUID | PK |
| platform | ENUM | naver_blog, instagram, youtube |
| content_type | VARCHAR | 시술후기, 카드뉴스, 숏츠 등 |
| title | TEXT | 제목 |
| body | TEXT | 본문 (HTML/마크다운) |
| media_paths | JSON | 첨부 미디어 파일 경로 목록 |
| metadata | JSON | 해시태그, 태그, 카테고리 등 |
| status | ENUM | draft, generating, reviewing, approved, rejected, publishing, published |
| created_at | DATETIME | 생성 시각 |
| published_at | DATETIME | 게시 시각 |
| published_url | TEXT | 게시 URL |

### schedules (스케줄)

| 필드 | 타입 | 설명 |
|------|------|------|
| id | UUID | PK |
| platform | ENUM | 대상 플랫폼 |
| content_type | VARCHAR | 콘텐츠 유형 |
| cron_expression | VARCHAR | cron 표현식 |
| is_active | BOOLEAN | 활성 여부 |
| last_run_at | DATETIME | 마지막 실행 시각 |
| next_run_at | DATETIME | 다음 실행 시각 |

### shop_info (샵 정보)

| 필드 | 타입 | 설명 |
|------|------|------|
| id | UUID | PK |
| name | VARCHAR | 샵 이름 |
| address | TEXT | 주소 |
| phone | VARCHAR | 연락처 |
| description | TEXT | 샵 소개 |
| services | JSON | 시술 메뉴 (이름, 가격, 설명) |
| photos | JSON | 시술 사진 경로 목록 |
| tone_config | JSON | 톤앤매너 설정 |

### tasks (작업 이력)

| 필드 | 타입 | 설명 |
|------|------|------|
| id | UUID | PK |
| content_id | UUID | FK → contents |
| agent | VARCHAR | 담당 에이전트 |
| action | VARCHAR | 수행 작업 |
| status | ENUM | pending, running, success, failed |
| error_message | TEXT | 에러 메시지 |
| started_at | DATETIME | 시작 시각 |
| completed_at | DATETIME | 완료 시각 |

---

## API 설계

### Content API

| Method | Endpoint | 설명 |
|--------|----------|------|
| POST | `/api/contents/generate` | 콘텐츠 생성 요청 (수동 트리거) |
| GET | `/api/contents` | 콘텐츠 목록 조회 |
| GET | `/api/contents/{id}` | 콘텐츠 상세 조회 |
| PUT | `/api/contents/{id}` | 콘텐츠 수정 |
| POST | `/api/contents/{id}/approve` | 콘텐츠 승인 |
| POST | `/api/contents/{id}/reject` | 콘텐츠 반려 (수정 요청) |
| POST | `/api/contents/{id}/publish` | 콘텐츠 즉시 게시 |

### Schedule API

| Method | Endpoint | 설명 |
|--------|----------|------|
| GET | `/api/schedules` | 스케줄 목록 |
| POST | `/api/schedules` | 스케줄 생성 |
| PUT | `/api/schedules/{id}` | 스케줄 수정 |
| DELETE | `/api/schedules/{id}` | 스케줄 삭제 |
| GET | `/api/schedules/jobs` | APScheduler 활성 잡 목록 |

### Shop Config API

| Method | Endpoint | 설명 |
|--------|----------|------|
| GET | `/api/shop` | 샵 정보 조회 |
| PUT | `/api/shop` | 샵 정보 수정 |
| POST | `/api/shop/services` | 시술 메뉴 추가 |
| POST | `/api/shop/photos` | 사진 업로드 |

### Dashboard API

| Method | Endpoint | 설명 |
|--------|----------|------|
| GET | `/api/dashboard/stats` | 통계 (생성/게시 현황) |
| GET | `/api/dashboard/tasks` | 작업 이력 |
| GET | `/api/dashboard/errors` | 에러 로그 |

---

## 핵심 흐름: 콘텐츠 생성→게시

```
1. 트리거 (스케줄 or 수동)
   │
2. Orchestrator → Content Agent
   │  "네이버 블로그용 시술후기 작성해줘"
   │
3. Content Agent → Claude API / GPT
   │  텍스트 생성 → 구조화된 JSON 반환
   │
4. Orchestrator → Media Agent
   │  "본문에 맞는 이미지 3장 생성해줘"
   │
5. Media Agent → Gemini 2.5
   │  이미지 생성 → 파일 저장 → 경로 반환
   │
6. Orchestrator → Review Agent
   │  텍스트 + 이미지 패키지 전달
   │
7. Review Agent
   │  ├─ 자동 품질 체크
   │  ├─ 대시보드에 등록
   │  └─ 카카오톡 알림: "새 콘텐츠 검수 요청"
   │
8. 사용자 검수 (대시보드)
   │  ├─ 승인 → 9번으로
   │  └─ 반려 → 피드백과 함께 3번으로 돌아감
   │
9. Orchestrator → Publisher Agent (Naver Adapter)
   │  네이버 블로그 API로 포스팅
   │
10. 카카오톡 알림: "블로그 포스팅 완료 🔗 [URL]"
```

---

## 보안

- API 키는 `.env` 파일로 관리 (git 추적 제외)
- 대시보드 접근은 로컬 전용 (localhost) + 비밀번호 인증
- 플랫폼 OAuth 토큰은 암호화 저장
- 카카오톡 웹훅은 서명 검증

---

## 로컬 실행 환경

```
Python 3.12+
Node.js 20+ (대시보드 프론트엔드 — Phase 4)
SQLite (별도 설치 불필요)
ngrok 계정 (Instagram 연동 시 필요 — 무료)
```

> Redis 불필요 — Huey가 SQLite를 브로커로 사용, APScheduler는 인메모리 실행.

### 실행 명령

```bash
# 백엔드 + 에이전트 + 스케줄러 (한 프로세스로 통합 실행)
uvicorn src.main:app --reload

# Huey 워커 (백그라운드 태스크 처리) — 별도 터미널
huey_consumer src.worker.huey

# 프론트엔드 대시보드 — Phase 4
cd dashboard && npm run dev
```
