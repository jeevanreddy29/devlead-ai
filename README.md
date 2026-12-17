# DevLead AI — Virtual Sales Assistant & CRM

**Live App**: [https://devlead-ai.vercel.app](https://devlead-ai.vercel.app/)  
**Customer Portal**: [https://devlead-ai.vercel.app/portal](https://devlead-ai.vercel.app/portal)  
**CRM Dashboard**: [https://devlead-ai.vercel.app/crm](https://devlead-ai.vercel.app/crm)

**DevLead AI** is a full-stack, AI-powered virtual sales assistant and CRM built for software development companies. It engages website visitors, extracts structured project requirements (Websites, E-commerce, Android/iOS Apps, SaaS, AI/ML, Custom Software), scores leads transparently as **Hot / Warm / Cold**, restores returning customer conversations, prevents appointment double-booking, and manages the entire sales workflow in a 7-page role-protected CRM dashboard.

---

## Architecture

```mermaid
flowchart LR
    V["Website Visitor / Customer"] --> W["React + Vite Frontend (Vercel)"]
    S["CRM Staff"] --> D["7-Page CRM Dashboard (Vercel)"]
    W -->|"/api/* Same-Origin Proxy"| API["FastAPI Backend (Render)"]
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
- **Persistent Sales Workflow**: Tracks leads through `lead_created` → `lead_qualified` → `followup_drafted` → `followup_approved` → `consultation_scheduled` → `proposal_generated` → `deal_won` / `deal_lost`.
- **Returning Customer Continuity**: Restores active conversation history on page reload (`GET /api/v1/chat/visitor/{visitor_token}/active`), verifies conversation ownership, and safely links returning visitors to authenticated customer accounts.
- **Appointment Conflict Prevention**: Enforces time-range overlap checks in FastAPI backed by a PostgreSQL `btree_gist` exclusion constraint (`004_customer_auth_and_constraints.sql`).
- **Dual-Account Auth, Security & RBAC**: Separate Customer accounts (`/signup`, `/login`, `/portal`) and invite-only CRM Staff accounts (`/crm/login`, `/crm`) using Supabase Auth (ECC P-256 JWKS + Legacy HS256), Row-Level Security (RLS), role guards (`admin`, `sales`, `viewer`), automatic `demo_mode` disable in production, explicit visitor consent, and sliding-window rate limiting.
- **Advanced CRM & Customer Portal**: Lead assignment, internal staff notes (`lead_notes`), activity timeline, CSV export, AI-generated proposal drafts, Resend email follow-ups (`sent` / `dry_run` / `failed`), Admin Staff Management, and customer self-service (profile edit, password change, conversation viewer, appointment cancellation, account deletion).

---

## Tech Stack
- **Frontend**: React 19, TypeScript, Vite, Tailwind CSS, Lucide Icons (deployed on **Vercel** with same-origin `/api/*` rewrite proxy in `frontend/vercel.json`)
- **Backend**: FastAPI, Pydantic v2, `uv`, PyJWT, `google-genai` (deployed on **Render**)
- **Database & Auth**: Supabase PostgreSQL (with RLS) + Supabase Auth
- **Email**: Resend (`RESEND_API_KEY`)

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

Open **http://localhost:5173** for the Public Website + AI Chatbot, and **http://localhost:5173/crm/login** for the CRM Dashboard.

---

## Supabase Setup
Run the SQL migrations in your Supabase **SQL Editor** in order:
1. `supabase/migrations/001_initial_schema.sql`
2. `supabase/migrations/002_followups_and_settings.sql`
3. `supabase/migrations/003_security_and_booking_constraints.sql`
4. `supabase/migrations/004_customer_auth_and_constraints.sql`
5. `supabase/migrations/005_phase1_to_3_security_and_crm.sql`

### Application Routes
- **Public & Customer**: `/` (Home + AI Chatbot), `/services`, `/about`, `/contact`, `/privacy`, `/terms`, `/login`, `/signup`, `/forgot-password`, `/reset-password`, `/portal` (Customer Portal)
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
3. Set environment variables: `APP_ENV=production`, `DEMO_MODE=false`, `SUPABASE_URL`, `SUPABASE_ANON_KEY`, `SUPABASE_SERVICE_ROLE_KEY`, `GEMINI_API_KEY`, `CORS_ORIGINS=https://devlead-ai.vercel.app` (plus optional `RESEND_API_KEY` & `EMAIL_FROM`).

### 2. Frontend on Vercel
1. Go to [Vercel Dashboard](https://vercel.com/new) and import `jeevanreddy29/devlead-ai`.
2. Set **Root Directory** to `frontend` (`frontend/vercel.json` handles both `/api/*` proxying to Render and React Router SPA rewrites).
3. Add `VITE_API_BASE_URL` (your Render URL), `VITE_SUPABASE_URL`, and `VITE_SUPABASE_ANON_KEY`, then deploy.
