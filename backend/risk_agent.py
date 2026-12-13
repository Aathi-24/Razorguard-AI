import json
import os

from dotenv import load_dotenv
from google import genai
from sqlalchemy.orm import Session

from risk_intelligence import (
    analyze_amount,
    analyze_customer_history,
    analyze_device,
    analyze_failed_payments,
    analyze_location,
    analyze_velocity,
)

load_dotenv()

GEMINI_MODEL = "gemini-3.5-flash-lite"


def _get_client():
    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key:
        raise ValueError("GEMINI_API_KEY is not set in .env")
    return genai.Client(api_key=api_key)


# ==========================================
# INTERNAL RISK TOOLS
# ==========================================


def get_customer_history(db: Session, customer_id: str | None):
    return analyze_customer_history(db=db, customer_id=customer_id)


def check_velocity(db: Session, customer_id: str | None):
    return analyze_velocity(db=db, customer_id=customer_id, include_current=True)


def analyze_transaction(amount: float, average_amount: float, transaction_count: int):
    return analyze_amount(
        amount=amount,
        average_amount=average_amount,
        transaction_count=transaction_count,
    )


def check_device(db: Session, device_id: str | None, customer_id: str | None):
    return analyze_device(db=db, device_id=device_id, customer_id=customer_id)


def check_failed_payments(
    db: Session,
    customer_id: str | None,
    current_status: str = "SUCCESS",
):
    return analyze_failed_payments(
        db=db,
        customer_id=customer_id,
        current_status=current_status,
        include_current=True,
    )


def check_location(db: Session, customer_id: str | None, location: str | None):
    return analyze_location(
        db=db,
        customer_id=customer_id,
        current_location=location,
    )


def collect_risk_evidence(db: Session, transaction_data: dict) -> dict:
    """Deterministic evidence collection helper."""
    customer_id = transaction_data.get("customer_id")
    amount = float(transaction_data.get("amount", 0) or 0)
    device_id = transaction_data.get("device_id")
    location = transaction_data.get("location")
    payment_status = transaction_data.get("payment_status", "SUCCESS")

    history = get_customer_history(db=db, customer_id=customer_id)
    velocity = check_velocity(db=db, customer_id=customer_id)
    amount_analysis = analyze_transaction(
        amount=amount,
        average_amount=history["average_amount"],
        transaction_count=history["transaction_count"],
    )
    device = check_device(db=db, device_id=device_id, customer_id=customer_id)
    failure_analysis = check_failed_payments(
        db=db, customer_id=customer_id, current_status=payment_status
    )
    location_analysis = check_location(
        db=db, customer_id=customer_id, location=location
    )

    return {
        "customer_history": history,
        "velocity": velocity,
        "amount_analysis": amount_analysis,
        "device": device,
        "failure_analysis": failure_analysis,
        "location_analysis": location_analysis,
    }


# ==========================================
# GEMINI FUNCTION DECLARATIONS
# ==========================================

customer_history_tool = {
    "type": "function",
    "name": "get_customer_history",
    "description": (
        "Retrieves verified historical transaction information "
        "for a customer from the RazorGuard database."
    ),
    "parameters": {
        "type": "object",
        "properties": {
            "customer_id": {
                "type": "string",
                "description": "Customer identifier.",
            }
        },
        "required": ["customer_id"],
    },
}

velocity_tool = {
    "type": "function",
    "name": "check_velocity",
    "description": (
        "Checks the number of recent transactions for a customer "
        "within the last 10 minutes using the RazorGuard database."
    ),
    "parameters": {
        "type": "object",
        "properties": {
            "customer_id": {
                "type": "string",
                "description": "Customer identifier.",
            }
        },
        "required": ["customer_id"],
    },
}

transaction_analysis_tool = {
    "type": "function",
    "name": "analyze_transaction",
    "description": (
        "Determines whether the current transaction amount is "
        "unusual compared with the customer's historical average."
    ),
    "parameters": {
        "type": "object",
        "properties": {
            "amount": {
                "type": "number",
                "description": "Current transaction amount.",
            },
            "average_amount": {
                "type": "number",
                "description": "Historical average transaction amount.",
            },
            "transaction_count": {
                "type": "integer",
                "description": "Number of historical transactions.",
            },
        },
        "required": ["amount", "average_amount", "transaction_count"],
    },
}

device_tool = {
    "type": "function",
    "name": "check_device",
    "description": (
        "Checks whether an application-level device identifier is "
        "associated with multiple customer accounts."
    ),
    "parameters": {
        "type": "object",
        "properties": {
            "device_id": {
                "type": "string",
                "description": "Device identifier.",
            },
            "customer_id": {
                "type": "string",
                "description": "Current customer identifier.",
            },
        },
        "required": ["device_id", "customer_id"],
    },
}

