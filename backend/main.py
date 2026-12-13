import os
import hmac
import hashlib

from fastapi import FastAPI, Depends, Request, HTTPException
from fastapi.responses import FileResponse, HTMLResponse
from sqlalchemy.orm import Session
from dotenv import load_dotenv
from risk_intelligence import generate_intelligence
from ai_investigator import InvestigationResult, investigate_risk
from datetime import datetime, timezone

from schemas import TransactionRequest, PaymentOrderRequest
from risk_engine import calculate_risk
from database import engine, get_db
from models import Base, Transaction, Investigation
from razorpay_client import client
from pydantic import BaseModel
from risk_agent import run_risk_agent


def format_investigation(result):
    evidence = "\n".join(
        f"- {item}" for item in result.evidence
    )

    return (
        "===== RAZORGUARD AI INVESTIGATION =====\n\n"
        f"Summary: {result.summary}\n\n"
        f"Evidence:\n{evidence}\n\n"
        f"Reasoning:\n{result.reasoning}\n\n"
        f"Recommendation:\n{result.recommendation}"
    )



# Create database tables
Base.metadata.create_all(bind=engine)


app = FastAPI(
    title="RazorGuard AI",
    description="AI-Powered Payment Risk Management System",
    version="1.0.0"
)


@app.get("/")
def root():

    return {
        "message": "RazorGuard AI API is running",
        "status": "online"
    }


@app.get("/health")
def health():

    return {
        "status": "healthy"
    }


@app.post("/transactions/analyze")
def analyze_transaction(
    transaction: TransactionRequest,
    db: Session = Depends(get_db)
):

    intelligence = generate_intelligence(
        db=db,
        customer_id=transaction.customer_id,
        amount=transaction.amount
    )
    transaction.velocity_risk = intelligence["velocity"]["velocity_risk"]
    transaction.amount_anomaly = intelligence["amount_analysis"]["amount_anomaly"]

    result = calculate_risk(transaction)

    ai_investigation = investigate_risk(
        transaction_data={
        "transaction_id": transaction.transaction_id,
        "amount": transaction.amount,
        "currency": "INR",
        "customer_id": transaction.customer_id
        },
        intelligence=intelligence,
        risk_result=result
    )

    investigation = Investigation(
    transaction_id=transaction.transaction_id,
    risk_score=result["risk_score"],
    risk_level=result["risk_level"],
    risk_factors=", ".join(result["risk_factors"]),
    summary=ai_investigation.summary,
    evidence=" | ".join(ai_investigation.evidence),
    reasoning=ai_investigation.reasoning,
    recommendation=ai_investigation.recommendation
)

    db.add(investigation)
    db.commit()

    print("\n===== RAZORGUARD AI INVESTIGATION =====")
    print("Summary:", ai_investigation.summary)

    print("\nEvidence:")
    for item in ai_investigation.evidence:
        print("-", item)

    print("\nReasoning:")
    print(ai_investigation.reasoning)

    print("\nRecommendation:")
    print(ai_investigation.recommendation)

    # Save transaction
    db_transaction = Transaction(

        transaction_id=transaction.transaction_id,

        amount=transaction.amount,

        currency=transaction.currency,

        customer_id=transaction.customer_id,

        ip_address=transaction.ip_address,

        ip_risk=transaction.ip_risk,

        device_id=transaction.device_id,

        device_reused=transaction.device_reused,

        location=transaction.location,

        account_age_days=transaction.account_age_days,

        failed_attempts=transaction.failed_attempts,

        risk_score=result["risk_score"],

        risk_level=result["risk_level"],

        recommendation=result["recommendation"]
    )

    db.add(db_transaction)
    db.commit()
    db.refresh(db_transaction)

    return {

        "transaction_id": transaction.transaction_id,

        "amount": transaction.amount,

        "currency": transaction.currency,

        **result,
        "investigation": ai_investigation.model_dump(),
        "investigation_report": format_investigation(ai_investigation)
    }

@app.get("/transactions")
def get_transactions(
    db: Session = Depends(get_db)
):

    transactions = (
        db.query(Transaction)
        .order_by(Transaction.created_at.desc())
        .all()
    )

    return transactions

@app.get("/investigations")
def get_investigations(
    db: Session = Depends(get_db)
):
    investigations = (
        db.query(Investigation)
        .order_by(Investigation.created_at.desc())
        .all()
    )

    return investigations

@app.get("/transactions/{transaction_id}/investigation")
def get_transaction_investigation(
    transaction_id: str,
    db: Session = Depends(get_db)
):
    investigation = (
        db.query(Investigation)
        .filter(Investigation.transaction_id == transaction_id)
        .order_by(Investigation.created_at.desc())
        .first()
    )

    if not investigation:
        return {
            "status": "not_found",
            "transaction_id": transaction_id
        }

    return investigation

