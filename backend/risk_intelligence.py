from datetime import datetime, timedelta, timezone
from sqlalchemy.orm import Session

from models import Transaction


def _utc_now_naive() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)


def _to_naive_utc(dt: datetime | None) -> datetime:
    if dt is None:
        return _utc_now_naive()
    if dt.tzinfo is not None:
        return dt.astimezone(timezone.utc).replace(tzinfo=None)
    return dt


def analyze_customer_history(
    db: Session,
    customer_id: str | None,
):
    if not customer_id or not customer_id.strip():
        return {
            "transaction_count": 0,
            "total_attempts": 0,
            "average_amount": 0,
            "account_age_days": 0,
            "is_new_customer": True,
        }

    customer_id = customer_id.strip()
    transactions = (
        db.query(Transaction)
        .filter(Transaction.customer_id == customer_id)
        .order_by(Transaction.created_at.asc())
        .all()
    )

    if not transactions:
        return {
            "transaction_count": 0,
            "total_attempts": 0,
            "average_amount": 0,
            "account_age_days": 0,
            "is_new_customer": True,
        }

    successful_transactions = [
        t for t in transactions if (t.payment_status or "SUCCESS") != "FAILED"
    ]

    if successful_transactions:
        total_amount = sum(t.amount for t in successful_transactions)
        average_amount = round(total_amount / len(successful_transactions), 2)
    else:
        average_amount = 0

    first_transaction = _to_naive_utc(transactions[0].created_at)
    account_age_days = max(0, (_utc_now_naive() - first_transaction).days)

    return {
        "transaction_count": len(successful_transactions),
        "total_attempts": len(transactions),
        "average_amount": average_amount,
        "account_age_days": account_age_days,
        "is_new_customer": len(successful_transactions) <= 1,
    }


def analyze_velocity(
    db: Session,
    customer_id: str | None,
    include_current: bool = True,
):
    if not customer_id or not customer_id.strip():
        return {
            "previous_recent_transactions": 0,
            "recent_transactions": 0,
            "window_minutes": 10,
            "velocity_risk": False,
        }

    customer_id = customer_id.strip()
    time_limit = _utc_now_naive() - timedelta(minutes=10)

    previous_recent = (
        db.query(Transaction)
        .filter(
            Transaction.customer_id == customer_id,
            Transaction.created_at >= time_limit,
        )
        .count()
    )

    recent_transactions = previous_recent + (1 if include_current else 0)

    return {
        "previous_recent_transactions": previous_recent,
        "recent_transactions": recent_transactions,
        "window_minutes": 10,
        "velocity_risk": recent_transactions >= 3,
    }


def analyze_amount(
    amount: float,
    average_amount: float,
    transaction_count: int,
):
    if transaction_count < 3 or average_amount <= 0:
        return {
            "amount_anomaly": False,
            "amount_ratio": 0,
        }

    amount_ratio = amount / average_amount

    return {
        "amount_anomaly": amount_ratio >= 3,
        "amount_ratio": round(amount_ratio, 2),
    }


def analyze_device(
    db: Session,
    device_id: str | None,
    customer_id: str | None,
):
    normalized_device = device_id.strip() if isinstance(device_id, str) and device_id.strip() else None
    normalized_customer = customer_id.strip() if isinstance(customer_id, str) and customer_id.strip() else None

    if not normalized_device:
        return {
            "device_id": None,
            "device_found": False,
            "device_reused": False,
            "accounts_using_device": 0,
            "associated_customers": [],
        }

    transactions = (
        db.query(Transaction)
        .filter(Transaction.device_id == normalized_device)
        .all()
    )

    customer_ids = {
        t.customer_id.strip()
        for t in transactions
        if t.customer_id and t.customer_id.strip()
    }

    if normalized_customer:
        customer_ids.add(normalized_customer)

    return {
        "device_id": normalized_device,
        "device_found": len(transactions) > 0,
        "device_reused": len(customer_ids) > 1,
        "accounts_using_device": len(customer_ids),
        "associated_customers": sorted(customer_ids),
    }


