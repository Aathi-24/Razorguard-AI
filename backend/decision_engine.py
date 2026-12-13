def evaluate_decision(
    risk_result: dict,
    structured_evidence: dict,
    ai_recommendation: str | None = None,
    payment_status: str = "SUCCESS",
    customer_id: str | None = None,
    device_id: str | None = None,
) -> dict:
    """
    Deterministic Decision Engine (Stage 13).
    Combines numerical risk score, verified investigation evidence,
    signal completeness/confidence, and backend policies.
    AI recommendations inform review escalation but never hold unilateral block authority.
    """
    risk_score = risk_result.get("risk_score", 0)
    risk_level = risk_result.get("risk_level", "LOW")

    velocity = structured_evidence.get("velocity", {})
    amount_analysis = structured_evidence.get("amount_analysis", {})
    device = structured_evidence.get("device", {})
    failure_analysis = structured_evidence.get("failure_analysis", {})
    location_analysis = structured_evidence.get("location_analysis", {})

    active_high_risk_signals = []
    if device.get("device_reused"):
        active_high_risk_signals.append("device_reused")
    if velocity.get("velocity_risk"):
        active_high_risk_signals.append("velocity_risk")
    if amount_analysis.get("amount_anomaly"):
        active_high_risk_signals.append("amount_anomaly")
    if failure_analysis.get("failure_risk"):
        active_high_risk_signals.append("failure_risk")
    if location_analysis.get("location_anomaly"):
        active_high_risk_signals.append("location_anomaly")

    # Signal completeness confidence (0.40 base + verified identity/device/location signals)
    available_checks = 1  # amount + risk_score always present
    total_checks = 4
    if customer_id:
        available_checks += 1
    if device_id:
        available_checks += 1
    if location_analysis.get("location_available"):
        available_checks += 1

    signal_completeness = available_checks / total_checks
    confidence = round(min(0.99, 0.55 + 0.35 * signal_completeness + (0.05 if active_high_risk_signals else 0.0)), 2)

    # Policy evaluation
    if payment_status == "FAILED":
        if risk_score >= 70 or failure_analysis.get("recent_failed_attempts", 0) >= 3:
            decision = "BLOCK"
            policy = "POLICY_FAILED_ATTEMPT_THRESHOLD"
            reason = (
                f"Failed payment event with risk score {risk_score} and "
                f"{failure_analysis.get('recent_failed_attempts', 0)} recent failed attempts."
            )
        else:
            decision = "REVIEW"
            policy = "POLICY_FAILED_PAYMENT_MONITORING"
            reason = "Payment failed at gateway; recorded for customer failure pattern monitoring."
    elif risk_score >= 75 or (risk_score >= 60 and len(active_high_risk_signals) >= 2):
        decision = "BLOCK"
        policy = "POLICY_HIGH_CONFIDENCE_RISK_BLOCK"
        reason = (
            f"Risk score {risk_score} ({risk_level}) with corroborating signals "
            f"({', '.join(active_high_risk_signals) or 'threshold >= 75'}) meets blocking policy."
        )
    elif risk_score >= 31 or len(active_high_risk_signals) >= 1:
        decision = "REVIEW"
        policy = "POLICY_SUSPICIOUS_OR_MODERATE_RISK_REVIEW"
        reason = (
            f"Risk score {risk_score} ({risk_level}) or verified risk signal(s) "
            f"({', '.join(active_high_risk_signals) or 'score >= 31'}) require manual review."
        )
    elif ai_recommendation in ("REVIEW", "BLOCK") and not (customer_id and device_id):
        decision = "REVIEW"
        policy = "POLICY_INCOMPLETE_IDENTITY_ESCALATION"
        reason = "Identity or device signals were missing and AI recommended manual review."
    else:
        decision = "ALLOW"
        policy = "POLICY_LOW_RISK_ALLOW"
        reason = f"Risk score {risk_score} ({risk_level}) with no verified high-risk anomalies."

    return {
        "decision": decision,
        "policy_triggered": policy,
        "reason": reason,
        "confidence": confidence,
        "active_signals": active_high_risk_signals,
        "ai_recommendation": ai_recommendation,
        "action_status": "ADVISORY_DECISION",
    }
