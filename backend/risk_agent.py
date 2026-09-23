import os
import json

from dotenv import load_dotenv
from google import genai
from sqlalchemy.orm import Session

from risk_intelligence import (
    analyze_customer_history,
    analyze_velocity,
    analyze_amount
)

from models import Transaction


load_dotenv()

api_key = os.getenv("GEMINI_API_KEY")

if not api_key:
    raise ValueError("GEMINI_API_KEY is not set in .env")

client = genai.Client(api_key=api_key)


# ==========================================
# INTERNAL RISK TOOLS
# ==========================================

def get_customer_history(
    db: Session,
    customer_id: str | None
):
    return analyze_customer_history(
        db=db,
        customer_id=customer_id
    )


def check_velocity(
    db: Session,
    customer_id: str | None
):
    return analyze_velocity(
        db=db,
        customer_id=customer_id
    )


def analyze_transaction(
    amount: float,
    average_amount: float,
    transaction_count: int
):
    return analyze_amount(
        amount=amount,
        average_amount=average_amount,
        transaction_count=transaction_count
    )


def check_device(
    db: Session,
    device_id: str | None,
    customer_id: str | None
):
    if not device_id:
        return {
            "device_id": None,
            "device_found": False,
            "device_reused": False,
            "accounts_using_device": 0
        }

    transactions = (
        db.query(Transaction)
        .filter(Transaction.device_id == device_id)
        .all()
    )

    customer_ids = {
        transaction.customer_id
        for transaction in transactions
        if transaction.customer_id
    }

    return {
        "device_id": device_id,
        "device_found": len(transactions) > 0,
        "device_reused": len(customer_ids) > 1,
        "accounts_using_device": len(customer_ids)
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
                "description": "Customer identifier."
            }
        },
        "required": ["customer_id"]
    }
}


velocity_tool = {
    "type": "function",
    "name": "check_velocity",
    "description": (
        "Checks the number of recent transactions for a customer "
        "using the RazorGuard database."
    ),
    "parameters": {
        "type": "object",
        "properties": {
            "customer_id": {
                "type": "string",
                "description": "Customer identifier."
            }
        },
        "required": ["customer_id"]
    }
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
                "description": "Current transaction amount."
            },
            "average_amount": {
                "type": "number",
                "description": "Historical average transaction amount."
            },
            "transaction_count": {
                "type": "integer",
                "description": "Number of historical transactions."
            }
        },
        "required": [
            "amount",
            "average_amount",
            "transaction_count"
        ]
    }
}


device_tool = {
    "type": "function",
    "name": "check_device",
    "description": (
        "Checks whether a device is associated with multiple "
        "customer accounts."
    ),
    "parameters": {
        "type": "object",
        "properties": {
            "device_id": {
                "type": "string",
                "description": "Device identifier."
            },
            "customer_id": {
                "type": "string",
                "description": "Current customer identifier."
            }
        },
        "required": [
            "device_id",
            "customer_id"
        ]
    }
}


risk_tools = [
    customer_history_tool,
    velocity_tool,
    transaction_analysis_tool,
    device_tool
]


# ==========================================
# GEMINI RISK AGENT
# ==========================================

def run_risk_agent(
    db: Session,
    transaction_data: dict
):

    prompt = f"""
You are RazorGuard AI, an AI payment risk investigation agent.

Investigate the transaction using the available internal tools.

IMPORTANT RULES:

1. Use only verified tool results as evidence.
2. Never invent customer history.
3. Never invent device information.
4. Never invent transaction velocity.
5. Never invent transaction patterns.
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

Investigate the transaction systematically.

After gathering the necessary evidence, provide a concise
investigation explaining what the tools found.
"""

    interaction = client.interactions.create(
        model="gemini-3.5-flash-lite",
        input=prompt,
        tools=risk_tools
    )

    tool_calls = []
    collected_evidence = {}

    # --------------------------------------
    # Process requested tools
    # --------------------------------------

    function_calls = [
        step
        for step in interaction.steps
        if step.type == "function_call"
    ]

    if not function_calls:
        return {
            "agent_response": interaction.output_text,
            "tool_calls": [],
            "evidence": {}
        }

    for step in function_calls:

        name = step.name
        args = step.arguments

        tool_calls.append({
            "tool": name,
            "arguments": args
        })

        # -------------------------------
        # Customer history
        # -------------------------------

        if name == "get_customer_history":

            result = get_customer_history(
                db=db,
                customer_id=args["customer_id"]
            )

            collected_evidence["customer_history"] = result

        # -------------------------------
        # Velocity
        # -------------------------------

        elif name == "check_velocity":

            result = check_velocity(
                db=db,
                customer_id=args["customer_id"]
            )

            collected_evidence["velocity"] = result

        # -------------------------------
        # Amount analysis
        # -------------------------------

        elif name == "analyze_transaction":

            result = analyze_transaction(
                amount=args["amount"],
                average_amount=args["average_amount"],
                transaction_count=args["transaction_count"]
            )

            collected_evidence["amount_analysis"] = result

        # -------------------------------
        # Device analysis
        # -------------------------------

        elif name == "check_device":

            result = check_device(
                db=db,
                device_id=args["device_id"],
                customer_id=args["customer_id"]
            )

            collected_evidence["device"] = result

        else:

            result = {
                "error": "Unknown tool requested"
            }

        print("\n================================")
        print("AI AGENT TOOL")
        print("================================")
        print(f"Tool: {name}")
        print(f"Arguments: {args}")
        print(f"Result: {result}")

    # --------------------------------------
    # Send tool results back to Gemini
    # --------------------------------------

    function_results = []

    for step in function_calls:

        name = step.name
        args = step.arguments

        if name == "get_customer_history":

            result = collected_evidence["customer_history"]

        elif name == "check_velocity":

            result = collected_evidence["velocity"]

        elif name == "analyze_transaction":

            result = collected_evidence["amount_analysis"]

        elif name == "check_device":

            result = collected_evidence["device"]

        else:

            result = {
                "error": "Unknown tool requested"
            }

        function_results.append({
            "type": "function_result",
            "name": name,
            "call_id": step.id,
            "result": [
                {
                    "type": "text",
                    "text": json.dumps(result)
                }
            ]
        })

    # --------------------------------------
    # Final Gemini investigation
    # --------------------------------------

    final_interaction = client.interactions.create(
        model="gemini-3.5-flash-lite",
        previous_interaction_id=interaction.id,
        input=function_results,
        tools=risk_tools
    )

    return {
        "agent_response": final_interaction.output_text,
        "tool_calls": tool_calls,
        "evidence": collected_evidence
    }