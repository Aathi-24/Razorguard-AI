from datetime import datetime, timezone
from sqlalchemy import Boolean, Column, DateTime, Float, Integer, String, Text

from database import Base


class Transaction(Base):
    __tablename__ = "transactions"

    id = Column(Integer, primary_key=True, index=True)

    transaction_id = Column(String, unique=True, index=True)
    order_id = Column(String, nullable=True, index=True)

    amount = Column(Float)
    currency = Column(String, default="INR")

    customer_id = Column(String, index=True)
    payment_status = Column(String, default="SUCCESS")
    failure_reason = Column(String, nullable=True)

    ip_address = Column(String, nullable=True)
    ip_risk = Column(Boolean, default=False)

    device_id = Column(String, nullable=True, index=True)
    device_reused = Column(Boolean, default=False)

    location = Column(String, nullable=True)
    location_anomaly = Column(Boolean, default=False)

    account_age_days = Column(Integer, default=0)
    failed_attempts = Column(Integer, default=0)

    risk_score = Column(Integer)
    risk_level = Column(String)
    recommendation = Column(String)
    final_decision = Column(String, default="ALLOW")
    decision_confidence = Column(Float, nullable=True)

    created_at = Column(
        DateTime,
        default=lambda: datetime.now(timezone.utc).replace(tzinfo=None),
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

    structured_evidence = Column(Text, nullable=True)
    tool_calls = Column(Text, nullable=True)
    agent_response = Column(Text, nullable=True)
    final_decision = Column(String, nullable=True)
    decision_policy = Column(String, nullable=True)
    decision_reason = Column(Text, nullable=True)
    decision_confidence = Column(Float, nullable=True)

    created_at = Column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
    )


class AuditTrail(Base):
    __tablename__ = "audit_trail"

    id = Column(Integer, primary_key=True, index=True)

    transaction_id = Column(String, unique=True, index=True)
    customer_id = Column(String, index=True, nullable=True)
    device_id = Column(String, index=True, nullable=True)
    payment_status = Column(String, default="SUCCESS")

    risk_score = Column(Integer)
    risk_level = Column(String)
    detected_risk_factors = Column(Text)
    agent_tool_calls = Column(Text)
    collected_evidence = Column(Text)
    ai_investigation = Column(Text)
    final_decision = Column(Text)

    processing_timestamp = Column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
    )
