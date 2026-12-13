# RazorGuard AI

**Razorpay AI Buildathon 2026 — Track 02: AI Risk Manager**

> **"RazorGuard AI doesn't just predict fraud. It investigates risk."**

RazorGuard AI is an AI-powered payment risk investigation and decision-support system built with FastAPI, Google Gemini (`google-genai` Interactions API & structured outputs), Razorpay Test Mode, and a React + TypeScript + Tailwind CSS monitoring console.

Instead of stopping at a black-box probability score, RazorGuard AI pairs a deterministic scoring engine with an agentic investigation workflow that gathers verified customer history, velocity, amount anomalies, application-level device reuse, failed payment patterns, and location changes—then produces an explainable investigation report, deterministic policy decision (`ALLOW` / `REVIEW` / `BLOCK`), and full audit trail.

---

## Architecture

```text
Razorpay Test Payment / API Request
        │
        ▼
Razorpay Webhook (HMAC-SHA256 Verified + Order Notes Fallback)
        │
        ▼
Risk Intelligence Engine (backend/risk_intelligence.py)
  ├── Customer History & Account Age
  ├── 10-Minute Velocity Analysis
  ├── Amount Anomaly (>= 3x baseline)
  ├── Application-Level Device Reuse
  ├── Failed Payment Pattern Analysis
  └── Geographic Location Change Detection
        │
        ▼
Deterministic Risk Engine (backend/risk_engine.py) ──► Numerical Score (0–100)
        │
        ▼
AI Risk Agent (backend/risk_agent.py) ──► Gemini Interactions API Tool Calling
  ├── get_customer_history()
  ├── check_velocity()
  ├── analyze_transaction()
  ├── check_device()
  ├── check_failed_payments()
  └── check_location()
        │
        ▼
Gemini AI Investigator (backend/ai_investigator.py) ──► Structured Report
        │
        ▼
Deterministic Decision Engine (backend/decision_engine.py) ──► ALLOW / REVIEW / BLOCK
        │
        ▼
SQLite / PostgreSQL Storage (Transactions + Investigations + AuditTrail)
        │
        ▼
React + TypeScript Risk Monitoring Dashboard (frontend/)
```

### Separation of Authority
1. **Risk Engine (`risk_engine.py`)**: Authoritative deterministic score (`0–100`) and risk level (`LOW`, `MEDIUM`, `HIGH`). Gemini cannot alter the numerical score.
2. **AI Risk Agent (`risk_agent.py`)**: Uses Gemini function calling via the Interactions API to query verified internal tools.
3. **AI Investigator (`ai_investigator.py`)**: Synthesizes verified evidence into structured `summary`, `evidence`, `reasoning`, and advisory `recommendation`.
4. **Decision Engine (`decision_engine.py`)**: Enforces deterministic backend policies (`ALLOW`, `REVIEW`, `BLOCK`) with confidence scores and explicit `ADVISORY_DECISION` status (distinguishing policy decisions from automated gateway blocking).

---

## Tech Stack

- **Backend**: Python, FastAPI, Pydantic, SQLAlchemy, SQLite (PostgreSQL-ready via `DATABASE_URL`)
- **AI**: Google Gemini API (`gemini-3.5-flash-lite`), `google-genai==2.24.0` (Interactions API + Structured JSON Output)
- **Payments**: Razorpay Test Mode, Checkout, Orders API, Webhooks (HMAC-SHA256 verification + order-fetch notes fallback)
- **Frontend**: React 18, TypeScript, Tailwind CSS, Recharts, Framer Motion, Lucide Icons

---

## Deterministic Risk Rules

| Signal | Condition | Score |
|---|---|---|
| Very large transaction | Amount >= ₹50,000 | +20 |
| Above-normal transaction | Amount >= ₹20,000 | +10 |
| New customer | Account age <= 7 days | +15 |
| Failed payment history | >= 3 failed attempts or retry-before-success pattern | +15 |
| Reused device | Application-level `device_id` seen across > 1 customer account | +15 |
| High velocity | >= 3 transactions within 10 minutes | +20 |
| Amount anomaly | Amount >= 3x historical average (>= 3 prior successful txs) | +20 |
| Location anomaly | Unexpected change from customer's recorded location history | +15 |

Scores are capped at `100`. Classification: `0–30` (`LOW`), `31–70` (`MEDIUM`), `71–100` (`HIGH`).
*(Note: IP reputation checking is intentionally excluded from this project scope.)*

---

## API Endpoints

| Method | Endpoint | Purpose |
|---|---|---|
| `GET` | `/health` | Health check |
| `POST` | `/payments/create-order` | Create Razorpay order with `customer_id`, `device_id`, and `location` in `notes` |
| `GET` | `/checkout` | Built-in Razorpay Test Checkout page |
| `POST` | `/webhooks/razorpay` | Verified Razorpay webhook (`payment.authorized`, `payment.captured`, `payment.failed`) |
| `POST` | `/transactions/analyze` | Run full investigation pipeline directly |
| `GET` | `/transactions` | List transactions with filters (`risk_level`, `decision`, `customer_id`, `date_from`, `date_to`) |
| `GET` | `/investigations` | List structured AI investigation records |
| `GET` | `/transactions/{id}/investigation` | Get investigation details for a transaction |
| `GET` | `/audit-trail` | Full investigation audit trail |
| `GET` | `/transactions/{id}/audit` | Audit trail entry for a transaction |
| `GET` | `/dashboard/summary` | Aggregated overview metrics |
| `GET` | `/dashboard/analytics` | Chart datasets (risk, decisions, score buckets, daily volume, top factors) |
| `GET` | `/customers/{id}/history` | Customer transaction history |
| `GET` | `/customers/{id}/risk-intelligence` | Customer intelligence summary |

---

## Local Setup & Running

### 1. Backend
```powershell
cd backend
.\venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
# Copy .env.example to .env and configure RAZORPAY_* and GEMINI_API_KEY
uvicorn main:app --reload
```
- API Docs: http://localhost:8000/docs
- Test Checkout: http://localhost:8000/checkout

### 2. Frontend Dashboard
```powershell
cd frontend
npm install
# Copy .env.example to .env if overriding VITE_API_BASE_URL
npm run dev
```
- Dashboard: http://localhost:5173

### 3. Run End-to-End Tests
```powershell
cd backend
.\venv\Scripts\python.exe -m unittest tests/test_end_to_end.py -v
```

---

## Deployment Guide

### Backend (Render / Railway)
1. Set root directory to `backend/` and start command from `Procfile`:
   `uvicorn main:app --host 0.0.0.0 --port ${PORT:-8000}`
2. Configure environment variables: `RAZORPAY_KEY_ID`, `RAZORPAY_KEY_SECRET`, `RAZORPAY_WEBHOOK_SECRET`, `GEMINI_API_KEY`, `DATABASE_URL` (PostgreSQL connection string for production), and `ALLOWED_ORIGINS` (your Vercel URL).
3. Update Razorpay Dashboard Webhook URL to `https://<your-backend-host>/webhooks/razorpay` subscribing to `payment.authorized`, `payment.captured`, and `payment.failed`.

### Frontend (Vercel)
1. Set root directory to `frontend/`.
2. Build command: `npm run build`, Output directory: `dist` (`vercel.json` handles SPA rewrites).
3. Set `VITE_API_BASE_URL` to your deployed FastAPI backend URL.
