def calculate_risk(transaction):
    """Deterministic rule-based risk score calculation (0-100)."""
    score = 0
    risk_factors = []

    # Transaction amount
    if transaction.amount >= 50000:
        score += 20
        risk_factors.append("Very large transaction amount")
    elif transaction.amount >= 20000:
        score += 10
        risk_factors.append("Above-normal transaction amount")

    # New customer
    if transaction.account_age_days <= 7:
        score += 15
        risk_factors.append("New customer account")

    # Failed payment attempts / pattern
    if transaction.failed_attempts >= 3:
        score += 15
        risk_factors.append("Multiple failed payment attempts")
    elif getattr(transaction, "failure_risk", False):
        score += 15
        risk_factors.append("Suspicious failed payment pattern")

    # Device reuse across multiple customer accounts
    if transaction.device_reused:
        score += 15
        risk_factors.append("Device reused across multiple accounts")

    # High transaction velocity
    if getattr(transaction, "velocity_risk", False):
        score += 20
        risk_factors.append("High transaction velocity")

    # Amount anomaly compared with customer baseline
    if getattr(transaction, "amount_anomaly", False):
        score += 20
        risk_factors.append("Transaction amount is unusual for this customer")

    # Geographic / location anomaly
    if getattr(transaction, "location_anomaly", False):
        score += 15
        risk_factors.append("Unusual transaction location change")

    # Cap score at 100
    score = min(score, 100)

    if score <= 30:
        risk_level = "LOW"
        recommendation = "ALLOW"
    elif score <= 70:
        risk_level = "MEDIUM"
        recommendation = "REVIEW"
    else:
        risk_level = "HIGH"
        recommendation = "REVIEW"

    return {
        "risk_score": score,
        "risk_level": risk_level,
        "recommendation": recommendation,
        "risk_factors": risk_factors,
    }
