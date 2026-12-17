-- DevLead AI - Migration 005: Phase 1-4 Security RLS, Lead Notes, Workflow Stages, and AI Usage Logs

-- 1. Persistent Sales Workflow Stage on leads
ALTER TABLE public.leads
    ADD COLUMN IF NOT EXISTS workflow_stage TEXT NOT NULL DEFAULT 'lead_created'
    CHECK (workflow_stage IN (
        'lead_created',
        'lead_qualified',
        'followup_drafted',
        'followup_approved',
        'consultation_scheduled',
        'proposal_generated',
        'deal_won',
        'deal_lost'
    ));

-- 2. Complete Customer RLS Policies for conversations and messages
DROP POLICY IF EXISTS "Customers can read own conversations" ON public.conversations;
CREATE POLICY "Customers can read own conversations"
    ON public.conversations FOR SELECT
    USING (
        EXISTS (
            SELECT 1 FROM public.customers c
            WHERE c.id = conversations.customer_id AND c.auth_user_id = auth.uid()
        )
    );

DROP POLICY IF EXISTS "Customers can read own messages" ON public.messages;
CREATE POLICY "Customers can read own messages"
    ON public.messages FOR SELECT
    USING (
        EXISTS (
            SELECT 1
            FROM public.conversations conv
            JOIN public.customers c ON c.id = conv.customer_id
            WHERE conv.id = messages.conversation_id AND c.auth_user_id = auth.uid()
        )
    );

-- 3. Internal Lead Notes & Comments (CRM Staff only)
CREATE TABLE IF NOT EXISTS public.lead_notes (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    lead_id UUID NOT NULL REFERENCES public.leads(id) ON DELETE CASCADE,
    staff_id UUID REFERENCES public.staff_profiles(id) ON DELETE SET NULL,
    author_name TEXT NOT NULL,
    content TEXT NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_lead_notes_lead_created ON public.lead_notes(lead_id, created_at DESC);

ALTER TABLE public.lead_notes ENABLE ROW LEVEL SECURITY;

CREATE POLICY "Active staff manage lead_notes"
    ON public.lead_notes FOR ALL
    USING (public.is_active_staff())
    WITH CHECK (public.is_active_staff());

-- 4. AI Orchestrator Usage & Cost Tracking Logs
CREATE TABLE IF NOT EXISTS public.ai_usage_logs (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    lead_id UUID REFERENCES public.leads(id) ON DELETE SET NULL,
    stage TEXT NOT NULL,
    model TEXT NOT NULL,
    latency_ms INTEGER NOT NULL DEFAULT 0,
    estimated_tokens INTEGER NOT NULL DEFAULT 0,
    status TEXT NOT NULL DEFAULT 'ok',
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

ALTER TABLE public.ai_usage_logs ENABLE ROW LEVEL SECURITY;

CREATE POLICY "Active staff read ai_usage_logs"
    ON public.ai_usage_logs FOR SELECT
    USING (public.is_active_staff());
