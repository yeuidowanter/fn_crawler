from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from app.database import get_db
from app.models import IPO
from app.services.crawler import crawl_ipo
from app.services.email_sender import send_ipo_report

router = APIRouter(prefix="/crawl", tags=["crawl"])


@router.post("/run")
async def run_crawl(db: Session = Depends(get_db)):
    try:
        ipo_data = await crawl_ipo()
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"크롤링 실패: {e}")

    upserted = 0
    for item in ipo_data:
        existing = db.query(IPO).filter(IPO.company_name == item["company_name"]).first()
        if existing:
            for k, v in item.items():
                setattr(existing, k, v)
        else:
            db.add(IPO(**item))
        upserted += 1

    db.commit()

    send_ipo_report(ipo_data)

    return {"status": "ok", "upserted": upserted, "total": len(ipo_data)}
