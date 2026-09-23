from database import SessionLocal
from risk_agent import collect_risk_evidence


db = SessionLocal()


transaction = {
    "transaction_id": "TEST_AGENT_001",
    "amount": 25000,
    "currency": "INR",
    "customer_id": "test@example.com",
    "device_id": None
}


evidence = collect_risk_evidence(
    db=db,
    transaction_data=transaction
)


print("\n===== RAZORGUARD AI AGENT =====")

print("\nCUSTOMER HISTORY")
print(evidence["customer_history"])

print("\nVELOCITY")
print(evidence["velocity"])

print("\nAMOUNT ANALYSIS")
print(evidence["amount_analysis"])

print("\nDEVICE")
print(evidence["device"])

db.close()