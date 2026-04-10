# PLANS.md — 구현 로드맵

## Phase 1: 기반 구축 (MVP) — 완료

- [x] 프로젝트 구조 셋업
- [x] SQLite DB 스키마 및 모델 구현
- [x] FastAPI 기본 서버 구축
- [x] 설정 파일 로더 (YAML)
- [x] AI 서비스 클라이언트 (Claude, GPT) 구현
- [x] Content Agent — 네이버 블로그 텍스트 생성

## Phase 2: 핵심 에이전트 — 완료

- [x] Media Agent — Gemini 2.5 이미지 생성
- [x] Review Agent — 자동 품질 체크 + 상태 관리
- [x] Orchestrator — 파이프라인 조율 (Content → Media → Review)
- [x] Gemini 이미지 클라이언트 (gemini_client.py)
- [x] APScheduler 스케줄러 (Phase 1에서 선행 구현)
- [x] Huey 태스크 큐 (Phase 1에서 선행 구현)

## Phase 3: 플랫폼 연동 — 완료

- [x] Naver Blog Adapter — 블로그 쓰기 API (OAuth + HTML 포스팅)
- [x] Instagram Adapter — Graph API (비즈니스 계정 + ngrok 공개 URL)
- [x] YouTube Adapter — Data API v3 (OAuth + Resumable Upload + 숏츠)
- [x] Publisher Agent — 통합 배포 로직 (재시도 3회 + URL 수집 + 상태 관리)
- [x] ngrok 미디어 공개 URL 서비스 (Phase 1에서 선행 구현)

## Phase 4: 대시보드 — 완료

- [x] Next.js 16 프로젝트 셋업 (App Router + TypeScript + Tailwind + shadcn/ui)
- [x] 대시보드 홈 페이지 (통계, 최근 작업, 활성 스케줄)
- [x] 콘텐츠 관리 페이지 (목록/필터/상세/수정/승인/반려/게시 + 수동 생성)
- [x] 스케줄 관리 페이지 (CRUD + APScheduler 잡 표시)
- [x] 샵 설정 페이지 (기본 정보/톤앤매너/시술 메뉴)

## Phase 5: 알림 & 영상 — 완료

- [x] 카카오톡 알림 연동 (검수 요청/업로드 완료/에러)
- [x] 카카오톡 메시지 트리거 (웹훅 → 콘텐츠 생성 요청)
- [x] Kling AI 영상 생성 클라이언트 (text-to-video, image-to-video)
- [x] Media Agent 영상 생성 파이프라인 (숏츠/릴스/시술영상/뷰티팁영상)
- [x] Orchestrator 영상 콘텐츠 분기 (이미지+영상 자동 판별)

## Phase 6: 안정화 — 완료

- [x] 에러 핸들링 고도화 (글로벌 예외 핸들러 + 에이전트 에러 카카오톡 알림)
- [x] 로깅 및 모니터링 (RotatingFileHandler → logs/app.log, 5MB 로테이션)
- [x] 테스트 코드 작성 (pytest 26개: 설정/모델/API/ReviewAgent)
- [x] 사용자 가이드 문서 (README.md)