def analyze_failed_payments(
    db: Session,
    customer_id: str | None,
    current_status: str = "SUCCESS",
    include_current: bool = True,
):
    if not customer_id or not customer_id.strip():
        return {
            "total_failed_attempts": 1 if (include_current and current_status == "FAILED") else 0,
            "recent_failed_attempts": 1 if (include_current and current_status == "FAILED") else 0,
            "failed_then_success_pattern": False,
            "high_failure_frequency": False,
            "failure_rate": 0.0,
            "failure_risk": False,
        }

    customer_id = customer_id.strip()
    transactions = (
        db.query(Transaction)
        .filter(Transaction.customer_id == customer_id)
        .order_by(Transaction.created_at.asc())
        .all()
    )

    cutoff = _utc_now_naive() - timedelta(minutes=30)
    prior_failed = [
        t for t in transactions if (t.payment_status or "SUCCESS") == "FAILED"
    ]
    recent_prior_failed = [
        t for t in prior_failed if _to_naive_utc(t.created_at) >= cutoff
    ]

    trailing_failures = 0
    for t in reversed(transactions):
        if (t.payment_status or "SUCCESS") == "FAILED":
            trailing_failures += 1
        else:
            break

    current_is_failed = include_current and current_status == "FAILED"
    total_failed_attempts = len(prior_failed) + (1 if current_is_failed else 0)
    recent_failed_attempts = len(recent_prior_failed) + (1 if current_is_failed else 0)

    total_attempts = len(transactions) + (1 if include_current else 0)
    failure_rate = round(total_failed_attempts / total_attempts, 2) if total_attempts > 0 else 0.0

    failed_then_success_pattern = (
        include_current
        and current_status != "FAILED"
        and trailing_failures >= 2
    )
    high_failure_frequency = recent_failed_attempts >= 3 or total_failed_attempts >= 3
    failure_risk = high_failure_frequency or failed_then_success_pattern

    return {
        "total_failed_attempts": total_failed_attempts,
        "recent_failed_attempts": recent_failed_attempts,
        "failed_then_success_pattern": failed_then_success_pattern,
        "high_failure_frequency": high_failure_frequency,
        "failure_rate": failure_rate,
        "failure_risk": failure_risk,
    }


def analyze_location(
    db: Session,
    customer_id: str | None,
    current_location: str | None,
):
    normalized_location = (
        current_location.strip()
        if isinstance(current_location, str) and current_location.strip()
        else None
    )

    if not normalized_location:
        return {
            "location": None,
            "location_available": False,
            "location_anomaly": False,
            "location_changed": False,
            "previous_locations": [],
            "reason": "No location data available for this transaction.",
        }

    if not customer_id or not customer_id.strip():
        return {
            "location": normalized_location,
            "location_available": True,
            "location_anomaly": False,
            "location_changed": False,
            "previous_locations": [],
            "reason": "Customer identifier unavailable for historical location comparison.",
        }

    transactions = (
        db.query(Transaction)
        .filter(
            Transaction.customer_id == customer_id.strip(),
            Transaction.location.isnot(None),
        )
        .order_by(Transaction.created_at.desc())
        .all()
    )

    prior_with_location = [
        t for t in transactions if t.location and t.location.strip()
    ]

    if not prior_with_location:
        return {
            "location": normalized_location,
            "location_available": True,
            "location_anomaly": False,
            "location_changed": False,
            "previous_locations": [],
            "reason": "No prior transaction location history for this customer.",
        }

    previous_locations = [t.location.strip() for t in prior_with_location]
    last_tx = prior_with_location[0]
    last_location = last_tx.location.strip()
    location_changed = normalized_location.lower() != last_location.lower()
    seen_before = normalized_location.lower() in {loc.lower() for loc in previous_locations}

    hours_since_last = (
        _utc_now_naive() - _to_naive_utc(last_tx.created_at)
    ).total_seconds() / 3600.0

    location_anomaly = location_changed and (not seen_before or hours_since_last <= 12)

    if location_anomaly:
        reason = f"Location changed from '{last_location}' to '{normalized_location}'."
    elif location_changed:
        reason = f"Location changed from '{last_location}' to previously seen '{normalized_location}'."
    else:
        reason = f"Location '{normalized_location}' matches previous customer activity."

    return {
        "location": normalized_location,
        "location_available": True,
        "location_anomaly": location_anomaly,
        "location_changed": location_changed,
        "previous_locations": list(dict.fromkeys(previous_locations)),
        "reason": reason,
    }


def generate_intelligence(
    db: Session,
    customer_id: str | None,
    amount: float,
    device_id: str | None = None,
    current_location: str | None = None,
    current_status: str = "SUCCESS",
    include_current: bool = True,
):
    customer_history = analyze_customer_history(db, customer_id)
    velocity = analyze_velocity(db, customer_id, include_current=include_current)
    amount_analysis = analyze_amount(
        amount,
        customer_history["average_amount"],
        customer_history["transaction_count"],
    )
    device = analyze_device(db, device_id=device_id, customer_id=customer_id)
    failure_analysis = analyze_failed_payments(
        db,
        customer_id=customer_id,
        current_status=current_status,
        include_current=include_current,
    )
    location_analysis = analyze_location(
        db,
        customer_id=customer_id,
        current_location=current_location,
    )

    return {
        "customer_history": customer_history,
        "customer": customer_history,
        "velocity": velocity,
        "amount_analysis": amount_analysis,
        "device": device,
        "failure_analysis": failure_analysis,
        "location_analysis": location_analysis,
    }
