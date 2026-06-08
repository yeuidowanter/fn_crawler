import logging

from fastapi import FastAPI
from app.database import engine
from app.models import Base
from app.routes import crawl, ipo

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(message)s",
)

Base.metadata.create_all(bind=engine)

app = FastAPI(title="IPO 모니터링 시스템")

app.include_router(crawl.router)
app.include_router(ipo.router)


@app.get("/health")
def health():
    return {"status": "ok"}
