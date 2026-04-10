# SETUP_GUIDE.md — 플랫폼별 사전 작업 가이드

## 1. AI 서비스

### Claude API
1. https://console.anthropic.com 에서 API 키 발급
2. `.env`에 `ANTHROPIC_API_KEY` 설정

### OpenAI GPT
1. https://platform.openai.com 에서 API 키 발급
2. `.env`에 `OPENAI_API_KEY` 설정

### Gemini 2.5 (이미지 생성)
1. https://aistudio.google.com 에서 API 키 발급
2. `.env`에 `GEMINI_API_KEY` 설정
3. 이미지 생성 시 `response_modalities=["TEXT", "IMAGE"]` 사용
4. 제한: 사람 얼굴 생성 제한, 안전 필터 적용

### Kling AI (영상 생성)
1. https://klingai.com 개발자 플랫폼에서 API 키 발급
2. `.env`에 `KLING_API_KEY` 설정
3. 크레딧 기반 과금 (무료 일일 크레딧 소량 제공)
4. REST API로 텍스트→영상, 이미지→영상 생성 가능

---

## 2. 콘텐츠 플랫폼

### 네이버 블로그
1. https://developers.naver.com 에서 앱 등록
2. "블로그" API 사용 신청
3. OAuth 2.0으로 블로그 쓰기 권한 동의
4. `.env`에 `NAVER_CLIENT_ID`, `NAVER_CLIENT_SECRET`, `NAVER_BLOG_ACCESS_TOKEN` 설정
5. **제한**: API는 단순 HTML만 지원 (스마트에디터 고급 기능 불가)

### 인스타그램
1. **비즈니스 계정** 또는 **크리에이터 계정**으로 전환 필수
2. Facebook 페이지 생성 및 인스타그램 계정 연결
3. https://developers.facebook.com 에서 앱 생성
4. `instagram_content_publish` 권한 앱 검수 신청
5. Access Token 발급 (장기 토큰: 60일, 갱신 필요)
6. `.env`에 `INSTAGRAM_ACCESS_TOKEN`, `INSTAGRAM_BUSINESS_ACCOUNT_ID` 설정
7. **제한**: 이미지는 공개 URL로만 전달 가능 → ngrok 사용
8. **제한**: 24시간 내 25건 게시

### 유튜브
1. https://console.cloud.google.com 에서 프로젝트 생성
2. YouTube Data API v3 활성화
3. OAuth 2.0 클라이언트 ID 생성 (`youtube.upload` 스코프)
4. 채널 전화번호 인증 (커스텀 썸네일용)
5. `.env`에 `YOUTUBE_CLIENT_ID`, `YOUTUBE_CLIENT_SECRET`, `YOUTUBE_REFRESH_TOKEN` 설정
6. **제한**: 기본 쿼터 10,000 units/일, 업로드 1회=1,600 units → **하루 ~6회**
7. **Shorts**: 별도 API 없음 — 세로형(9:16) 60초 이하 영상 + `#Shorts` 태그로 자동 분류

---

## 3. 알림

### 카카오톡 "나에게 보내기"
1. https://developers.kakao.com 에서 앱 생성
2. 카카오 로그인 활성화 + `talk_message` 동의항목 설정
3. 브라우저에서 최초 1회 카카오 로그인 동의 → Access Token 발급
4. `.env`에 `KAKAO_REST_API_KEY`, `KAKAO_ACCESS_TOKEN` 설정
5. Refresh Token으로 자동 갱신 (유효기간 ~2개월)
6. **비용**: 무료 (비즈니스 등록 불필요)

---

## 4. 인프라

### ngrok (Instagram 이미지 공개 URL용)
1. https://ngrok.com 에서 무료 계정 생성
2. Auth Token 발급
3. `.env`에 `NGROK_AUTH_TOKEN` 설정
4. 서버 시작 시 자동으로 터널 생성 가능

### 실행 환경
- Python 3.12+
- Node.js 20+ (대시보드 Phase 4)
- Redis **불필요** (Huey가 SQLite 브로커 사용)