failed_payments_tool = {
    "type": "function",
    "name": "check_failed_payments",
    "description": (
        "Checks the customer's failed payment history, recent failures, "
        "and repeated-failure-before-success patterns."
    ),
    "parameters": {
        "type": "object",
        "properties": {
            "customer_id": {
                "type": "string",
                "description": "Customer identifier.",
            },
        },
        "required": ["customer_id"],
    },
}

location_tool = {
    "type": "function",
    "name": "check_location",
    "description": (
        "Compares the current transaction location against the customer's "
        "recorded historical locations."
    ),
    "parameters": {
        "type": "object",
        "properties": {
            "customer_id": {
                "type": "string",
                "description": "Customer identifier.",
            },
            "location": {
                "type": "string",
                "description": "Current transaction location.",
            },
        },
        "required": ["customer_id", "location"],
    },
}

risk_tools = [
    customer_history_tool,
    velocity_tool,
    transaction_analysis_tool,
    device_tool,
    failed_payments_tool,
    location_tool,
]


# ==========================================
# GEMINI RISK AGENT
# ==========================================


def _execute_tool(
    db: Session,
    name: str,
    args: dict,
    transaction_data: dict,
    collected_evidence: dict,
) -> dict:
    if name == "get_customer_history":
        result = get_customer_history(
            db=db,
            customer_id=args.get("customer_id") or transaction_data.get("customer_id"),
        )
        collected_evidence["customer_history"] = result
        return result

    if name == "check_velocity":
        result = check_velocity(
            db=db,
            customer_id=args.get("customer_id") or transaction_data.get("customer_id"),
        )
        collected_evidence["velocity"] = result
        return result

    if name == "analyze_transaction":
        result = analyze_transaction(
            amount=float(args.get("amount", transaction_data.get("amount", 0))),
            average_amount=float(args.get("average_amount", 0)),
            transaction_count=int(args.get("transaction_count", 0)),
        )
        collected_evidence["amount_analysis"] = result
        return result

    if name == "check_device":
        result = check_device(
            db=db,
            device_id=args.get("device_id") or transaction_data.get("device_id"),
            customer_id=args.get("customer_id") or transaction_data.get("customer_id"),
        )
        collected_evidence["device"] = result
        return result

    if name == "check_failed_payments":
        result = check_failed_payments(
            db=db,
            customer_id=args.get("customer_id") or transaction_data.get("customer_id"),
            current_status=transaction_data.get("payment_status", "SUCCESS"),
        )
        collected_evidence["failure_analysis"] = result
        return result

    if name == "check_location":
        result = check_location(
            db=db,
            customer_id=args.get("customer_id") or transaction_data.get("customer_id"),
            location=args.get("location") or transaction_data.get("location"),
        )
        collected_evidence["location_analysis"] = result
        return result

    return {"error": f"Unknown tool requested: {name}"}


def run_risk_agent(db: Session, transaction_data: dict):
    client = _get_client()

    prompt = f"""
You are RazorGuard AI, an AI payment risk investigation agent.

Investigate the transaction using the available internal tools.

IMPORTANT RULES:

1. Use only verified tool results as evidence.
2. Never invent customer history.
3. Never invent device information.
4. Never invent transaction velocity or location history.
5. Never invent failed payment history.
6. Do not modify any numerical risk score.
7. Clearly identify unavailable evidence.
8. Do not assume an unavailable signal is safe.

CURRENT TRANSACTION:

{json.dumps(transaction_data, indent=2)}

Available investigation tools:

- get_customer_history
- check_velocity
- analyze_transaction
- check_device
- check_failed_payments
- check_location

Investigate the transaction systematically.

After gathering the necessary evidence, provide a concise
investigation explaining what the tools found.
"""

    interaction = client.interactions.create(
        model=GEMINI_MODEL,
        input=prompt,
        tools=risk_tools,
    )

    tool_calls = []
    collected_evidence = {}
    max_turns = 5

    for _ in range(max_turns):
        function_calls = [
            step for step in interaction.steps if step.type == "function_call"
        ]

        if not function_calls:
            break

        function_results = []
        for step in function_calls:
            name = step.name
            args = step.arguments or {}

            result = _execute_tool(
                db=db,
                name=name,
                args=args,
                transaction_data=transaction_data,
                collected_evidence=collected_evidence,
            )

            tool_calls.append(
                {
                    "tool": name,
                    "arguments": args,
                    "result": result,
                }
            )

            function_results.append(
                {
                    "type": "function_result",
                    "name": name,
                    "call_id": step.id,
                    "result": [
                        {
                            "type": "text",
                            "text": json.dumps(result),
                        }
                    ],
                }
            )

        interaction = client.interactions.create(
            model=GEMINI_MODEL,
            previous_interaction_id=interaction.id,
            input=function_results,
            tools=risk_tools,
        )

    return {
        "agent_response": getattr(interaction, "output_text", "") or "",
        "tool_calls": tool_calls,
        "evidence": collected_evidence,
    }
