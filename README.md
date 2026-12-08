# DevLead AI — Virtual Sales Assistant & CRM

**DevLead AI** is an AI-powered virtual sales assistant and CRM built for software development agencies. It engages website visitors, understands project requirements (Websites, E-commerce, Android/iOS Apps, SaaS, AI/ML, Custom Software), qualifies leads as **Hot / Warm / Cold**, books consultations, and syncs everything into a 7-page CRM dashboard.

---

## Architecture

```mermaid
flowchart LR
    V["Website Visitor"] --> W["React + Vite Chat Widget"]
    S["CRM Staff"] --> D["React + Vite 7-Page CRM"]
    W --> API["FastAPI Backend"]
    D -->|Supabase Auth JWT| API
    API --> AI["Gemini 2.5 Flash + RAG + Pydantic"]
    API --> DB["Supabase PostgreSQL + RLS"]
```

### Tech Stack
- **Frontend**: React 19, TypeScript, Vite, Tailwind CSS, Lucide Icons
- **Backend**: FastAPI, Pydantic v2, `uv`, PyJWT
- **AI Engine**: Google Gemini (`google-genai`) with Structured Outputs, Service Knowledge RAG (`services.json`), and Transparent Lead Scoring
- **Database & Auth**: Supabase PostgreSQL (8+ tables with Row-Level Security) + Supabase Auth

---

## Quick Start (Local Development)

### 1. Backend (FastAPI + uv)
```bash
cd backend
cp .env.example .env
# Add your free GEMINI_API_KEY (from Google AI Studio) and Supabase keys
# Or leave DEMO_MODE=true to test locally with seeded in-memory data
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

---

## Running Tests
```bash
cd backend
uv run pytest -v
```
