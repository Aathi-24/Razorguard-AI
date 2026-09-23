from database import SessionLocal
from risk_agent import run_risk_agent


db = SessionLocal()

transaction = {
    "transaction_id": "AGENT_TEST_001",
    "amount": 25000,
    "currency": "INR",
    "customer_id": "test@example.com",
    "device_id": None
}

print("\n================================")
print("RAZORGUARD AI RISK AGENT")
print("================================")

result = run_risk_agent(
    db=db,
    transaction_data=transaction
)

print("\n================================")
print("TOOL CALLS")
print("================================")

for tool in result["tool_calls"]:
    print(tool)

print("\n================================")
print("COLLECTED EVIDENCE")
print("================================")

print(result["evidence"])

print("\n================================")
print("AI AGENT RESPONSE")
print("================================")

print(result["agent_response"])

db.close()