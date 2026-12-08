-- DevLead AI - Stage 5 & 6 Tables: Follow-ups and Company Settings

CREATE TABLE IF NOT EXISTS public.follow_ups (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    lead_id UUID NOT NULL REFERENCES public.leads(id) ON DELETE CASCADE,
    customer_id UUID REFERENCES public.customers(id) ON DELETE SET NULL,
    channel TEXT NOT NULL DEFAULT 'email' CHECK (channel IN ('email', 'whatsapp', 'chat')),
    subject TEXT,
    message_body TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'draft' CHECK (status IN ('draft', 'scheduled', 'sent', 'cancelled')),
    scheduled_for TIMESTAMPTZ,
    sent_at TIMESTAMPTZ,
    created_by UUID REFERENCES public.staff_profiles(id) ON DELETE SET NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_follow_ups_lead ON public.follow_ups(lead_id);
CREATE INDEX IF NOT EXISTS idx_follow_ups_status ON public.follow_ups(status);

CREATE TRIGGER trg_follow_ups_updated_at
    BEFORE UPDATE ON public.follow_ups
    FOR EACH ROW EXECUTE FUNCTION public.set_updated_at();

CREATE TABLE IF NOT EXISTS public.company_settings (
    id TEXT PRIMARY KEY DEFAULT 'default',
    company_name TEXT NOT NULL DEFAULT 'DevLead Studio',
    tagline TEXT NOT NULL DEFAULT 'Custom Web, Mobile & AI Engineering',
    working_hours_start TEXT NOT NULL DEFAULT '10:00',
    working_hours_end TEXT NOT NULL DEFAULT '18:00',
    slot_duration_mins INTEGER NOT NULL DEFAULT 30,
    hot_score_threshold INTEGER NOT NULL DEFAULT 70,
    warm_score_threshold INTEGER NOT NULL DEFAULT 40,
    auto_send_followups BOOLEAN NOT NULL DEFAULT FALSE,
    services_config JSONB NOT NULL DEFAULT '[]'::jsonb,
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

ALTER TABLE public.follow_ups ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.company_settings ENABLE ROW LEVEL SECURITY;

CREATE POLICY "Active staff manage follow_ups"
    ON public.follow_ups FOR ALL
    USING (public.is_active_staff())
    WITH CHECK (public.is_active_staff());

CREATE POLICY "Active staff manage company_settings"
    ON public.company_settings FOR ALL
    USING (public.is_active_staff())
    WITH CHECK (public.is_active_staff());
