from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from app.database import get_db
from app.models import IPO

router = APIRouter(prefix="/ipo", tags=["ipo"])


@router.get("/list")
def list_ipo(db: Session = Depends(get_db)):
    items = db.query(IPO).order_by(IPO.listing_date).all()
    return [
        {
            "id": i.id,
            "company_name": i.company_name,
            "market": i.market,
            "subscription_start": str(i.subscription_start),
            "subscription_end": str(i.subscription_end),
            "listing_date": str(i.listing_date),
        }
        for i in items
    ]
