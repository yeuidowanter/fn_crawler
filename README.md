# IPO 모니터링 시스템

KIND(한국거래소 공시 시스템) IPO 정보를 자동 크롤링하여 SQLite DB에 저장하고, 담당자에게 이메일로 발송하는 모니터링 시스템.

## 설치

```bash
python -m venv venv && source venv/bin/activate
pip install -r requirements.txt
playwright install chromium
```

## 환경 변수 설정

```bash
cp .env.example .env
```

`.env` 파일에 아래 값을 입력:

| 키 | 설명 |
|----|------|
| `GMAIL_USER` | 발신 Gmail 계정 (예: example@gmail.com) |
| `GMAIL_APP_PASSWORD` | Gmail 앱 비밀번호 (Google 계정 → 보안 → 앱 비밀번호) |
| `RECIPIENTS` | 수신자 이메일, 쉼표로 구분 (예: a@example.com,b@example.com) |
| `DATABASE_URL` | SQLite 경로 (기본값: `sqlite:///./ipo.db`) |

## 실행

```bash
# 개발 서버
uvicorn app.main:app --reload

# 운영 서버
uvicorn app.main:app --host 0.0.0.0 --port 8000
```

## API

| 메서드 | 경로 | 설명 |
|--------|------|------|
| GET | `/health` | 헬스 체크 |
| POST | `/crawl/run` | 크롤링 수동 트리거 |
| GET | `/ipo/list` | IPO 목록 조회 |

```bash
# 헬스 체크
curl http://localhost:8000/health

# 크롤링 실행
curl -X POST http://localhost:8000/crawl/run

# IPO 목록 조회
curl http://localhost:8000/ipo/list
```

## 아키텍처

외부 스케줄러(cron / GitHub Actions)가 `POST /crawl/run`을 호출하면 크롤링 → DB 저장 → 이메일 발송이 순차 실행됩니다.

```
[외부 스케줄러] → POST /crawl/run → crawler.py → DB upsert → email_sender.py
```

## 배포

```bash
# Playwright Chromium 의존성 설치 (서버 환경)
playwright install chromium --with-deps

# 운영 실행
uvicorn app.main:app --host 0.0.0.0 --port 8000
```

Docker 사용 시:

```bash
docker build -t ipo-monitor .
docker run -p 8000:8000 --env-file .env ipo-monitor
```
