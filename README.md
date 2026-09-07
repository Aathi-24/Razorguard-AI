# 🛡️ RazorGuard AI

### AI-Powered Payment Risk Manager

> **RazorGuard AI doesn't just predict fraud. It investigates risk.**

RazorGuard AI is an intelligent payment risk management system designed to analyze transactions, identify suspicious behavior, investigate multiple risk signals, and provide explainable risk decisions.

Instead of relying on a simple **fraud / not-fraud** classification, RazorGuard AI combines transaction behavior, customer history, IP intelligence, device signals, velocity patterns, and AI-powered investigation to help merchants make faster and more informed payment-risk decisions.

---

## 🚀 Project Overview

Digital payment fraud is becoming increasingly sophisticated. A suspicious transaction cannot always be identified using a single signal such as transaction amount.

A transaction may appear normal by itself but become highly suspicious when combined with:

* Unusually large transaction amounts
* Newly created customer accounts
* Suspicious IP addresses
* Multiple failed payment attempts
* Reused devices
* Unusual transaction timing
* Abnormal transaction velocity
* Geographic anomalies
* Deviations from customer spending behavior

**RazorGuard AI** is designed to bring these signals together into a unified risk investigation workflow.

### Core Flow

```text
Payment Event
      │
      ▼
Transaction Processing
      │
      ▼
Risk Detection
      │
      ▼
AI Risk Investigation
      │
      ├── Customer History
      ├── IP Reputation
      ├── Device Intelligence
      ├── Transaction Analysis
      └── Velocity Analysis
      │
      ▼
Evidence Correlation
      │
      ▼
Risk Score
      │
      ▼
ALLOW / REVIEW / BLOCK
      │
      ▼
Explainable Risk Dashboard
```

---

# 🎯 Problem Statement

Traditional payment fraud systems often focus on binary decisions:

```text
Fraud → YES / NO
```

This approach can make it difficult for merchants or risk teams to understand:

* Why was the transaction flagged?
* Which signals contributed to the decision?
* Is the transaction actually fraudulent or simply unusual?
* What evidence supports the decision?
* Should the transaction be allowed, reviewed, or blocked?

RazorGuard AI addresses this by introducing an **investigation-first approach**.

```text
Detect
  ↓
Investigate
  ↓
Correlate
  ↓
Explain
  ↓
Decide
```

---

# 💡 Solution

RazorGuard AI evaluates transactions using multiple risk signals and generates an explainable risk assessment.

Instead of simply returning:

> "Fraud detected."

the system provides:

```text
Risk Score: 91 / 100

Risk Level: HIGH

Recommendation: REVIEW

Risk Factors:
✓ Unusual transaction amount
✓ New customer account
✓ Suspicious IP reputation
✓ Multiple failed payment attempts
✓ Device reused across accounts
```

This makes the system more transparent and useful for human risk analysts.

---

# ⭐ Key Features

## 1. Transaction Risk Scoring

Every transaction receives a numerical risk score between:

```text
0 – 100
```

Risk levels:

|  Score | Risk Level | Recommendation |
| -----: | ---------- | -------------- |
|   0–30 | 🟢 LOW     | ALLOW          |
|  31–70 | 🟡 MEDIUM  | REVIEW         |
| 71–100 | 🔴 HIGH    | REVIEW / BLOCK |

---

## 2. Multi-Factor Risk Analysis

RazorGuard considers multiple signals instead of relying on a single fraud indicator.

Current signals include:

* Transaction amount
* Customer account age
* IP reputation
* Failed payment attempts
* Device reuse
* Customer history
* Transaction patterns

Additional intelligence signals are planned for future versions.

---

## 3. Explainable Risk Decisions

Every risk score is accompanied by the factors that contributed to it.

Example:

```text
Risk Score: 90/100
Risk Level: HIGH

Reasons:

+20 Large transaction amount
+15 New customer account
+25 Suspicious IP reputation
+15 Multiple failed attempts
+15 Device reused across accounts
```

This provides transparency instead of treating the AI as a black box.

---

## 4. Customer Transaction History

RazorGuard stores transactions and allows historical analysis.

Example:

```text
Customer: CUST_201

Previous Transactions:
₹1,200
₹2,400
₹1,850

Current Transaction:
₹74,999
```

The system can identify significant deviations from historical behavior.

---

## 5. Transaction Database

Transactions are persisted using SQLite and SQLAlchemy.

Stored information includes:

