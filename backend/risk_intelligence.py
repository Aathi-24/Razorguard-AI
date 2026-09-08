from datetime import datetime, timedelta
from sqlalchemy.orm import Session

from models import Transaction


def analyze_customer_history(
    db: Session,
    customer_id: str | None
):
    if not customer_id:
        return {
            "transaction_count": 0,
            "average_amount": 0,
            "account_age_days": 0,
            "is_new_customer": True
        }

    transactions = (
        db.query(Transaction)
        .filter(Transaction.customer_id == customer_id)
        .order_by(Transaction.created_at.asc())
        .all()
    )

    if not transactions:
        return {
            "transaction_count": 0,
            "average_amount": 0,
            "account_age_days": 0,
            "is_new_customer": True
        }

    total_amount = sum(
        transaction.amount for transaction in transactions
    )

    average_amount = total_amount / len(transactions)

    first_transaction = transactions[0].created_at

    account_age_days = (
        datetime.utcnow() - first_transaction
    ).days

    return {
        "transaction_count": len(transactions),
        "average_amount": round(average_amount, 2),
        "account_age_days": account_age_days,
        "is_new_customer": len(transactions) <= 1
    }


def analyze_velocity(
    db: Session,
    customer_id: str | None
):
    if not customer_id:
        return {
            "recent_transactions": 0,
            "velocity_risk": False
        }

    time_limit = datetime.utcnow() - timedelta(minutes=10)

    recent_transactions = (
        db.query(Transaction)
        .filter(
            Transaction.customer_id == customer_id,
            Transaction.created_at >= time_limit
        )
        .count()
    )

    return {
        "recent_transactions": recent_transactions,
        "velocity_risk": recent_transactions >= 3
    }


def analyze_amount(
    amount: float,
    average_amount: float,
    transaction_count: int
):
    if transaction_count < 3 or average_amount <= 0:
        return {
            "amount_anomaly": False,
            "amount_ratio": 0
        }

    amount_ratio = amount / average_amount

    return {
        "amount_anomaly": amount_ratio >= 3,
        "amount_ratio": round(amount_ratio, 2)
    }


def generate_intelligence(
    db: Session,
    customer_id: str | None,
    amount: float
):
    customer = analyze_customer_history(
        db,
        customer_id
    )

    velocity = analyze_velocity(
        db,
        customer_id
    )

    amount_analysis = analyze_amount(
        amount,
        customer["average_amount"],
        customer["transaction_count"]
    )

    return {
        "customer": customer,
        "velocity": velocity,
        "amount_analysis": amount_analysis
    }