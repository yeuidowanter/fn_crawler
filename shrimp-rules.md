# Development Guidelines

## Project Overview

- KIND(한국거래소) IPO 크롤링 → SQLite 저장 → Gmail 이메일 발송 시스템
- Stack: FastAPI, SQLAlchemy (SQLite), Playwright (async), pydantic-settings, Gmail SMTP SSL
- 외부 스케줄러(cron/GitHub Actions)가 `POST /crawl/run`을 호출하는 방식으로 동작

## Directory Structure

```
app/
  main.py          — FastAPI 앱 생성, 라우터 등록, DB 테이블 초기화
  config.py        — 환경변수 로드 (pydantic-settings)
  database.py      — SQLAlchemy 엔진 & 세션 팩토리
  models.py        — ORM 모델 (IPO 테이블)
  routes/
    crawl.py       — POST /crawl/run (크롤링 트리거)
    ipo.py         — GET /ipo/list (IPO 목록 조회)
  services/
    crawler.py     — Playwright 크롤링 로직
    email_sender.py — Gmail SMTP 발송 로직
```

## Layer Rules

- `routes/` — HTTP 요청/응답만 처리. 비즈니스 로직을 직접 구현하지 말 것
- `services/` — 모든 비즈니스 로직 위치. DB 접근은 routes에서 session을 주입받아 처리
- `models.py` — ORM 모델만 정의. 비즈니스 로직 금지
- `config.py` — 환경변수 접근의 유일한 진입점. 코드에서 `os.environ` 직접 접근 금지

## IPO Field Modification Rules

**IPO 필드를 추가/수정/삭제할 때 반드시 아래 4개 파일을 동시에 수정:**

| 파일 | 수정 내용 |
|------|-----------|
| `app/models.py` | Column 추가/수정 |
| `app/services/crawler.py` | `results.append({...})` dict에 키 추가 |
| `app/services/email_sender.py` | `_build_html()` 테이블 헤더·행에 컬럼 추가 |
| `app/routes/ipo.py` | list 반환 dict에 키 추가 |

## Upsert Rules

- upsert 기준 키: `company_name` (unique index)
- upsert 로직 위치: `app/routes/crawl.py` `run_crawl()` 함수 내
- upsert 기준 키를 변경할 경우 `models.py`의 `unique=True` 컬럼도 함께 변경

## Environment Variable Rules

- 환경변수 추가 시 반드시 수정할 파일:
  1. `app/config.py` — `Settings` 클래스에 필드 추가
  2. `.env.example` — 키와 설명 추가
- `settings` 싱글턴은 `app/config.py`에서 모듈 레벨로 생성됨. 다른 파일에서 `from app.config import settings`로 임포트

## Crawler Rules

- Playwright async API만 사용 (`async_playwright`)
- 페이지 로드 후 반드시 `wait_for_load_state("networkidle")` 호출
- 크롤링 대상 URL: `https://kind.krx.co.kr/iporightissue/iposcheduler.do?method=searchIpoSchedulerSub`
- 날짜 파싱은 `_parse_date()` 헬퍼 사용 (`.` → `-` 변환 후 `date.fromisoformat`)

## Email Rules

- Gmail SMTP SSL, port 465만 사용
- 발신자/수신자/비밀번호는 `settings`에서만 참조
- HTML 이메일 본문 생성은 `_build_html()` 함수에서 담당
- 수신자 목록: `settings.recipient_list` (쉼표 구분 파싱된 리스트)

## Scheduling Rules

- **FastAPI 앱 내부에 스케줄러(APScheduler, BackgroundTasks 반복 등) 추가 금지**
- 스케줄링은 외부(cron, GitHub Actions)에서 `POST /crawl/run` 호출로만 처리

## Prohibited Actions

- `routes/`에 크롤링·이메일·DB 쿼리 로직 직접 구현 금지
- `os.environ` 직접 참조 금지 (반드시 `settings` 사용)
- FastAPI 내부 스케줄러 추가 금지
- IPO 필드 변경 시 4개 파일 중 일부만 수정 금지
- `company_name` 이외의 필드를 upsert 기준 키로 사용 금지 (변경 시 명시적 결정 필요)
- Playwright sync API 사용 금지 (async API만 허용)
