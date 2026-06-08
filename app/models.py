from datetime import datetime
from sqlalchemy import Column, Integer, String, Date, DateTime
from app.database import Base


class IPO(Base):
    __tablename__ = "ipo"

    id = Column(Integer, primary_key=True, index=True)
    company_name = Column(String, nullable=False, unique=True, index=True)
    market = Column(String)                  # 코스피 / 코스닥
    listing_date = Column(Date)
    subscription_start = Column(Date)
    subscription_end = Column(Date)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