* Transaction ID
* Amount
* Currency
* Customer ID
* IP address
* Device ID
* Location
* Account age
* Failed attempts
* Risk score
* Risk level
* Recommendation
* Timestamp

---

## 6. REST API

RazorGuard exposes REST APIs through FastAPI.

Current endpoints:

```text
GET  /
GET  /health

POST /transactions/analyze

GET  /transactions

GET  /customers/{customer_id}/history
```

---

## 7. AI Risk Investigator

The planned AI layer transforms RazorGuard from a simple rule engine into an intelligent investigation system.

Instead of asking an LLM to directly classify a transaction, the AI investigator will use specialized tools such as:

```text
check_ip_reputation()
get_customer_history()
analyze_transaction()
check_device()
check_velocity()
```

The agent will gather evidence first and then reason over the collected information.

This creates a more reliable architecture:

```text
Transaction
     ↓
Risk Engine
     ↓
AI Investigator
     ↓
Tool Calls
     ↓
Evidence
     ↓
AI Reasoning
     ↓
Explainable Recommendation
```

---

# 🧠 Agentic AI Approach

The core idea behind RazorGuard AI is **evidence-grounded investigation**.

A conventional approach might look like:

```text
Transaction JSON
       ↓
      LLM
       ↓
"Is this fraud?"
```

RazorGuard AI aims to use:

```text
Transaction
     ↓
AI Investigator
     ↓
┌─────────────────────────┐
│ Customer History Tool   │
│ IP Reputation Tool      │
│ Device Analysis Tool    │
│ Velocity Analysis Tool  │
│ Transaction Tool        │
└─────────────────────────┘
     ↓
Collected Evidence
     ↓
AI Reasoning
     ↓
Risk Explanation
     ↓
Recommendation
```

This reduces unsupported AI assumptions and makes the investigation process more transparent.

---

# 🏗️ System Architecture

```text
                         ┌───────────────────┐
                         │ Payment / Razorpay│
                         │     Test Mode     │
                         └─────────┬─────────┘
                                   │
                                Webhook
                                   │
                                   ▼
                         ┌───────────────────┐
                         │   FastAPI API     │
                         │     Backend       │
                         └─────────┬─────────┘
                                   │
                    ┌──────────────┴──────────────┐
                    │                             │
                    ▼                             ▼
           ┌────────────────┐           ┌────────────────┐
           │   Risk Engine  │           │    Database    │
           │                │           │ SQLite / SQLA  │
           └───────┬────────┘           └───────┬────────┘
                   │                            │
                   └─────────────┬──────────────┘
                                 ▼
                       ┌────────────────────┐
                       │  AI Risk           │
                       │  Investigator      │
                       └─────────┬──────────┘
                                 │
              ┌──────────────────┼──────────────────┐
              │                  │                  │
              ▼                  ▼                  ▼
        Customer Tool       IP Risk Tool      Device Tool
              │                  │                  │
              └──────────────────┼──────────────────┘
                                 ▼
                        Evidence Correlation
                                 │
                                 ▼
                         Decision Engine
                                 │
                  ┌──────────────┼──────────────┐
                  ▼              ▼              ▼
                ALLOW          REVIEW          BLOCK
                                 │
                                 ▼
                         Risk Dashboard
```

---

# 🛠️ Technology Stack

## Backend

* Python
* FastAPI
* Pydantic
* SQLAlchemy
* SQLite

## Frontend

Planned:

* React.js
* TypeScript
* Tailwind CSS
* Recharts
* Framer Motion

## AI

Planned:

* Large Language Model
* Function / Tool Calling
* Agentic AI architecture
* Structured outputs
* Evidence-grounded reasoning

## Machine Learning

Planned:

* Scikit-learn
* Pandas
* NumPy
* Anomaly detection
* Classification models

## Payment Integration

Planned:

* Razorpay Test Mode
* Razorpay Payments API
* Razorpay Webhooks

## Development

* VS Code
* Git
* GitHub
* REST APIs
* Swagger / OpenAPI

---

# 📂 Project Structure

Current project structure:

```text
razorguard-ai/
│
├── backend/
│   │
│   ├── venv/
│   │
│   ├── main.py
│   ├── database.py
│   ├── models.py
│   ├── schemas.py
│   ├── risk_engine.py
│   ├── requirements.txt
│   ├── .env
│   └── razorguard.db
│
├── frontend/
│
├── data/
│
├── docs/
│
└── README.md
```

