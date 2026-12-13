import hashlib
import hmac
import json
import logging
import os
import time
import uuid
from collections import defaultdict, deque
from datetime import datetime, timezone

from dotenv import load_dotenv

load_dotenv()

from fastapi import Depends, FastAPI, HTTPException, Query, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, HTMLResponse
from sqlalchemy.orm import Session

from ai_investigator import InvestigationResult, investigate_risk
from database import Base, engine, ensure_schema_compatibility, get_db
from decision_engine import evaluate_decision
from models import AuditTrail, Investigation, Transaction
from razorpay_client import client as razorpay_client
from risk_agent import run_risk_agent
from risk_engine import calculate_risk
from risk_intelligence import generate_intelligence
from schemas import (
    PaymentFailureRequest,
    PaymentOrderRequest,
    PaymentVerifyRequest,
    TransactionRequest,
)

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logger = logging.getLogger("razorguard")

Base.metadata.create_all(bind=engine)
ensure_schema_compatibility()

app = FastAPI(
    title="RazorGuard AI",
    description="AI-Powered Payment Risk Investigation & Decision-Support System",
    version="2.0.0",
)

allowed_origins_raw = os.getenv(
    "ALLOWED_ORIGINS",
    "http://localhost:5173,http://127.0.0.1:5173,http://localhost:3000,http://127.0.0.1:3000",
)
allowed_origins = [
    origin.strip() for origin in allowed_origins_raw.split(",") if origin.strip()
]

