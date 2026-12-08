-- DevLead AI - Initial Supabase PostgreSQL Schema
-- Stage 1: Core CRM, Chatbot, and Auth tables with RLS

-- Helper trigger function for updated_at timestamps
CREATE OR REPLACE FUNCTION public.set_updated_at()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = NOW();
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

-- 1. Staff Profiles (linked to Supabase Auth users)
CREATE TABLE IF NOT EXISTS public.staff_profiles (
    id UUID PRIMARY KEY REFERENCES auth.users(id) ON DELETE CASCADE,
    email TEXT UNIQUE NOT NULL,
    full_name TEXT NOT NULL,
    role TEXT NOT NULL DEFAULT 'sales' CHECK (role IN ('admin', 'sales', 'viewer')),
    is_active BOOLEAN NOT NULL DEFAULT TRUE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TRIGGER trg_staff_profiles_updated_at
    BEFORE UPDATE ON public.staff_profiles
    FOR EACH ROW EXECUTE FUNCTION public.set_updated_at();

-- 2. Customers (identified prospects/clients)
CREATE TABLE IF NOT EXISTS public.customers (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    full_name TEXT,
    email TEXT UNIQUE,
    phone TEXT,
    company_name TEXT,
    source TEXT NOT NULL DEFAULT 'web_chat',
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TRIGGER trg_customers_updated_at
    BEFORE UPDATE ON public.customers
    FOR EACH ROW EXECUTE FUNCTION public.set_updated_at();

-- 3. Visitors (anonymous website visitors)
CREATE TABLE IF NOT EXISTS public.visitors (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    visitor_token TEXT UNIQUE NOT NULL,
    linked_customer_id UUID REFERENCES public.customers(id) ON DELETE SET NULL,
    consent_given BOOLEAN NOT NULL DEFAULT FALSE,
    user_agent TEXT,
    first_seen_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    last_seen_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_visitors_token ON public.visitors(visitor_token);
CREATE INDEX IF NOT EXISTS idx_visitors_linked_customer ON public.visitors(linked_customer_id);

-- 4. Leads (project enquiries and qualification results)
CREATE TABLE IF NOT EXISTS public.leads (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    customer_id UUID REFERENCES public.customers(id) ON DELETE SET NULL,
    visitor_id UUID REFERENCES public.visitors(id) ON DELETE SET NULL,
    service_type TEXT NOT NULL DEFAULT 'unknown',
    budget_inr NUMERIC(14, 2),
    budget_text TEXT,
    timeline TEXT,
    requirements_json JSONB NOT NULL DEFAULT '{}'::jsonb,
    lead_score INTEGER NOT NULL DEFAULT 0 CHECK (lead_score >= 0 AND lead_score <= 100),
    temperature TEXT NOT NULL DEFAULT 'cold' CHECK (temperature IN ('hot', 'warm', 'cold')),
    score_reason TEXT,
    status TEXT NOT NULL DEFAULT 'new' CHECK (status IN ('new', 'qualifying', 'qualified', 'proposal_sent', 'won', 'lost')),
    assigned_staff_id UUID REFERENCES public.staff_profiles(id) ON DELETE SET NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_leads_customer ON public.leads(customer_id);
CREATE INDEX IF NOT EXISTS idx_leads_visitor ON public.leads(visitor_id);
CREATE INDEX IF NOT EXISTS idx_leads_temperature ON public.leads(temperature);
CREATE INDEX IF NOT EXISTS idx_leads_status ON public.leads(status);
CREATE INDEX IF NOT EXISTS idx_leads_created_at ON public.leads(created_at DESC);

CREATE TRIGGER trg_leads_updated_at
    BEFORE UPDATE ON public.leads
    FOR EACH ROW EXECUTE FUNCTION public.set_updated_at();

-- 5. Conversations (individual chatbot sessions)
CREATE TABLE IF NOT EXISTS public.conversations (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    visitor_id UUID REFERENCES public.visitors(id) ON DELETE SET NULL,
    customer_id UUID REFERENCES public.customers(id) ON DELETE SET NULL,
    lead_id UUID REFERENCES public.leads(id) ON DELETE SET NULL,
    channel TEXT NOT NULL DEFAULT 'web',
    status TEXT NOT NULL DEFAULT 'active' CHECK (status IN ('active', 'handed_off', 'closed')),
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_conversations_visitor ON public.conversations(visitor_id);
CREATE INDEX IF NOT EXISTS idx_conversations_customer ON public.conversations(customer_id);
CREATE INDEX IF NOT EXISTS idx_conversations_lead ON public.conversations(lead_id);

CREATE TRIGGER trg_conversations_updated_at
    BEFORE UPDATE ON public.conversations
    FOR EACH ROW EXECUTE FUNCTION public.set_updated_at();

-- 6. Messages (complete customer and AI chat history)
CREATE TABLE IF NOT EXISTS public.messages (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    conversation_id UUID NOT NULL REFERENCES public.conversations(id) ON DELETE CASCADE,
    sender_type TEXT NOT NULL CHECK (sender_type IN ('visitor', 'ai', 'staff', 'system')),
    content TEXT NOT NULL,
    metadata_json JSONB NOT NULL DEFAULT '{}'::jsonb,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_messages_conversation_created ON public.messages(conversation_id, created_at ASC);

-- 7. Appointments (consultation bookings)
CREATE TABLE IF NOT EXISTS public.appointments (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    lead_id UUID REFERENCES public.leads(id) ON DELETE SET NULL,
    customer_id UUID REFERENCES public.customers(id) ON DELETE SET NULL,
    assigned_staff_id UUID REFERENCES public.staff_profiles(id) ON DELETE SET NULL,
    scheduled_at TIMESTAMPTZ NOT NULL,
    duration_mins INTEGER NOT NULL DEFAULT 30 CHECK (duration_mins > 0),
    meeting_link TEXT,
    status TEXT NOT NULL DEFAULT 'scheduled' CHECK (status IN ('scheduled', 'completed', 'cancelled', 'no_show')),
    notes TEXT,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_appointments_scheduled_at ON public.appointments(scheduled_at ASC);
CREATE INDEX IF NOT EXISTS idx_appointments_lead ON public.appointments(lead_id);

CREATE TRIGGER trg_appointments_updated_at
    BEFORE UPDATE ON public.appointments
    FOR EACH ROW EXECUTE FUNCTION public.set_updated_at();

-- 8. Activities (CRM audit & timeline history)
CREATE TABLE IF NOT EXISTS public.activities (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    lead_id UUID REFERENCES public.leads(id) ON DELETE CASCADE,
    customer_id UUID REFERENCES public.customers(id) ON DELETE SET NULL,
    actor_type TEXT NOT NULL CHECK (actor_type IN ('ai', 'staff', 'visitor', 'system')),
    actor_id UUID,
    action TEXT NOT NULL,
    details_json JSONB NOT NULL DEFAULT '{}'::jsonb,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_activities_lead_created ON public.activities(lead_id, created_at DESC);

-- ============================================================================
-- Row Level Security (RLS)
-- FastAPI uses the service_role key (bypasses RLS) for trusted orchestration.
-- Authenticated CRM staff can read/manage records via Supabase Auth JWTs.
-- ============================================================================

ALTER TABLE public.staff_profiles ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.customers ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.visitors ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.leads ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.conversations ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.messages ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.appointments ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.activities ENABLE ROW LEVEL SECURITY;

-- Helper function to check active staff membership
CREATE OR REPLACE FUNCTION public.is_active_staff()
RETURNS BOOLEAN AS $$
BEGIN
    RETURN EXISTS (
        SELECT 1
        FROM public.staff_profiles
        WHERE id = auth.uid() AND is_active = TRUE
    );
END;
$$ LANGUAGE plpgsql SECURITY DEFINER;

-- Staff profiles: staff can read their own profile; admins can read all
CREATE POLICY "Staff can read own profile"
    ON public.staff_profiles FOR SELECT
    USING (auth.uid() = id OR public.is_active_staff());

-- CRM tables: active staff have full access
CREATE POLICY "Active staff manage customers"
    ON public.customers FOR ALL
    USING (public.is_active_staff())
    WITH CHECK (public.is_active_staff());

CREATE POLICY "Active staff manage visitors"
    ON public.visitors FOR ALL
    USING (public.is_active_staff())
    WITH CHECK (public.is_active_staff());

CREATE POLICY "Active staff manage leads"
    ON public.leads FOR ALL
    USING (public.is_active_staff())
    WITH CHECK (public.is_active_staff());

CREATE POLICY "Active staff manage conversations"
    ON public.conversations FOR ALL
    USING (public.is_active_staff())
    WITH CHECK (public.is_active_staff());

CREATE POLICY "Active staff manage messages"
    ON public.messages FOR ALL
    USING (public.is_active_staff())
    WITH CHECK (public.is_active_staff());

CREATE POLICY "Active staff manage appointments"
    ON public.appointments FOR ALL
    USING (public.is_active_staff())
    WITH CHECK (public.is_active_staff());

CREATE POLICY "Active staff manage activities"
    ON public.activities FOR ALL
    USING (public.is_active_staff())
    WITH CHECK (public.is_active_staff());
