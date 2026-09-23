from sqlalchemy import Column, Integer, String, Float, Boolean, DateTime
from datetime import datetime, timezone

from database import Base


class Transaction(Base):

    __tablename__ = "transactions"

    id = Column(Integer, primary_key=True, index=True)

    transaction_id = Column(String, unique=True, index=True)

    amount = Column(Float)
    currency = Column(String, default="INR")

    customer_id = Column(String, index=True)

    ip_address = Column(String)
    ip_risk = Column(Boolean, default=False)

    device_id = Column(String)
    device_reused = Column(Boolean, default=False)

    location = Column(String)

    account_age_days = Column(Integer, default=0)
    failed_attempts = Column(Integer, default=0)

    risk_score = Column(Integer)
    risk_level = Column(String)
    recommendation = Column(String)

    created_at = Column(
        DateTime,
        default=datetime.utcnow
    )

class Investigation(Base):
    __tablename__ = "investigations"

    id = Column(Integer, primary_key=True, index=True)

    transaction_id = Column(String, index=True)
    risk_score = Column(Integer)
    risk_level = Column(String)
    risk_factors = Column(String)

    summary = Column(String)
    evidence = Column(String)
    reasoning = Column(String)
    recommendation = Column(String)

    created_at = Column(
    DateTime(timezone=True),
    default=lambda: datetime.now(timezone.utc)
)
