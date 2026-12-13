import os
from typing import Literal

from dotenv import load_dotenv
from google import genai
from pydantic import BaseModel

load_dotenv()

GEMINI_MODEL = "gemini-3.5-flash-lite"


def _get_client():
    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key:
        raise ValueError("GEMINI_API_KEY is not set in .env")
    return genai.Client(api_key=api_key)


class InvestigationResult(BaseModel):
    summary: str
    evidence: list[str]
    reasoning: str
    recommendation: Literal["ALLOW", "REVIEW", "BLOCK"]


def investigate_risk(
    transaction_data: dict,
    intelligence: dict,
    risk_result: dict,
):
    client = _get_client()

    prompt = f"""
You are RazorGuard AI, an AI payment risk investigator.

Your job is to investigate a payment using ONLY the verified
evidence provided below.

Do not invent facts.
Do not create evidence that is not present.
Do not change the numerical risk score.

TRANSACTION:
{transaction_data}

CUSTOMER INTELLIGENCE & AGENT EVIDENCE:
{intelligence}

RISK ENGINE RESULT:
{risk_result}

Investigate the transaction and provide:

1. A concise investigation summary.
2. The most important evidence.
3. Reasoning explaining why the transaction appears normal or risky.
4. A recommended action.

The recommendation must be exactly one of:

ALLOW
REVIEW
BLOCK

The risk engine score is authoritative.
You are explaining and investigating the evidence, not replacing
the numerical risk engine.

Format the fields for a concise human-readable report:
- summary: one short sentence describing the overall risk.
- evidence: 2 to 5 short factual sentences, one fact per item.
- reasoning: one or two short sentences explaining the decision.
- Use the rupee symbol (₹) when referring to INR amounts.
- Do not include headings, bullet markers, markdown, or line breaks inside fields.

Return the result using the required structured format.
"""

    response = client.models.generate_content(
        model=GEMINI_MODEL,
        contents=prompt,
        config={
            "response_mime_type": "application/json",
            "response_schema": InvestigationResult,
        },
    )

    return InvestigationResult.model_validate_json(response.text)