The project structure will evolve as additional components are implemented.

---

# ⚙️ Installation & Setup

## 1. Clone the repository

```bash
git clone <YOUR_GITHUB_REPOSITORY_URL>
cd razorguard-ai
```

---

## 2. Navigate to backend

```bash
cd backend
```

---

## 3. Create virtual environment

Windows:

```bash
python -m venv venv
```

Activate:

```bash
venv\Scripts\activate
```

Linux / macOS:

```bash
python3 -m venv venv
source venv/bin/activate
```

---

## 4. Install dependencies

```bash
pip install -r requirements.txt
```

---

## 5. Start the FastAPI server

```bash
uvicorn main:app --reload
```

The API will be available at:

```text
http://127.0.0.1:8000
```

---

# 📚 API Documentation

RazorGuard uses FastAPI's automatic OpenAPI documentation.

After starting the server, visit:

```text
http://127.0.0.1:8000/docs
```

You can test the APIs directly through Swagger UI.

---

# 🧪 Example API Request

### Endpoint

```text
POST /transactions/analyze
```

### Request

```json
{
  "transaction_id": "TXN_1022",
  "amount": 74999,
  "currency": "INR",
  "customer_id": "CUST_201",
  "ip_address": "192.168.1.10",
  "ip_risk": true,
  "device_id": "DEV_827",
  "device_reused": true,
  "location": "Chennai",
  "account_age_days": 2,
  "failed_attempts": 3
}
```

### Response

```json
{
  "transaction_id": "TXN_1022",
  "amount": 74999,
  "currency": "INR",
  "risk_score": 90,
  "risk_level": "HIGH",
  "recommendation": "REVIEW",
  "risk_factors": [
    "Large transaction amount",
    "New customer account",
    "Suspicious IP reputation",
    "Multiple failed payment attempts",
    "Device reused across multiple accounts"
  ]
}
```

---

# 🧪 Example Risk Scenarios

## 🟢 Low Risk

```text
Amount: ₹1,200
Account Age: 180 days
IP Risk: No
Failed Attempts: 0
Device Reused: No
```

Result:

```text
Risk Score: 0
Risk Level: LOW
Recommendation: ALLOW
```

---

## 🟡 Medium Risk

```text
Amount: ₹25,000
Account Age: 30 days
IP Risk: No
Failed Attempts: 1
Device Reused: No
```

Result:

```text
Risk Score: 10
Risk Level: LOW
Recommendation: ALLOW
```

The scoring model will be expanded as additional signals are introduced.

---

## 🔴 High Risk

```text
Amount: ₹74,999
Account Age: 2 days
IP Risk: Yes
Failed Attempts: 3
Device Reused: Yes
```

Result:

```text
Risk Score: 90
Risk Level: HIGH
Recommendation: REVIEW
```

---

# 🔐 Security Considerations

RazorGuard AI is being developed with security in mind.

Important practices include:

* API keys stored in environment variables
* No credentials committed to Git
* Use of Razorpay Test Mode during development
* No real customer payment information in the demo
* Synthetic transaction data for testing
* Input validation using Pydantic
* Separation of frontend and backend services

### Never commit:

```text
.env
venv/
*.db
API keys
secret keys
credentials
```

Add these to `.gitignore`.

Example:

```gitignore
venv/
.env
*.db
__pycache__/
*.pyc
```

---

# 📊 Risk Scoring Strategy

The initial prototype uses an explainable weighted rule-based approach.

Example:

| Risk Signal              | Points |
| ------------------------ | -----: |
| Large transaction        |    +20 |
| New account              |    +15 |
| Suspicious IP            |    +25 |
| Multiple failed attempts |    +15 |
| Device reuse             |    +15 |
| Unusual timing           |    +10 |

Maximum score:

```text
100
```

This approach provides a transparent baseline before introducing machine-learning and AI-based investigation.

---

# 🔮 Future Roadmap

## Phase 1 — Foundation ✅

* [x] FastAPI backend
* [x] Transaction schema
* [x] Risk scoring engine
* [x] SQLite database
* [x] Transaction persistence
* [x] Customer transaction history
* [x] REST API
* [x] Swagger documentation

## Phase 2 — Payment Integration 🚧

* [ ] Razorpay Test Mode
* [ ] Payment creation
* [ ] Payment verification
* [ ] Webhook integration
* [ ] Webhook signature verification
* [ ] Idempotent event processing

## Phase 3 — Risk Intelligence

