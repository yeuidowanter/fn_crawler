# IPO 모니터링 시스템 — Road Map

| Item | Detail |
|------|--------|
| Document date | 2026-06-07 |
| Version | v0.2 |
| Based on PRD | v0.1 Draft (2026-06-06) |

---

## Overview

An automated IPO monitoring system that replaces manual data collection from KIND (Korea Exchange disclosure system). The system crawls KIND on a monthly schedule, persists IPO records in SQLite, detects new listings, and delivers a newsletter-style email report to the 대체평가 본부 team. The architecture is deliberately minimal for v1: a Python/FastAPI service triggered by an external scheduler (cron or GitHub Actions) via `POST /crawl/run`, with no web UI.

**Tech stack (confirmed):**

| Layer | Technology |
|-------|-----------|
| API framework | FastAPI |
| Language | Python 3.11+ |
| Web scraping | Playwright (async) |
| Database | SQLite + SQLAlchemy |
| Email | Gmail SMTP |
| Scheduler (external) | cron / GitHub Actions |

---

## Development Strategy: Crawl-First Approach

> **v0.2 변경 사항**: 기존 "DB 설계 → 크롤러" 순서를 **"크롤링 탐색 → DB 설계 → 크롤러 완성"** 으로 변경.
>
> KIND 사이트에서 실제로 추출 가능한 데이터를 먼저 탐색한 뒤, 그 결과를 바탕으로 DB 스키마를 결정한다. 이 방식으로 사이트 구조 변경이나 예상치 못한 필드 누락에 대응할 수 있다.

**KIND 사이트 구조 (사전 분석):**

| 페이지 | URL | 추출 대상 |
|--------|-----|-----------|
| 청약일정 목록 | `kind.krx.co.kr/iporightissue/iposcheduler.do` | company_name, market, subscription_start/end, listing_date |
| 예비심사기업 팝업 | 목록에서 링크 클릭 | 업종, 대표이사, 매출액, 자기자본, 공모주식수, 상장주선인 등 |

---

## Timeline Summary

| Phase | Name | Duration | Cumulative | Status |
|-------|------|----------|------------|--------|
| 1 | Foundation & Project Hygiene | 0.5 day | Day 0.5 | ✅ 완료 |
| 2 | KIND 크롤링 탐색 | 0.5 day | Day 1 | 대기 |
| 3 | DB 스키마 확정 및 ORM 업데이트 | 0.5 day | Day 1.5 | 대기 |
| 4 | KindCrawler 클래스 완성 | 1.5 day | Day 3 | 대기 |
| 5 | DB 연동 및 오케스트레이션 | 1 day | Day 4 | 대기 |
| 6 | Email Notification 고도화 | 1 day | Day 5 | 대기 |
| 7 | Scheduler & E2E | 1 day | Day 6 | 대기 |

**Total estimated effort: 6 working days**

---

## Phase Breakdown

### Phase 1 — Foundation & Project Hygiene ✅ 완료

**Goal:** Establish a runnable, well-configured project baseline.

**Duration:** 0.5 day

**Completed:**
- `GET /health` 엔드포인트 추가
- `logging.basicConfig` 설정 (timestamp + level)
- `requirements.txt` 버전 고정
- `app/database.py` `check_same_thread=False` 확인
- `README.md` 로컬 실행/배포 가이드 작성

---

### Phase 2 — KIND 크롤링 탐색

**Goal:** KIND 사이트에서 실제로 추출 가능한 모든 데이터 필드를 탐색하고 JSON으로 저장. 이 결과를 DB 스키마 설계의 근거로 사용한다.

**Duration:** 0.5 day

**Tasks:**
- `scripts/explore_kind.py` 작성 (standalone, FastAPI 불필요)
- 청약일정 목록 페이지 크롤링: 모든 행 파싱, 팝업 링크 URL 추출
- 각 기업 팝업 페이지 크롤링:
  - 회사개요 테이블: 회사명, 설립일, 대표이사, 업종, 기업구분, 종업원수, 매출액, 자기자본, 최대주주 등
  - 예비심사청구개요 테이블: 심사청구일, 공모예정주식수, 상장예정주식수, 상장주선인, 감사인
- 결과를 `scripts/kind_raw_data.json`으로 저장
- 추출 가능한 필드 목록 정리

**Deliverables:**
- `scripts/explore_kind.py`
- `scripts/kind_raw_data.json` (실제 크롤링 결과)

