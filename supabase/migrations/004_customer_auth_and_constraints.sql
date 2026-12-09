-- DevLead AI - Migration 004: Customer Auth, Overlap Exclusion Constraint, and Dry-Run Follow-up Status

-- 1. Link customers to Supabase Auth (nullable for anonymous chat prospects)
ALTER TABLE public.customers
    ADD COLUMN IF NOT EXISTS auth_user_id UUID UNIQUE REFERENCES auth.users(id) ON DELETE SET NULL;

CREATE INDEX IF NOT EXISTS idx_customers_auth_user
    ON public.customers(auth_user_id);

-- Customers can read their own profile and linked records via Supabase Auth
CREATE POLICY "Customers can read own profile"
    ON public.customers FOR SELECT
    USING (auth.uid() = auth_user_id);

CREATE POLICY "Customers can read own leads"
    ON public.leads FOR SELECT
    USING (
        EXISTS (
            SELECT 1 FROM public.customers c
            WHERE c.id = leads.customer_id AND c.auth_user_id = auth.uid()
        )
    );

CREATE POLICY "Customers can read own appointments"
    ON public.appointments FOR SELECT
    USING (
        EXISTS (
            SELECT 1 FROM public.customers c
            WHERE c.id = appointments.customer_id AND c.auth_user_id = auth.uid()
        )
    );

-- 2. Database-level time-range overlap exclusion constraint on scheduled appointments
CREATE EXTENSION IF NOT EXISTS btree_gist;

ALTER TABLE public.appointments
    DROP CONSTRAINT IF EXISTS excl_appointments_no_overlap;

ALTER TABLE public.appointments
    ADD CONSTRAINT excl_appointments_no_overlap
    EXCLUDE USING gist (
        tsrange(
            scheduled_at AT TIME ZONE 'UTC',
            (scheduled_at AT TIME ZONE 'UTC') + (duration_mins * interval '1 minute'),
            '[)'
        ) WITH &&
    )
    WHERE (status = 'scheduled');

-- 3. Allow 'dry_run' and 'failed' statuses on follow_ups
ALTER TABLE public.follow_ups
    DROP CONSTRAINT IF EXISTS follow_ups_status_check;

ALTER TABLE public.follow_ups
    ADD CONSTRAINT follow_ups_status_check
    CHECK (status IN ('draft', 'scheduled', 'sent', 'dry_run', 'failed', 'cancelled'));
