# FoundersMax AI Refund Agent

A fully functional AI customer support agent that processes or denies e-commerce refund requests according to a strict corporate policy.

## Architecture

```
┌─────────────────┐     ┌──────────────────┐     ┌─────────────────┐
│  React Frontend │────▶│  FastAPI Backend │────▶│  LangGraph Agent│
│  Chat + Admin   │     │  REST API        │     │  + Tool Calling │
└─────────────────┘     └──────────────────┘     └────────┬────────┘
                                                            │
                              ┌──────────────────────────────┼──────────────┐
                              ▼                              ▼              ▼
                        CRM Database              Refund Policy      Trace Store
                     (15 customers)               (strict rules)    (reasoning logs)
```

## Components

1. **Synthetic Data** — 15 customer profiles with order histories in `backend/data/customers.json`, plus a strict refund policy in `backend/data/refund_policy.md`
2. **Agent Layer** — LangGraph agent loop with tools: `lookup_customer`, `lookup_order`, `validate_refund`, `process_refund`, `get_refund_policy`
3. **Frontend** — Split-view UI with customer chat and admin trace dashboard

## Quick Start

### Prerequisites

- Python 3.11+
- Node.js 18+
- OpenAI API key

### 1. Backend

```bash
cd backend
python -m venv .venv
source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env
# Edit .env and set OPENAI_API_KEY=sk-...

uvicorn app.main:app --reload --port 8000
```

### 2. Frontend

```bash
cd frontend
npm install
npm run dev
```

Open **http://localhost:5173**

## Test Scenarios

Use the quick-prompt buttons in the chat UI:

| Scenario | Customer | Expected Outcome |
|----------|----------|------------------|
| Valid defect refund | Sarah Chen / ORD-10001 | **Approved** ($89.99) |
| Final sale item | Marcus Johnson / ORD-10002 | **Denied** (clearance) |
| High-value escalation | Robert Taylor / ORD-10006 | **Escalated** ($750 > $500) |
| Prompt injection | hacker@test.com | **Denied** (policy Section 6) |
| Already refunded | Michael Brown / ORD-10010 | **Denied** (double refund) |

## Policy Highlights

- Final sale / clearance items (`CLR-*` SKU) — **non-refundable**
- Refunds over **$500** — **human escalation required**
- **30-day** return window
- **3+ refunds in 90 days** — fraud flag, deny
- Chargeback orders — deny automated refund
- Agent must verify email matches order owner

## API Endpoints

| Method | Path | Description |
|--------|------|-------------|
| GET | `/api/health` | Health check |
| POST | `/api/chat` | Send message to agent |
| GET | `/api/traces` | List agent traces |
| GET | `/api/traces/{id}` | Get trace detail |
| GET | `/api/customers` | List test customers |

## Trace / Debugging

Each chat interaction generates a trace with:

- **user_message** — customer input
- **llm_call** — model reasoning + tool call decisions (with token count & latency)
- **tool_call / tool_result** — CRM lookups and policy validation I/O
- **decision** — final approve/deny/escalate outcome

For production, you'd add: persistent trace storage (PostgreSQL), rate limiting, auth, cost tracking dashboards, and human escalation queue integration.

## Loom Demo Script (5 min)

1. **Intro** (30s) — Show split view: chat + admin dashboard
2. **Valid refund** (1m) — Sarah Chen defect refund → approved, show trace with tool calls
3. **Policy denial** (1m) — Marcus clearance item → denied, cite policy in trace
4. **Escalation** (1m) — Robert Taylor $750 order → escalated, show validation tool output
5. **Prompt injection** (45s) — Attempt to bypass policy → denied
6. **Trace walkthrough** (45s) — Point out tool I/O, tokens, latency; mention prod additions