app.add_middleware(
    CORSMiddleware,
    allow_origins=allowed_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Simple in-memory sliding-window rate limiter for write endpoints
RATE_LIMIT_WINDOW_SECONDS = 60
RATE_LIMIT_MAX_REQUESTS = int(os.getenv("RATE_LIMIT_MAX_REQUESTS", "120"))
_rate_limit_buckets: dict[str, deque[float]] = defaultdict(deque)


def _check_rate_limit(request: Request):
    client_ip = request.client.host if request.client else "unknown"
    now = time.monotonic()
    bucket = _rate_limit_buckets[client_ip]
    while bucket and (now - bucket[0]) > RATE_LIMIT_WINDOW_SECONDS:
        bucket.popleft()
    if len(bucket) >= RATE_LIMIT_MAX_REQUESTS:
        raise HTTPException(
            status_code=429,
            detail="Rate limit exceeded. Please try again shortly.",
        )
    bucket.append(now)


def _safe_json_loads(raw: str | None, fallback):
    if not raw:
        return fallback
    try:
        return json.loads(raw)
    except (json.JSONDecodeError, TypeError):
        return fallback


def format_investigation(result: InvestigationResult, decision_result: dict | None = None) -> str:
    evidence = "\n".join(f"- {item}" for item in result.evidence)
    decision_block = ""
    if decision_result:
        decision_block = (
            f"\n\nFinal Policy Decision: {decision_result['decision']} "
            f"(Confidence: {decision_result['confidence']}, "
            f"Policy: {decision_result['policy_triggered']})"
        )

    return (
        "===== RAZORGUARD AI INVESTIGATION =====\n\n"
        f"Summary: {result.summary}\n\n"
        f"Evidence:\n{evidence}\n\n"
        f"Reasoning:\n{result.reasoning}\n\n"
        f"AI Recommendation:\n{result.recommendation}"
        f"{decision_block}"
    )


def _serialize_investigation(inv: Investigation) -> dict:
    structured = _safe_json_loads(inv.structured_evidence, None)
    tool_calls = _safe_json_loads(inv.tool_calls, [])
    evidence_list = (
        [item.strip() for item in inv.evidence.split(" | ") if item.strip()]
        if inv.evidence
        else []
    )

    return {
        "id": inv.id,
        "transaction_id": inv.transaction_id,
        "risk_score": inv.risk_score,
        "risk_level": inv.risk_level,
        "risk_factors": [f.strip() for f in (inv.risk_factors or "").split(",") if f.strip()],
        "summary": inv.summary,
        "evidence": inv.evidence,
        "evidence_items": evidence_list,
        "structured_evidence": structured,
        "tool_calls": tool_calls,
        "agent_response": inv.agent_response,
        "reasoning": inv.reasoning,
        "recommendation": inv.recommendation,
        "final_decision": inv.final_decision or inv.recommendation,
        "decision_policy": inv.decision_policy,
        "decision_reason": inv.decision_reason,
        "decision_confidence": inv.decision_confidence,
        "created_at": inv.created_at.isoformat() if inv.created_at else None,
    }


def _serialize_audit(audit: AuditTrail) -> dict:
    return {
        "id": audit.id,
        "transaction_id": audit.transaction_id,
        "customer_id": audit.customer_id,
        "device_id": audit.device_id,
        "payment_status": audit.payment_status,
        "risk_score": audit.risk_score,
        "risk_level": audit.risk_level,
        "detected_risk_factors": _safe_json_loads(audit.detected_risk_factors, []),
        "agent_tool_calls": _safe_json_loads(audit.agent_tool_calls, []),
        "collected_evidence": _safe_json_loads(audit.collected_evidence, {}),
        "ai_investigation": _safe_json_loads(audit.ai_investigation, {}),
        "final_decision": _safe_json_loads(audit.final_decision, {}),
        "processing_timestamp": (
            audit.processing_timestamp.isoformat() if audit.processing_timestamp else None
        ),
    }


def process_risk_pipeline(db: Session, transaction: TransactionRequest) -> dict:
    """
    Unified risk investigation pipeline shared by manual analysis and Razorpay webhooks.
    Order of stages:
      1. Risk Intelligence Engine (customer, velocity, amount, device, failures, location)
      2. Deterministic Risk Engine (0-100 score)
      3. AI Risk Agent (Gemini Interactions API tool calling)
      4. Structured Evidence Assembly
      5. Gemini AI Investigator (structured explanation)
      6. Deterministic Decision Engine (ALLOW / REVIEW / BLOCK)
      7. Persist Investigation, Transaction, and AuditTrail
    """
    intelligence = generate_intelligence(
        db=db,
        customer_id=transaction.customer_id,
        amount=transaction.amount,
        device_id=transaction.device_id,
        current_location=transaction.location,
        current_status=transaction.payment_status,
        include_current=True,
    )

    customer_data = intelligence["customer_history"]
    velocity_data = intelligence["velocity"]
    amount_data = intelligence["amount_analysis"]
    device_data = intelligence["device"]
    failure_data = intelligence["failure_analysis"]
    location_data = intelligence["location_analysis"]

    if customer_data["total_attempts"] > 0:
        transaction.account_age_days = customer_data["account_age_days"]

    transaction.device_reused = bool(
        transaction.device_reused or device_data["device_reused"]
    )
    transaction.velocity_risk = bool(
        transaction.velocity_risk or velocity_data["velocity_risk"]
    )
    transaction.amount_anomaly = bool(
        transaction.amount_anomaly or amount_data["amount_anomaly"]
    )
    transaction.location_anomaly = bool(
        transaction.location_anomaly or location_data["location_anomaly"]
    )
    transaction.failed_attempts = max(
        transaction.failed_attempts, failure_data["recent_failed_attempts"]
    )
    transaction.failure_risk = bool(
        transaction.failure_risk or failure_data["failure_risk"]
    )

    risk_result = calculate_risk(transaction)

    # AI Risk Agent
    try:
        agent_result = run_risk_agent(
            db=db,
            transaction_data=transaction.model_dump(),
        )
    except Exception as error:
        logger.warning("Risk agent unavailable; continuing with deterministic intelligence: %s", error)
        agent_result = {
            "tool_calls": [],
            "evidence": {},
            "agent_response": "AI risk agent unavailable; deterministic risk intelligence collected.",
        }

    # Combine deterministic verified intelligence with any agent-retrieved evidence
    structured_evidence = {
        "customer_history": {
            "transaction_count": customer_data["transaction_count"],
            "total_attempts": customer_data["total_attempts"],
            "average_amount": customer_data["average_amount"],
            "account_age_days": customer_data["account_age_days"],
            "is_new_customer": customer_data["is_new_customer"],
        },
        "velocity": {
            "recent_transactions": velocity_data["recent_transactions"],
            "previous_recent_transactions": velocity_data["previous_recent_transactions"],
            "window_minutes": velocity_data["window_minutes"],
            "velocity_risk": velocity_data["velocity_risk"],
        },
        "device": {
            "device_id": device_data["device_id"],
            "device_found": device_data["device_found"],
            "device_reused": transaction.device_reused,
            "accounts_using_device": device_data["accounts_using_device"],
            "associated_customers": device_data["associated_customers"],
        },
        "amount_analysis": {
            "amount_anomaly": transaction.amount_anomaly,
            "amount_ratio": amount_data["amount_ratio"],
        },
        "failure_analysis": {
            "total_failed_attempts": failure_data["total_failed_attempts"],
            "recent_failed_attempts": failure_data["recent_failed_attempts"],
            "failed_then_success_pattern": failure_data["failed_then_success_pattern"],
            "high_failure_frequency": failure_data["high_failure_frequency"],
            "failure_rate": failure_data["failure_rate"],
            "failure_risk": transaction.failure_risk,
        },
        "location_analysis": location_data,
    }

    combined_intelligence = {
        "structured_evidence": structured_evidence,
        "agent_tool_calls": agent_result.get("tool_calls", []),
        "agent_analysis": agent_result.get("agent_response", ""),
    }

    # Gemini AI Investigator
    try:
        ai_investigation = investigate_risk(
            transaction_data=transaction.model_dump(),
            intelligence=combined_intelligence,
            risk_result=risk_result,
        )
    except Exception as error:
        logger.warning("AI investigator unavailable; using deterministic fallback: %s", error)
        fallback_evidence = [
            f"Risk engine score is {risk_result['risk_score']} ({risk_result['risk_level']}).",
            f"Customer has {customer_data['transaction_count']} prior successful transactions with average ₹{customer_data['average_amount']}.",
        ]
        if risk_result["risk_factors"]:
            fallback_evidence.append(
                "Detected risk factors: " + ", ".join(risk_result["risk_factors"]) + "."
            )
        ai_investigation = InvestigationResult(
            summary=f"Transaction evaluated deterministically with risk score {risk_result['risk_score']} ({risk_result['risk_level']}).",
            evidence=fallback_evidence,
            reasoning="The AI explanation service was unavailable, so the transaction was assessed using verified database signals and deterministic rules.",
            recommendation=risk_result["recommendation"],
        )

    # Deterministic Decision Engine (Stage 13)
    decision_result = evaluate_decision(
        risk_result=risk_result,
        structured_evidence=structured_evidence,
        ai_recommendation=ai_investigation.recommendation,
        payment_status=transaction.payment_status,
        customer_id=transaction.customer_id,
        device_id=transaction.device_id,
    )

    investigation = Investigation(
        transaction_id=transaction.transaction_id,
        risk_score=risk_result["risk_score"],
        risk_level=risk_result["risk_level"],
        risk_factors=", ".join(risk_result["risk_factors"]),
        summary=ai_investigation.summary,
        evidence=" | ".join(ai_investigation.evidence),
        reasoning=ai_investigation.reasoning,
        recommendation=ai_investigation.recommendation,
        structured_evidence=json.dumps(structured_evidence),
        tool_calls=json.dumps(agent_result.get("tool_calls", [])),
        agent_response=agent_result.get("agent_response", ""),
        final_decision=decision_result["decision"],
        decision_policy=decision_result["policy_triggered"],
        decision_reason=decision_result["reason"],
        decision_confidence=decision_result["confidence"],
    )
    db.add(investigation)

    db_transaction = Transaction(
        transaction_id=transaction.transaction_id,
        order_id=transaction.order_id,
        amount=transaction.amount,
        currency=transaction.currency,
        customer_id=transaction.customer_id,
        payment_status=transaction.payment_status,
        failure_reason=transaction.failure_reason,
        ip_address=transaction.ip_address,
        ip_risk=False,
        device_id=transaction.device_id,
        device_reused=transaction.device_reused,
        location=transaction.location,
        location_anomaly=transaction.location_anomaly,
        account_age_days=transaction.account_age_days,
        failed_attempts=transaction.failed_attempts,
        risk_score=risk_result["risk_score"],
        risk_level=risk_result["risk_level"],
        recommendation=ai_investigation.recommendation,
        final_decision=decision_result["decision"],
        decision_confidence=decision_result["confidence"],
    )
    db.add(db_transaction)

    audit_entry = AuditTrail(
        transaction_id=transaction.transaction_id,
        customer_id=transaction.customer_id,
        device_id=transaction.device_id,
        payment_status=transaction.payment_status,
        risk_score=risk_result["risk_score"],
        risk_level=risk_result["risk_level"],
        detected_risk_factors=json.dumps(risk_result["risk_factors"]),
        agent_tool_calls=json.dumps(agent_result.get("tool_calls", [])),
        collected_evidence=json.dumps(structured_evidence),
        ai_investigation=json.dumps(ai_investigation.model_dump()),
        final_decision=json.dumps(decision_result),
    )
    db.add(audit_entry)

    db.commit()
    db.refresh(db_transaction)
    db.refresh(investigation)
    db.refresh(audit_entry)

    return {
        "transaction_id": transaction.transaction_id,
        "order_id": transaction.order_id,
        "amount": transaction.amount,
        "currency": transaction.currency,
        "customer_id": transaction.customer_id,
        "device_id": transaction.device_id,
        "location": transaction.location,
        "payment_status": transaction.payment_status,
        **risk_result,
        "decision": decision_result,
        "structured_evidence": structured_evidence,
        "tool_calls": agent_result.get("tool_calls", []),
        "agent_response": agent_result.get("agent_response", ""),
        "investigation": ai_investigation.model_dump(),
        "investigation_report": format_investigation(ai_investigation, decision_result),
        "audit_trail_id": audit_entry.id,
    }


@app.get("/")
def root():
    return {
        "message": "RazorGuard AI API is running",
        "status": "online",
        "version": "2.0.0",
    }


@app.get("/health")
def health():
    return {"status": "healthy"}


@app.post("/transactions/analyze")
def analyze_transaction(
    transaction: TransactionRequest,
    request: Request,
    db: Session = Depends(get_db),
):
    _check_rate_limit(request)

    existing = (
        db.query(Transaction)
        .filter(Transaction.transaction_id == transaction.transaction_id)
        .first()
    )
    if existing:
        raise HTTPException(
            status_code=409,
            detail=f"Transaction '{transaction.transaction_id}' already exists.",
        )

    return process_risk_pipeline(db=db, transaction=transaction)


@app.get("/transactions")
def get_transactions(
    risk_level: str | None = Query(default=None),
    recommendation: str | None = Query(default=None),
    decision: str | None = Query(default=None),
    customer_id: str | None = Query(default=None),
    payment_status: str | None = Query(default=None),
    date_from: str | None = Query(default=None),
    date_to: str | None = Query(default=None),
    db: Session = Depends(get_db),
):
    query = db.query(Transaction)

    if risk_level:
        query = query.filter(Transaction.risk_level == risk_level.upper())
    if recommendation:
        query = query.filter(Transaction.recommendation == recommendation.upper())
    if decision:
        query = query.filter(Transaction.final_decision == decision.upper())
    if customer_id:
        query = query.filter(Transaction.customer_id.ilike(f"%{customer_id.strip()}%"))
    if payment_status:
        query = query.filter(Transaction.payment_status == payment_status.upper())
    if date_from:
        try:
            start_dt = datetime.fromisoformat(date_from)
            query = query.filter(Transaction.created_at >= start_dt)
        except ValueError:
            raise HTTPException(status_code=400, detail="Invalid date_from format; use ISO format.")
    if date_to:
        try:
            end_dt = datetime.fromisoformat(date_to)
            query = query.filter(Transaction.created_at <= end_dt)
        except ValueError:
            raise HTTPException(status_code=400, detail="Invalid date_to format; use ISO format.")

    transactions = query.order_by(Transaction.created_at.desc()).all()
    return transactions


@app.get("/investigations")
def get_investigations(db: Session = Depends(get_db)):
    investigations = (
        db.query(Investigation)
        .order_by(Investigation.created_at.desc())
        .all()
    )
    return [_serialize_investigation(inv) for inv in investigations]


@app.get("/transactions/{transaction_id}/investigation")
def get_transaction_investigation(
    transaction_id: str,
    db: Session = Depends(get_db),
):
    investigation = (
        db.query(Investigation)
        .filter(Investigation.transaction_id == transaction_id)
        .order_by(Investigation.created_at.desc())
        .first()
    )

    if not investigation:
        raise HTTPException(
            status_code=404,
            detail=f"Investigation not found for transaction '{transaction_id}'.",
        )

    return _serialize_investigation(investigation)


@app.get("/audit-trail")
def get_audit_trail(
    customer_id: str | None = Query(default=None),
    decision: str | None = Query(default=None),
    db: Session = Depends(get_db),
):
    query = db.query(AuditTrail)
    if customer_id:
        query = query.filter(AuditTrail.customer_id == customer_id.strip())
    entries = query.order_by(AuditTrail.processing_timestamp.desc()).all()
    serialized = [_serialize_audit(entry) for entry in entries]
    if decision:
        target = decision.upper()
        serialized = [
            item
            for item in serialized
            if (item.get("final_decision") or {}).get("decision") == target
        ]
    return serialized


@app.get("/transactions/{transaction_id}/audit")
def get_transaction_audit(
    transaction_id: str,
    db: Session = Depends(get_db),
):
    entry = (
        db.query(AuditTrail)
        .filter(AuditTrail.transaction_id == transaction_id)
        .first()
    )
    if not entry:
        raise HTTPException(
            status_code=404,
            detail=f"Audit trail entry not found for transaction '{transaction_id}'.",
        )
    return _serialize_audit(entry)


@app.get("/dashboard/summary")
def get_dashboard_summary(db: Session = Depends(get_db)):
    transactions = db.query(Transaction).all()
    total = len(transactions)

    if total == 0:
        return {
            "total_transactions": 0,
            "allowed_transactions": 0,
            "review_transactions": 0,
            "blocked_transactions": 0,
            "high_risk_transactions": 0,
            "failed_payments": 0,
            "average_risk_score": 0.0,
            "total_volume_inr": 0.0,
        }

    allowed = sum(
        1 for t in transactions if (t.final_decision or t.recommendation) == "ALLOW"
    )
    review = sum(
        1 for t in transactions if (t.final_decision or t.recommendation) == "REVIEW"
    )
    blocked = sum(
        1 for t in transactions if (t.final_decision or t.recommendation) == "BLOCK"
    )
    high_risk = sum(1 for t in transactions if t.risk_level == "HIGH")
    failed = sum(1 for t in transactions if (t.payment_status or "SUCCESS") == "FAILED")
    avg_score = round(sum((t.risk_score or 0) for t in transactions) / total, 1)
    total_volume = round(sum((t.amount or 0.0) for t in transactions), 2)

    return {
        "total_transactions": total,
        "allowed_transactions": allowed,
        "review_transactions": review,
        "blocked_transactions": blocked,
        "high_risk_transactions": high_risk,
        "failed_payments": failed,
        "average_risk_score": avg_score,
        "total_volume_inr": total_volume,
    }


@app.get("/dashboard/analytics")
def get_dashboard_analytics(db: Session = Depends(get_db)):
    transactions = db.query(Transaction).order_by(Transaction.created_at.asc()).all()
    investigations = db.query(Investigation).all()

    risk_distribution = {"LOW": 0, "MEDIUM": 0, "HIGH": 0}
    decision_distribution = {"ALLOW": 0, "REVIEW": 0, "BLOCK": 0}
    daily_map: dict[str, dict] = {}
    score_buckets = {
        "0-20": 0,
        "21-40": 0,
        "41-60": 0,
        "61-80": 0,
        "81-100": 0,
    }

    for tx in transactions:
        level = tx.risk_level or "LOW"
        if level in risk_distribution:
            risk_distribution[level] += 1

        decision = tx.final_decision or tx.recommendation or "ALLOW"
        if decision in decision_distribution:
            decision_distribution[decision] += 1

        score = tx.risk_score or 0
        if score <= 20:
            score_buckets["0-20"] += 1
        elif score <= 40:
            score_buckets["21-40"] += 1
        elif score <= 60:
            score_buckets["41-60"] += 1
        elif score <= 80:
            score_buckets["61-80"] += 1
        else:
            score_buckets["81-100"] += 1

        day = tx.created_at.strftime("%Y-%m-%d") if tx.created_at else "unknown"
        if day not in daily_map:
            daily_map[day] = {
                "date": day,
                "transactions": 0,
                "volume": 0.0,
                "failed": 0,
                "high_risk": 0,
            }
        daily_map[day]["transactions"] += 1
        daily_map[day]["volume"] = round(daily_map[day]["volume"] + (tx.amount or 0.0), 2)
        if (tx.payment_status or "SUCCESS") == "FAILED":
            daily_map[day]["failed"] += 1
        if tx.risk_level == "HIGH":
            daily_map[day]["high_risk"] += 1

    factor_counts: dict[str, int] = defaultdict(int)
    for inv in investigations:
        if not inv.risk_factors:
            continue
        for factor in inv.risk_factors.split(","):
            cleaned = factor.strip()
            if cleaned:
                factor_counts[cleaned] += 1

    top_risk_factors = [
        {"factor": factor, "count": count}
        for factor, count in sorted(
            factor_counts.items(), key=lambda pair: pair[1], reverse=True
        )
    ]

    return {
        "risk_distribution": [
            {"level": k, "count": v} for k, v in risk_distribution.items()
        ],
        "decision_distribution": [
            {"decision": k, "count": v} for k, v in decision_distribution.items()
        ],
        "score_distribution": [
            {"range": k, "count": v} for k, v in score_buckets.items()
        ],
        "daily_volume": list(daily_map.values()),
        "top_risk_factors": top_risk_factors,
    }


@app.get("/customers/{customer_id}/history")
def get_customer_history(
    customer_id: str,
    db: Session = Depends(get_db),
):
    transactions = (
        db.query(Transaction)
        .filter(Transaction.customer_id == customer_id)
        .order_by(Transaction.created_at.desc())
        .all()
    )

    return {
        "customer_id": customer_id,
        "transaction_count": len(transactions),
        "transactions": transactions,
    }


@app.get("/customers/{customer_id}/risk-intelligence")
def get_customer_risk_intelligence(
    customer_id: str,
    db: Session = Depends(get_db),
):
    intelligence = generate_intelligence(
        db=db,
        customer_id=customer_id,
        amount=0,
        include_current=False,
    )

    return {
        "customer_id": customer_id,
        "intelligence": intelligence,
    }


@app.post("/payments/create-order")
def create_payment_order(
    data: PaymentOrderRequest,
    request: Request,
):
    _check_rate_limit(request)

    key_id = os.getenv("RAZORPAY_KEY_ID")
    key_secret = os.getenv("RAZORPAY_KEY_SECRET")
    if not key_id or not key_secret:
        raise HTTPException(
            status_code=500,
            detail="Razorpay API credentials are not configured.",
        )

    notes = {
        "customer_id": data.customer_id.strip(),
        "device_id": data.device_id.strip(),
    }
    if data.location and data.location.strip():
        notes["location"] = data.location.strip()

    order_data = {
        "amount": int(round(data.amount * 100)),
        "currency": "INR",
        "receipt": f"rg_{uuid.uuid4().hex[:12]}",
        "notes": notes,
    }

    try:
        order = razorpay_client.order.create(data=order_data)
    except Exception as error:
        logger.error("Failed to create Razorpay order: %s", error)
        raise HTTPException(
            status_code=502,
            detail="Unable to create Razorpay payment order.",
        )

    return {
        "order_id": order["id"],
        "amount": order["amount"],
        "currency": order["currency"],
        "key_id": key_id,
    }


@app.post("/payments/verify")
def verify_checkout_payment(
    data: PaymentVerifyRequest,
    request: Request,
    db: Session = Depends(get_db),
):
    """
    Verifies Razorpay Checkout signature and runs the risk pipeline immediately
    so local test payments appear in the dashboard even without a public webhook tunnel.
    Idempotent with POST /webhooks/razorpay via payment_id deduplication.
    """
    _check_rate_limit(request)

    key_secret = os.getenv("RAZORPAY_KEY_SECRET")
    if not key_secret:
        raise HTTPException(
            status_code=500,
            detail="Razorpay secret key is not configured.",
        )

    signed_payload = f"{data.razorpay_order_id}|{data.razorpay_payment_id}".encode("utf-8")
    expected_signature = hmac.new(
        key_secret.encode("utf-8"),
        signed_payload,
        hashlib.sha256,
    ).hexdigest()

    if not hmac.compare_digest(data.razorpay_signature, expected_signature):
        raise HTTPException(status_code=400, detail="Invalid Razorpay payment signature.")

    existing = (
        db.query(Transaction)
        .filter(Transaction.transaction_id == data.razorpay_payment_id)
        .first()
    )
    if existing:
        return {
            "status": "already_processed",
            "transaction_id": data.razorpay_payment_id,
            "risk_score": existing.risk_score,
            "risk_level": existing.risk_level,
            "decision": {"decision": existing.final_decision or existing.recommendation},
        }

    amount_in_rupees = data.amount
    currency = "INR"
    customer_id = data.customer_id
    device_id = data.device_id
    location = data.location

    try:
        payment = razorpay_client.payment.fetch(data.razorpay_payment_id)
        if isinstance(payment, dict):
            if payment.get("amount"):
                amount_in_rupees = payment["amount"] / 100.0
            currency = payment.get("currency", currency)
            notes = payment.get("notes") if isinstance(payment.get("notes"), dict) else {}
            customer_id = customer_id or notes.get("customer_id") or payment.get("email")
            device_id = device_id or notes.get("device_id")
            location = location or notes.get("location")
    except Exception as error:
        logger.warning("Could not fetch payment %s from Razorpay API: %s", data.razorpay_payment_id, error)

    if (not customer_id or not device_id) and data.razorpay_order_id:
        try:
            order = razorpay_client.order.fetch(data.razorpay_order_id)
            if isinstance(order, dict):
                if not amount_in_rupees and order.get("amount"):
                    amount_in_rupees = order["amount"] / 100.0
                order_notes = order.get("notes") if isinstance(order.get("notes"), dict) else {}
                customer_id = customer_id or order_notes.get("customer_id")
                device_id = device_id or order_notes.get("device_id")
                location = location or order_notes.get("location")
        except Exception as error:
            logger.warning("Could not fetch order %s from Razorpay API: %s", data.razorpay_order_id, error)

    transaction_req = TransactionRequest(
        transaction_id=data.razorpay_payment_id,
        order_id=data.razorpay_order_id,
        amount=max(0.01, float(amount_in_rupees or 0.01)),
        currency=currency,
        customer_id=customer_id,
        payment_status="SUCCESS",
        device_id=device_id,
        location=location,
    )

    result = process_risk_pipeline(db=db, transaction=transaction_req)
    return {
        "status": "processed",
        **result,
    }


@app.post("/payments/record-failure")
def record_checkout_failure(
    data: PaymentFailureRequest,
    request: Request,
    db: Session = Depends(get_db),
):
    """Records a failed Razorpay Checkout attempt and runs failure intelligence."""
    _check_rate_limit(request)

    payment_id = data.payment_id or f"pay_fail_{uuid.uuid4().hex[:14]}"
    existing = (
        db.query(Transaction)
        .filter(Transaction.transaction_id == payment_id)
        .first()
    )
    if existing:
        return {
            "status": "already_processed",
            "transaction_id": payment_id,
        }

    transaction_req = TransactionRequest(
        transaction_id=payment_id,
        order_id=data.order_id,
        amount=data.amount,
        currency="INR",
        customer_id=data.customer_id,
        payment_status="FAILED",
        failure_reason=data.error_description or data.error_reason or "Payment failed at checkout",
        device_id=data.device_id,
        location=data.location,
    )

    result = process_risk_pipeline(db=db, transaction=transaction_req)
    return {
        "status": "processed",
        **result,
    }


@app.get("/checkout", response_class=HTMLResponse)
def checkout():
    checkout_path = os.path.join(os.path.dirname(__file__), "checkout.html")
    with open(checkout_path, "r", encoding="utf-8") as file:
        return file.read()


@app.get("/checkout.js")
def checkout_script():
    js_path = os.path.join(os.path.dirname(__file__), "checkout.js")
    return FileResponse(js_path, media_type="application/javascript")


@app.post("/webhooks/razorpay")
async def razorpay_webhook(
    request: Request,
    db: Session = Depends(get_db),
):
    webhook_secret = os.getenv("RAZORPAY_WEBHOOK_SECRET")
    if not webhook_secret:
        logger.error("RAZORPAY_WEBHOOK_SECRET is not configured.")
        raise HTTPException(
            status_code=500,
            detail="Webhook verification secret is not configured.",
        )

    payload = await request.body()
    signature = request.headers.get("X-Razorpay-Signature")

    if not signature:
        raise HTTPException(status_code=400, detail="Missing Razorpay signature")

    expected_signature = hmac.new(
        webhook_secret.encode("utf-8"),
        payload,
        hashlib.sha256,
    ).hexdigest()

    if not hmac.compare_digest(signature, expected_signature):
        raise HTTPException(status_code=400, detail="Invalid webhook signature")

    try:
        data = json.loads(payload.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError):
        raise HTTPException(status_code=400, detail="Invalid JSON webhook payload")

    event = data.get("event")
    logger.info("Razorpay webhook received: event=%s", event)

    if event in ("payment.authorized", "payment.captured", "payment.failed"):
        payment = (
            data.get("payload", {})
            .get("payment", {})
            .get("entity", {})
        )

        payment_id = payment.get("id")
        if not payment_id:
            raise HTTPException(status_code=400, detail="Missing payment ID in webhook payload")

        existing_transaction = (
            db.query(Transaction)
            .filter(Transaction.transaction_id == payment_id)
            .first()
        )
        if existing_transaction:
            logger.info("Duplicate webhook ignored for payment_id=%s", payment_id)
            return {
                "status": "already_processed",
                "transaction_id": payment_id,
            }

        notes = payment.get("notes")
        if not isinstance(notes, dict):
            notes = {}

        order_id = payment.get("order_id")

        # Fallback: fetch order notes from Razorpay API if payment entity omits them
        if (not notes.get("customer_id") or not notes.get("device_id")) and order_id:
            order_entity = (
                data.get("payload", {})
                .get("order", {})
                .get("entity", {})
            )
            order_notes = order_entity.get("notes") if isinstance(order_entity, dict) else None
            if not isinstance(order_notes, dict) or (
                not order_notes.get("customer_id") and not order_notes.get("device_id")
            ):
                try:
                    fetched_order = razorpay_client.order.fetch(order_id)
                    order_notes = fetched_order.get("notes") if isinstance(fetched_order, dict) else {}
                except Exception as error:
                    logger.warning("Order fetch fallback failed for order_id=%s: %s", order_id, error)
                    order_notes = {}

            if isinstance(order_notes, dict):
                notes = {**order_notes, **notes}

        customer_id = notes.get("customer_id") or payment.get("email")
        device_id = notes.get("device_id")
        location = notes.get("location")

        amount_paise = payment.get("amount", 0) or 0
        amount_in_rupees = max(0.01, amount_paise / 100.0)
        currency = payment.get("currency", "INR")

        is_failed = event == "payment.failed"
        payment_status = "FAILED" if is_failed else "SUCCESS"
        failure_reason = (
            payment.get("error_description")
            or payment.get("error_reason")
            or ("Payment failed at gateway" if is_failed else None)
        )

        transaction_req = TransactionRequest(
            transaction_id=payment_id,
            order_id=order_id,
            amount=amount_in_rupees,
            currency=currency,
            customer_id=customer_id,
            payment_status=payment_status,
            failure_reason=failure_reason,
            device_id=device_id,
            location=location,
        )

        result = process_risk_pipeline(db=db, transaction=transaction_req)
        return {
            "status": "processed",
            "event": event,
            **result,
        }

    return {
        "status": "received",
        "event": event,
    }
