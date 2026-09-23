from ai_investigator import investigate_risk


transaction = {
    "transaction_id": "TEST_001",
    "amount": 25000,
    "currency": "INR",
    "customer_id": "aadithya@test.com"
}


intelligence = {
    "customer": {
        "transaction_count": 3,
        "average_amount": 500,
        "account_age_days": 30,
        "is_new_customer": False
    },
    "velocity": {
        "recent_transactions": 3,
        "velocity_risk": True
    },
    "amount_analysis": {
        "amount_anomaly": True,
        "amount_ratio": 50
    }
}


risk_result = {
    "risk_score": 50,
    "risk_level": "MEDIUM",
    "recommendation": "REVIEW",
    "risk_factors": [
        "Above-normal transaction amount",
        "High transaction velocity",
        "Transaction amount is unusual for this customer"
    ]
}


result = investigate_risk(
    transaction,
    intelligence,
    risk_result
)


print("\n===== RAZORGUARD AI INVESTIGATION =====")
print("\nSummary:", result.summary)

print("\nEvidence:")
for item in result.evidence:
    print("-", item)

print("\nReasoning:")
print(result.reasoning)

print("\nRecommendation:")
print(result.recommendation)