@app.get("/customers/{customer_id}/history")
def get_customer_history(
    customer_id: str,
    db: Session = Depends(get_db)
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
        "transactions": transactions
    }

@app.get("/customers/{customer_id}/risk-intelligence")
def get_customer_risk_intelligence(
    customer_id: str,
    db: Session = Depends(get_db)
):
    intelligence = generate_intelligence(
        db=db,
        customer_id=customer_id,
        amount=0
    )

    return {
        "customer_id": customer_id,
        "intelligence": intelligence
    }

load_dotenv()

RAZORPAY_WEBHOOK_SECRET = os.getenv(
    "RAZORPAY_WEBHOOK_SECRET"
)

@app.post("/payments/create-order")
def create_payment_order(
    data: PaymentOrderRequest,
    db: Session = Depends(get_db)
):

    amount = data.amount
    customer_id = data.customer_id
    device_id = data.device_id

    if amount <= 0:
        raise HTTPException(
            status_code=400,
            detail="Amount must be greater than zero."
        )

    order_data = {
        "amount": int(amount * 100),
        "currency": "INR",
        "receipt": "razorguard_test_001",
        "notes": {
            "customer_id": customer_id,
            "device_id": device_id
        }
    }

    order = client.order.create(
        data=order_data
    )

    return {
        "order_id": order["id"],
        "amount": order["amount"],
        "currency": order["currency"],
        "key_id": os.getenv("RAZORPAY_KEY_ID")
    }

@app.get("/checkout", response_class=HTMLResponse)
def checkout():
    with open("checkout.html", "r", encoding="utf-8") as file:
        return file.read()

@app.get("/checkout.js")
def checkout_script():
    return FileResponse("checkout.js", media_type="application/javascript")