* [ ] IP reputation integration
* [ ] Geo-location analysis
* [ ] Device intelligence
* [ ] Transaction velocity detection
* [ ] Behavioral anomaly detection
* [ ] Customer spending baseline

## Phase 4 — Agentic AI ⭐

* [ ] AI Risk Investigator
* [ ] Tool calling
* [ ] Customer history tool
* [ ] IP reputation tool
* [ ] Device analysis tool
* [ ] Transaction analysis tool
* [ ] Evidence aggregation
* [ ] Explainable AI investigation

## Phase 5 — Dashboard

* [ ] React frontend
* [ ] Real-time transaction feed
* [ ] Risk analytics
* [ ] Investigation interface
* [ ] Transaction details
* [ ] Risk-factor visualization
* [ ] AI investigation timeline
* [ ] Human review / override

## Phase 6 — Intelligence & Production Readiness

* [ ] ML-based fraud detection
* [ ] Anomaly detection
* [ ] Model evaluation
* [ ] Redis/background processing
* [ ] PostgreSQL
* [ ] Authentication
* [ ] Monitoring
* [ ] Logging
* [ ] Cloud deployment

---

# 🧠 Why RazorGuard AI?

Most basic fraud projects answer:

> **"Is this transaction fraudulent?"**

RazorGuard AI aims to answer a more useful question:

> **"Why is this transaction risky, what evidence supports that conclusion, and what should the merchant do next?"**

This distinction makes RazorGuard AI an **investigation and decision-support system**, rather than simply a fraud classifier.

---

# 🏆 Buildathon Focus

RazorGuard AI is being developed for the **AI Risk Manager** track of the Razorpay AI Buildathon.

The project focuses on combining:

```text
Payment Infrastructure
        +
Risk Management
        +
Agentic AI
        +
Explainable Decisions
        +
Human-in-the-Loop Review
```

The goal is to demonstrate how AI agents can assist payment-risk teams by investigating suspicious transactions and presenting actionable evidence.

---

# 🎥 Demo Flow

The planned demonstration follows a realistic suspicious transaction:

```text
₹74,999 Transaction
        ↓
New Customer
        ↓
Suspicious IP
        ↓
Device Reuse
        ↓
Multiple Failed Attempts
        ↓
AI Investigation
        ↓
Evidence Correlation
        ↓
Risk Score: 91/100
        ↓
HIGH RISK
        ↓
MANUAL REVIEW
```

The demonstration uses synthetic data for safety and reproducibility.

---

# 📈 Expected Impact

RazorGuard AI is designed to help merchants and payment-risk teams:

* Identify suspicious transactions faster
* Combine multiple risk signals
* Reduce dependence on isolated fraud rules
* Understand why transactions are flagged
* Prioritize transactions requiring human review
* Improve investigation efficiency
* Create an auditable risk-decision process

---

# ⚠️ Current Status

> **RazorGuard AI is currently an actively developed prototype.**

The current implementation includes:

* Transaction analysis
* Rule-based risk scoring
* Risk classification
* Explainable risk factors
* SQLite persistence
* Customer transaction history
* FastAPI REST APIs

Payment integration, AI investigation, external intelligence, and the React dashboard are part of the development roadmap.

**The current prototype does not claim to provide production-grade fraud detection or automatically block real payments.**

---

# 👨‍💻 Developer

### Aadithya V

BE Computer Science & Engineering

Interested in:

* Artificial Intelligence
* Agentic AI
* Full-Stack Development
* FinTech
* Machine Learning
* Software Engineering

---

# 📄 License

This project is developed as a prototype for educational, experimentation, and buildathon purposes.

Add an appropriate open-source license before public production use.

---

# ⭐ Project Vision

```text
                    RAZORGUARD AI

              ┌────────────────────┐
              │      DETECT        │
              └─────────┬──────────┘
                        ↓
              ┌────────────────────┐
              │    INVESTIGATE     │
              └─────────┬──────────┘
                        ↓
              ┌────────────────────┐
              │     CORRELATE      │
              └─────────┬──────────┘
                        ↓
              ┌────────────────────┐
              │      EXPLAIN       │
              └─────────┬──────────┘
                        ↓
              ┌────────────────────┐
              │      DECIDE        │
              └────────────────────┘

       Beyond Fraud Prediction.
       Intelligent Risk Investigation.
```

---

## 🚀 Building the future of intelligent payment risk management.

**RazorGuard AI — Investigate every suspicious signal.**