**Dependencies:** Phase 1

**Success Criteria:**
- `scripts/kind_raw_data.json` 생성됨
- 최소 1개 이상 기업 데이터, 목록 필드 + 팝업 필드 모두 포함

---

### Phase 3 — DB 스키마 확정 및 ORM 업데이트

**Goal:** Phase 2 탐색 결과(kind_raw_data.json)를 분석하여 저장할 필드를 확정하고 ORM 모델을 업데이트한다.

**Duration:** 0.5 day

**Tasks:**
- `kind_raw_data.json` 분석: 저장할 필드, 데이터 타입, nullable 여부 결정
- `app/models.py` IPO 테이블 컬럼 추가 (탐색 결과 기반, 예상 필드):
  - `industry` (업종, String nullable)
  - `company_type` (기업구분, String nullable)
  - `revenue` (매출액, Integer nullable, 백만원 단위)
  - `equity` (자기자본, Integer nullable)
  - `ipo_shares` (공모예정주식수, Integer nullable)
  - `listing_shares` (상장예정주식수, Integer nullable)
  - `underwriter` (상장주선인, String nullable)
  - `auditor` (감사인, String nullable)
  - `is_new` (Boolean, default True)
- `CrawlLog` 테이블 신규 생성: `id`, `started_at`, `finished_at`, `status`, `error_message`, `items_found`, `items_new`, `items_updated`
- `tests/test_schema.py`: in-memory SQLite 스모크 테스트

**Deliverables:**
- 업데이트된 `app/models.py`
- `tests/test_schema.py`

**Dependencies:** Phase 2

**Success Criteria:**
- `Base.metadata.create_all` 오류 없음
- 스모크 테스트 통과
- `is_new=True` 기본값 확인

---

### Phase 4 — KindCrawler 클래스 완성

**Goal:** 탐색 스크립트의 검증된 로직을 프로덕션용 KindCrawler 클래스로 완성. 재시도, 에러 핸들링, 스크린샷 저장 포함.

**Duration:** 1.5 day

**Tasks:**

**Day 1 — 클래스 구현:**
- `app/services/crawler.py`를 KindCrawler 클래스로 교체:
  - `async def launch()` — Chromium headless 시작
  - `async def fetch_ipo_list() -> list[dict]` — 목록 + 팝업 통합 크롤링
  - `async def close()` — 브라우저 종료
- Phase 2 `explore_kind.py`의 검증된 셀렉터 그대로 적용
- 재시도 로직: 3회, 지수 백오프 (`asyncio.sleep(2**attempt)`)
- 행 레벨 검증: 필수 필드 누락 시 `logging.warning` 후 skip

**Day 2 (0.5) — 에러 핸들링 & 테스트:**
- `CrawlerException`, `CrawlerParseException` 정의
- 파싱 실패 시 스크린샷 저장: `/tmp/kind_error_{timestamp}.png`
- `tests/test_crawler.py`: HTML 픽스처 기반 유닛 테스트 3개
  - `test_parse_valid_row`
  - `test_parse_missing_date`
  - `test_empty_table`

**Deliverables:**
- `app/services/crawler.py` (KindCrawler 클래스)
- `tests/test_crawler.py`

**Dependencies:** Phase 3

**Success Criteria:**
- `KindCrawler().fetch_ipo_list()` 호출 시 Phase 3 스키마의 모든 컬럼 포함한 `list[dict]` 반환
- 재시도 3회 동작 확인
- 유닛 테스트 3개 통과 (네트워크 접근 없음)

---

### Phase 5 — DB 연동 및 오케스트레이션

**Goal:** 크롤링 → DB 저장 → 이메일 발송의 전체 파이프라인을 `POST /crawl/run` 한 번 호출로 완성한다.

**Duration:** 1 day

**Tasks:**
- `app/services/db_service.py` 신규 생성:
  - `upsert_ipo(session, data: dict) -> (IPO, is_new: bool)` — `company_name` 기준
  - `get_new_ipos(session) -> list[IPO]`
  - `mark_all_sent(session)` — `is_new=False`
  - `log_crawl_run(session, log: CrawlLog)`
- `app/routes/crawl.py` 재작성:
  1. `CrawlLog(started_at=now)` 생성
  2. `KindCrawler().fetch_ipo_list()` 호출
  3. `upsert_ipo` 반복, `items_new` / `items_updated` 집계
  4. 이메일 발송
  5. `mark_all_sent()`
  6. `CrawlLog` 완료 기록 (`status=success`)
  7. `except`: `status=failure` + `error_message` 기록
