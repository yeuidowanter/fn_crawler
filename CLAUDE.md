# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## 프로젝트 개요

KIND(한국거래소 공시 시스템) IPO 정보를 자동 크롤링하여 SQLite DB에 저장하고, 담당자에게 이메일로 발송하는 모니터링 시스템.

## 개발 환경 설정

```bash
python -m venv venv && source venv/bin/activate
pip install -r requirements.txt
playwright install chromium
cp .env.example .env   # .env 파일에 Gmail 정보 입력
```

## 실행

```bash
uvicorn app.main:app --reload       # 개발 서버
uvicorn app.main:app --host 0.0.0.0 # 운영 서버

# 크롤링 수동 트리거
curl -X POST http://localhost:8000/crawl/run

# IPO 목록 조회
curl http://localhost:8000/ipo/list
```

## 아키텍처

외부 스케줄러(cron / GitHub Actions)가 `POST /crawl/run`을 호출하면 크롤링 → DB 저장 → 이메일 발송이 순차 실행된다. FastAPI 내부에는 스케줄러가 없다.

```
[외부 스케줄러] → POST /crawl/run → crawler.py → DB upsert → email_sender.py
```

**레이어 구조:**
- `app/routes/` — HTTP 엔드포인트 (요청/응답만 담당)
- `app/services/` — 비즈니스 로직 (크롤링, 이메일)
- `app/models.py` — SQLAlchemy ORM (IPO 테이블)
- `app/database.py` — SQLAlchemy 세션 & 엔진
- `app/config.py` — pydantic-settings로 `.env` 로드

## 환경변수 (.env)

| 키 | 설명 |
|----|------|
| `GMAIL_USER` | 발신 Gmail 계정 |
| `GMAIL_APP_PASSWORD` | Gmail 앱 비밀번호 (2단계 인증 필요) |
| `RECIPIENTS` | 수신자 이메일 쉼표 구분 |
| `DATABASE_URL` | SQLite 경로 (기본: `sqlite:///./ipo.db`) |

## 주요 설계 결정

- **upsert 방식**: `company_name` 기준으로 중복 체크. 기존 데이터는 update, 신규는 insert.
- **크롤러**: Playwright async API 사용. KIND 페이지가 동적 렌더링을 사용하므로 `networkidle` 대기 후 파싱.
- **이메일**: Gmail SMTP SSL (port 465). 앱 비밀번호 필수 (일반 비밀번호 미지원).

## v2 로드맵

- LLM API로 보고서 자동 작성 (크롤링 데이터 + 과거 보고서 RAG 참고)
- 웹 대시보드 UI
