def calculate_risk(transaction):

    score = 0
    risk_factors = []

    # --------------------------------
    # TRANSACTION AMOUNT
    # --------------------------------

    if transaction.amount >= 50000:
        score += 20
        risk_factors.append(
            "Very large transaction amount"
        )

    elif transaction.amount >= 20000:
        score += 10
        risk_factors.append(
            "Above-normal transaction amount"
        )

    # --------------------------------
    # NEW CUSTOMER
    # --------------------------------

    if transaction.account_age_days <= 7:
        score += 15
        risk_factors.append(
            "New customer account"
        )

    # --------------------------------
    # IP REPUTATION
    # --------------------------------

    if transaction.ip_risk:
        score += 25
        risk_factors.append(
            "Suspicious IP reputation"
        )

    # --------------------------------
    # FAILED ATTEMPTS
    # --------------------------------

    if transaction.failed_attempts >= 3:
        score += 15
        risk_factors.append(
            "Multiple failed payment attempts"
        )

    # --------------------------------
    # DEVICE REUSE
    # --------------------------------

    if transaction.device_reused:
        score += 15
        risk_factors.append(
            "Device reused across multiple accounts"
        )

    # --------------------------------
    # VELOCITY
    # --------------------------------

    if getattr(transaction, "velocity_risk", False):
        score += 20
        risk_factors.append(
            "High transaction velocity"
        )

    # --------------------------------
    # AMOUNT ANOMALY
    # --------------------------------

    if getattr(transaction, "amount_anomaly", False):
        score += 20
        risk_factors.append(
            "Transaction amount is unusual for this customer"
        )

    # --------------------------------
    # LIMIT SCORE
    # --------------------------------

    score = min(score, 100)

    # --------------------------------
    # DECISION
    # --------------------------------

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
        "risk_factors": risk_factors
    }