- `tests/test_db_service.py`: in-memory SQLite 인테그레이션 테스트 4개
  - `test_upsert_new_record`
  - `test_upsert_duplicate_no_change`
  - `test_upsert_changed_field`
  - `test_mark_all_sent`

**Deliverables:**
- `app/services/db_service.py`
- 업데이트된 `app/routes/crawl.py`
- `tests/test_db_service.py`

**Dependencies:** Phase 4

**Success Criteria:**
- `POST /crawl/run` 2회 연속 호출 시 중복 행 없음
- `CrawlLog` `status=success` 기록
- 예외 발생 시 `status=failure` 기록
- 인테그레이션 테스트 4개 통과

---

### Phase 6 — Email Notification 고도화

**Goal:** 이메일 리포트에 신규 IPO 강조(NEW 배지)와 에러 알림 기능 추가.

**Duration:** 1 day

**Tasks:**
- `app/services/email_sender.py`를 `EmailSender` 클래스로 리팩토링:
  - `send_report(ipo_list: list[IPO], new_ipos: list[IPO])` — 신규 행 배경색 강조, `multipart/alternative` (HTML + 텍스트 폴백)
  - `send_error_alert(error_message: str, crawl_log: CrawlLog)` — 실패 알림
- 이메일 요구사항:
  - 제목: `[IPO 모니터링] {YYYY}년 {MM}월 IPO 현황`
  - 신규 IPO 행: `NEW` 배지 (배경색 강조)
  - 푸터: `이 이메일은 자동으로 발송됩니다. — 대체평가 본부`
  - 에러 알림 제목: `[IPO 모니터링] 크롤링 오류 발생 — {timestamp}`
- 기존 `_build_html()` 로직 재활용
- `tests/test_email.py`: `unittest.mock.patch('smtplib.SMTP_SSL')` 모킹 테스트 3개

**Deliverables:**
- `app/services/email_sender.py` (EmailSender 클래스)
- `tests/test_email.py`

**Dependencies:** Phase 5

**Success Criteria:**
- `send_report` 호출 시 `SMTP_SSL` `sendmail` 호출 확인
- NEW 배지 HTML 포함
- `send_error_alert` 제목에 `오류` 포함
- 유닛 테스트 3개 통과

---

### Phase 7 — Scheduler Integration & End-to-End Testing

**Goal:** 전체 파이프라인을 월별 자동 실행으로 연결하고 E2E 검증 완료.

**Duration:** 1 day

**Tasks:**

**Scheduler Setup:**
- `.github/workflows/monthly_crawl.yml` 생성:
  - Schedule: `cron: '0 0 1 * *'` (매월 1일 09:00 KST)
  - Step: `curl -X POST $SERVER_URL/crawl/run`
  - GitHub Secrets로 민감 정보 관리

**End-to-End Test:**
1. FastAPI 서버 시작
2. `POST /crawl/run` 호출
3. `CrawlLog` `status=success` 및 `items_found > 0` 확인
4. 이메일 수신 확인 (최소 1명)
5. `POST /crawl/run` 재호출 → 중복 행 없음, `items_new=0` 확인
6. 오류 시나리오 테스트: 잘못된 URL → 에러 알림 이메일 수신 확인

**Deployment:**
- `Dockerfile` 작성 (`mcr.microsoft.com/playwright/python` 베이스)
- `README.md` 배포 섹션 업데이트

**Deliverables:**
- `.github/workflows/monthly_crawl.yml`
- `Dockerfile`
- E2E 테스트 체크리스트 완료

**Dependencies:** Phase 6

**Success Criteria:**
- GitHub Actions 워크플로우 YAML 유효
- `Dockerfile` 빌드 성공
- E2E 전체 파이프라인 성공
- 2회 실행 시 중복 행 없음

---

## Milestones

