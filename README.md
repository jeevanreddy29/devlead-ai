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

---

## Production Deployment (Render + Vercel)

### 1. Backend on Render
1. Go to [Render Dashboard](https://dashboard.render.com/) → **New +** → **Blueprint** (or **Web Service**) and connect `jeevanreddy29/devlead-ai`.
2. Render automatically detects [`render.yaml`](./render.yaml) (`rootDir: backend`, `uv sync --frozen`, `uv run uvicorn app.main:app --host 0.0.0.0 --port $PORT`).
3. Set the secret environment variables in Render:
   - `SUPABASE_URL`
   - `SUPABASE_ANON_KEY`
   - `SUPABASE_SERVICE_ROLE_KEY`
   - `GEMINI_API_KEY`
   - `CORS_ORIGINS` (set to your Vercel URL, e.g. `https://devlead-ai.vercel.app`)

### 2. Frontend on Vercel
1. Go to [Vercel Dashboard](https://vercel.com/new) and import `jeevanreddy29/devlead-ai`.
2. Set **Root Directory** to `frontend` (`frontend/vercel.json` handles React Router `/crm` rewrites).
3. Add environment variables in Vercel:
   - `VITE_API_BASE_URL` (your Render URL, e.g. `https://devlead-ai-api.onrender.com`)
   - `VITE_SUPABASE_URL`
   - `VITE_SUPABASE_ANON_KEY`
4. Deploy!

