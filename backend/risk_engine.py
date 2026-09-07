def calculate_risk(transaction):
    score = 0
    risk_factors = []

    # 1. Large transaction
    if transaction.amount >= 50000:
        score += 20
        risk_factors.append("Large transaction amount")
    elif transaction.amount >= 20000:
        score += 10
        risk_factors.append("Above-normal transaction amount")

    # 2. New account
    if transaction.account_age_days <= 7:
        score += 15
        risk_factors.append("New customer account")

    # 3. Suspicious IP
    if transaction.ip_risk:
        score += 25
        risk_factors.append("Suspicious IP reputation")

    # 4. Failed attempts
    if transaction.failed_attempts >= 3:
        score += 15
        risk_factors.append("Multiple failed payment attempts")

    # 5. Reused device
    if transaction.device_reused:
        score += 15
        risk_factors.append("Device reused across multiple accounts")

    # Keep score within 100
    score = min(score, 100)

    # Determine risk level and recommendation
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