@app.post("/webhooks/razorpay")
async def razorpay_webhook(
    request: Request,
    db: Session = Depends(get_db)
):
    # 1. Read the raw request body
    payload = await request.body()

    # 2. Get Razorpay signature
    signature = request.headers.get("X-Razorpay-Signature")

    if not signature:
        raise HTTPException(
            status_code=400,
            detail="Missing Razorpay signature"
        )

    # 3. Validate webhook signature
    expected_signature = hmac.new(
        RAZORPAY_WEBHOOK_SECRET.encode(),
        payload,
        hashlib.sha256
    ).hexdigest()

    if not hmac.compare_digest(signature, expected_signature):
        raise HTTPException(
            status_code=400,
            detail="Invalid webhook signature"
        )

    # 4. Convert payload into JSON
    data = await request.json()

    event = data.get("event")

    print("\n==============================")
    print("RAZORPAY WEBHOOK RECEIVED")
    print("Event:", event)
    print("==============================")

    # 5. We are interested in successful payments
    if event in ["payment.authorized", "payment.captured"]:

        payment = (
            data
            .get("payload", {})
            .get("payment", {})
            .get("entity", {})
        )

        payment_id = payment.get("id")
        amount = payment.get("amount", 0)
        currency = payment.get("currency", "INR")

        notes = payment.get("notes", {})

        customer_id = notes.get("customer_id") or payment.get("email")
        device_id = notes.get("device_id")

        # Razorpay amount is in paise
        amount_in_rupees = amount / 100

        print("Payment ID:", payment_id)
        print("Amount:", amount_in_rupees, currency)

        # 6. Prevent duplicate transaction insertion
        existing_transaction = (
            db.query(Transaction)
            .filter(Transaction.transaction_id == payment_id)
            .first()
        )

        if existing_transaction:
            print("Transaction already processed:", payment_id)

            return {
                "status": "already_processed",
                "transaction_id": payment_id
            }

        # 7. Create transaction object for RazorGuard
        intelligence = generate_intelligence(
            db=db,
            customer_id=customer_id,
            amount=amount_in_rupees
        )

        customer_data = intelligence["customer"]
        velocity_data = intelligence["velocity"]
        amount_data = intelligence["amount_analysis"]
        account_age_days = customer_data["account_age_days"]

        transaction = TransactionRequest(
            transaction_id=payment_id,
            amount=amount_in_rupees,
            currency=currency,

            customer_id=customer_id,

            device_id=device_id,

            ip_address=None,
            location=None,

            account_age_days=account_age_days,

            failed_attempts=0,

            device_reused=False,

            velocity_risk=
                intelligence["velocity"]["velocity_risk"],

            amount_anomaly=
                intelligence["amount_analysis"]["amount_anomaly"]
        )

        # Add dynamic intelligence to the transaction
        transaction.velocity_risk = velocity_data["velocity_risk"]
        transaction.amount_anomaly = amount_data["amount_anomaly"]

        # 8. Run RazorGuard Risk Engine
        risk_result = calculate_risk(transaction)

        try:
            agent_result = run_risk_agent(
                db=db,
                transaction_data=transaction.model_dump()
            )
        except Exception as error:
            print("Risk agent unavailable; continuing with risk engine:", error)
            agent_result = {
                "tool_calls": [],
                "evidence": {
                    "warning": "AI risk agent unavailable; deterministic risk engine used."
                },
                "agent_response": "AI risk agent unavailable."
            }

        print("\n================================")
        print("RAZORGUARD AI RISK AGENT")
        print("================================")

        print("Tool Calls:")

        for tool_call in agent_result["tool_calls"]:
            print(tool_call)

        print("\nCollected Evidence:")
        print(agent_result["evidence"])

        print("\nAgent Analysis:")
        print(agent_result["agent_response"])

        print("\n------------------------------")
        print("RISK INTELLIGENCE")
        print("------------------------------")

        print(
            "Previous Transactions:",
            customer_data["transaction_count"]
        )

        print(
            "Customer Average:",
            customer_data["average_amount"]
        )

        print(
            "Account Age:",
            customer_data["account_age_days"],
            "days"
        )

        print(
            "Recent Transactions:",
            velocity_data["recent_transactions"]
        )

        print(
            "Velocity Risk:",
            velocity_data["velocity_risk"]
        )

        print(
            "Amount Anomaly:",
            amount_data["amount_anomaly"]
        )

        print("------------------------------")

        print("\nRISK ANALYSIS")
        print("Risk Score:", risk_result["risk_score"])
        print("Risk Level:", risk_result["risk_level"])
        print("Recommendation:", risk_result["recommendation"])
        print("Risk Factors:", risk_result["risk_factors"])

        combined_intelligence = {
            "risk_intelligence": intelligence,
            "agent_evidence": agent_result["evidence"]
        }

        try:
            ai_investigation = investigate_risk(
                transaction_data=transaction.model_dump(),
                intelligence=combined_intelligence,
                risk_result=risk_result
            )
        except Exception as error:
            print("AI investigation unavailable; using risk engine result:", error)
            ai_investigation = InvestigationResult(
                summary="Payment processed using the deterministic risk engine.",
                evidence=[
                    "The AI investigation service was unavailable.",
                    f"Risk engine score: {risk_result['risk_score']}.",
                    f"Risk engine recommendation: {risk_result['recommendation']}."
                ],
                reasoning="The payment was evaluated using the configured deterministic risk rules.",
                recommendation=risk_result["recommendation"]
            )

        # Save AI investigation to database
        investigation = Investigation(
            transaction_id=payment_id,
            risk_score=risk_result["risk_score"],
            risk_level=risk_result["risk_level"],
            risk_factors=", ".join(risk_result["risk_factors"]),
            summary=ai_investigation.summary,
            evidence=" | ".join(ai_investigation.evidence),
            reasoning=ai_investigation.reasoning,
            recommendation=ai_investigation.recommendation
        )

        db.add(investigation)

        print("\n===== RAZORGUARD AI INVESTIGATION =====")
        print("Summary:", ai_investigation.summary)

        print("\nEvidence:")
        for item in ai_investigation.evidence:
            print("-", item)

        print("\nReasoning:")
        print(ai_investigation.reasoning)

        print("\nRecommendation:")
        print(ai_investigation.recommendation)

        # 9. Save transaction to database
        db_transaction = Transaction(
            transaction_id=payment_id,
            amount=amount_in_rupees,
            currency=currency,
            customer_id=customer_id,
            ip_address=None,
            ip_risk=False,
            device_id=device_id,
            device_reused=False,
            location=None,
            account_age_days=transaction.account_age_days,
            failed_attempts=0,
            risk_score=risk_result["risk_score"],
            risk_level=risk_result["risk_level"],
            recommendation=risk_result["recommendation"]
        )

        db.add(db_transaction)
        db.commit()
        db.refresh(db_transaction)

        print("\nTransaction saved successfully.")

        return {
            "status": "processed",
            "transaction_id": payment_id,
            "amount": amount_in_rupees,
            "currency": currency,
            **risk_result,
            "investigation": ai_investigation.model_dump(),
            "investigation_report": format_investigation(ai_investigation)
        }

    # 10. Ignore other webhook events for now
    return {
        "status": "received",
        "event": event
    }