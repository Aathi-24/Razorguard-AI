from fastapi import FastAPI, Depends
from sqlalchemy.orm import Session

from schemas import TransactionRequest
from risk_engine import calculate_risk

from database import engine, get_db
from models import Base, Transaction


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

    # Calculate risk
    result = calculate_risk(transaction)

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

        **result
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