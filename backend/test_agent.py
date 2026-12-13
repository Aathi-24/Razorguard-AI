from database import SessionLocal
from risk_agent import collect_risk_evidence

db = SessionLocal()

transaction = {
    "transaction_id": "TEST_AGENT_001",
    "amount": 25000,
    "currency": "INR",
    "customer_id": "test@example.com",
    "device_id": "device_001",
    "location": "Mumbai, IN",
}

evidence = collect_risk_evidence(
    db=db,
    transaction_data=transaction,
)

print("\n===== RAZORGUARD AI AGENT EVIDENCE =====")
for key, value in evidence.items():
    print(f"\n{key.upper()}:")
    print(value)

db.close()
