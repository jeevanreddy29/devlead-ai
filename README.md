# DevLead AI — Virtual Sales Assistant & CRM

**Live App**: [https://devlead-ai.vercel.app](https://devlead-ai.vercel.app/)  
**CRM Dashboard**: [https://devlead-ai.vercel.app/crm](https://devlead-ai.vercel.app/crm)

**DevLead AI** is an AI-powered virtual sales assistant and CRM built for software development companies. It engages website visitors, extracts structured project requirements (Websites, E-commerce, Android/iOS Apps, SaaS, AI/ML, Custom Software), scores leads transparently as **Hot / Warm / Cold**, restores returning customer conversations, prevents appointment double-booking, and syncs everything into a 7-page role-protected CRM dashboard.

---

## Architecture

```mermaid
flowchart LR
    V["Website Visitor"] --> W["React + Vite Chat Widget"]
    S["CRM Staff"] --> D["React + Vite 7-Page CRM"]
    W -->|"Rate-limited + Consent"| API["FastAPI Backend"]
    D -->|"Supabase Auth JWT (ECC/JWKS + RBAC)"| API
    API --> ORCH["4-Stage SalesWorkflowOrchestrator"]
    ORCH --> A1["Lead Understanding (Gemini + RAG)"]
    ORCH --> A2["Qualification Agent (Rule Scoring)"]
    ORCH --> A3["Communication Agent (Gemini)"]
    ORCH --> A4["Appointment Agent (Overlap Check)"]
    API --> DB["Supabase PostgreSQL + RLS"]
```

### Key Engineering Highlights
- **4-Stage AI Workflow Orchestrator** (`backend/app/ai/orchestrator.py`): Coordinates Lead Understanding (Gemini Structured Outputs + Service Knowledge RAG), Transparent Rule-Based Qualification (0–100 score + human-readable rationale), Communication, and Appointment Readiness.
- **Returning Customer Continuity**: Automatically restores active conversation history on page reload (`GET /api/v1/chat/visitor/{visitor_token}/active`), verifies conversation ownership, and deduplicates returning customers by email.
- **Appointment Conflict Prevention**: Enforces time-range overlap checks in the API and a partial unique index in PostgreSQL (`003_security_and_booking_constraints.sql`).
- **Security & RBAC**: Supabase Auth (ECC P-256 JWKS + Legacy HS256), Row-Level Security (RLS), role-based guards (`admin`, `sales`, `viewer`), explicit visitor consent tracking, and sliding-window rate limiting.
- **Follow-up Delivery**: Supports real outbound email delivery via Resend (`RESEND_API_KEY`) with safe `dry_run` fallback for local development.

---

## Tech Stack
- **Frontend**: React 19, TypeScript, Vite, Tailwind CSS, Lucide Icons (deployed on **Vercel**)
- **Backend**: FastAPI, Pydantic v2, `uv`, PyJWT, `google-genai` (deployed on **Render**)
- **Database & Auth**: Supabase PostgreSQL (10 tables with RLS) + Supabase Auth

---

## Quick Start (Local Development)

### 1. Backend (FastAPI + uv)
```bash
cd backend
cp .env.example .env
# Add your GEMINI_API_KEY and Supabase keys (or leave DEMO_MODE=true for local seeded data)
uv sync
uv run uvicorn app.main:app --reload --port 8000
```

### 2. Frontend (React + Vite)
```bash
cd frontend
cp .env.example .env
npm install
npm run dev
```

Open **http://localhost:5173** for the Public Website + AI Chatbot, and **http://localhost:5173/crm** for the CRM Dashboard.

---

## Supabase Setup
Run the SQL migrations in your Supabase **SQL Editor** in order:
1. `supabase/migrations/001_initial_schema.sql`
2. `supabase/migrations/002_followups_and_settings.sql`
3. `supabase/migrations/003_security_and_booking_constraints.sql`
4. `supabase/migrations/004_customer_auth_and_constraints.sql`

### Authentication Routes
- **Customer-Facing**: `/` (Home + AI Chatbot), `/services`, `/about`, `/contact`, `/login`, `/signup`, `/forgot-password`, `/portal` (My Enquiries & Consultations)
- **CRM Staff (Invite-Only)**: `/crm/login`, `/crm` (Protected 7-page CRM Dashboard)

---

## Running Tests
```bash
cd backend
uv run pytest -v
```

---

## Production Deployment (Render + Vercel)

### 1. Backend on Render
1. Go to [Render Dashboard](https://dashboard.render.com/) → **New +** → **Web Service** (or **Blueprint**) and connect `jeevanreddy29/devlead-ai`.
2. Set Root Directory to `backend`, Build Command `pip install uv && uv sync --frozen`, Start Command `uv run uvicorn app.main:app --host 0.0.0.0 --port $PORT`.
3. Set environment variables: `SUPABASE_URL`, `SUPABASE_ANON_KEY`, `SUPABASE_SERVICE_ROLE_KEY`, `GEMINI_API_KEY`, `DEMO_MODE=false`, and `CORS_ORIGINS=https://devlead-ai.vercel.app` (plus optional `RESEND_API_KEY`).

### 2. Frontend on Vercel
1. Go to [Vercel Dashboard](https://vercel.com/new) and import `jeevanreddy29/devlead-ai`.
2. Set **Root Directory** to `frontend` (`frontend/vercel.json` handles React Router `/crm` rewrites).
3. Add `VITE_API_BASE_URL` (your Render URL), `VITE_SUPABASE_URL`, and `VITE_SUPABASE_ANON_KEY`, then deploy.