| # | Milestone | Target (relative) | Acceptance Criteria |
|---|-----------|-------------------|---------------------|
| M0 | Foundation 완료 | ✅ Done | `GET /health` 200; logging 정상 |
| M1 | 크롤링 탐색 완료 | End of Day 1 | `kind_raw_data.json` 생성, 팝업 필드 포함 |
| M2 | DB 스키마 확정 | End of Day 1.5 | 모든 크롤링 필드 컬럼화; 스모크 테스트 통과 |
| M3 | 크롤러 완성 | End of Day 3 | `KindCrawler` 모든 필드 반환; 유닛 테스트 통과 |
| M4 | 데이터 저장 완료 | End of Day 4 | 2회 실행 중복 없음; CrawlLog 기록 |
| M5 | 이메일 발송 완료 | End of Day 5 | NEW 배지 포함 이메일 수신; 에러 알림 동작 |
| M6 | 프로덕션 준비 | End of Day 6 | E2E 완료; 스케줄러 설정; Dockerfile 빌드 |

---

## Technical Considerations

### Architecture
- **Stateless API trigger pattern:** `POST /crawl/run` 단일 진입점. 동기 처리 방식 유지 (월 1회 배치, 처리 시간 허용 범위 내).
- **SQLite for v1:** `check_same_thread=False` 적용. 단일 서버, 저빈도 쓰기에 적합.
- **Crawl-first schema design:** 탐색 스크립트로 실제 데이터 확인 후 스키마 확정. 사이트 구조 변경에 강함.
- **Extensibility for v2:** 크롤러, DB 서비스, 이메일 서비스를 독립 클래스로 분리하여 LLM 연동 모듈을 `POST /crawl/run` 오케스트레이션에 삽입 가능.

### Playwright in Production
- Chromium 설치 필수: `playwright install chromium --with-deps`
- Docker: `mcr.microsoft.com/playwright/python` 베이스 이미지 사용
- Headless 모드, realistic user-agent 설정으로 bot 감지 위험 최소화

### Security
- Gmail 앱 비밀번호 로그 출력 금지
- `RECIPIENTS` 환경변수가 수신자 목록의 유일한 출처
- `POST /crawl/run` v1은 인증 없음 (내부 네트워크 전용); 외부 노출 전 shared-secret 헤더 추가 필요

### Data Validation
- KIND 날짜 형식 (`2026.03.15`) → `datetime.date` 파싱, 실패 시 `None` 저장 + warning
- `company_name` 공백 정규화 후 비교 (phantom duplicate 방지)
- 숫자 필드 (`매출액`, `공모주식수` 등): 쉼표, 단위 문자열 제거 후 정수 변환

---

## Risks & Mitigations

| Risk | Likelihood | Impact | Mitigation |
|------|-----------|--------|-----------|
| KIND 페이지 구조 변경 | Medium | High | 파싱 실패 시 스크린샷 저장 + 에러 알림; 안정적 속성(summary, scope)에 셀렉터 의존 |
| KIND bot 감지 | Low–Medium | High | realistic user-agent; 랜덤 대기; networkidle 후 파싱 |
| Gmail SMTP 제한 또는 앱 비밀번호 폐기 | Low | Medium | SMTP 오류 로깅; README에 앱 비밀번호 갱신 절차 문서화 |
| SQLite 파일 손상 | Low | Medium | SQLAlchemy 트랜잭션; 전체 upsert 배치 성공 후 커밋 |
| KIND 데이터 품질 문제 | Medium | Low | 행 레벨 검증; 단일 행 오류로 전체 실행 중단 안 함 |

---

## Open Questions

1. **팝업 링크 추출 방식**: 목록 페이지에서 팝업 URL을 `onclick` 파싱으로 추출할지, Playwright의 `popup` 이벤트 리스너로 처리할지 — Phase 2 탐색 중 확정.
2. **재무 데이터 단위**: 매출액이 "백만원" 단위로 표시되는 경우 Integer 저장 시 단위 명시 필요.
3. **`is_new` 초기화 정책**: 동월 2회 실행 시 두 번째 이메일에 NEW 없음 — `first_seen_at` 날짜 기반으로 전환 고려.
4. **인증**: `POST /crawl/run` 외부 노출 전 shared-secret 헤더 추가 시점 결정.

---

## Future Roadmap (v2+)

| Feature | Description |
|---------|-------------|
| LLM 보고서 자동 작성 | 크롤링 데이터 + 과거 보고서 RAG로 대체평가 보고서 초안 생성 |
| 웹 대시보드 | IPO 이력 시각화 및 필터 UI |
| 추가 알림 채널 | Slack / KakaoTalk 연동 |
| 다중 소스 크롤링 | KIND 외 DART 등 공시 시스템 확장 |
| PostgreSQL 마이그레이션 | 멀티 서버 또는 고동시성 필요 시 |
