-- DevLead AI - Migration 003: Security, Admin RLS, and Booking Conflict Prevention

-- 1. Helper to check if current user is an active admin
CREATE OR REPLACE FUNCTION public.is_admin_staff()
RETURNS BOOLEAN AS $$
BEGIN
    RETURN EXISTS (
        SELECT 1
        FROM public.staff_profiles
        WHERE id = auth.uid() AND is_active = TRUE AND role = 'admin'
    );
END;
$$ LANGUAGE plpgsql SECURITY DEFINER;

-- 2. Tighten staff_profiles SELECT policy: own profile or admin only
DROP POLICY IF EXISTS "Staff can read own profile" ON public.staff_profiles;
CREATE POLICY "Staff read own profile or admin reads all"
    ON public.staff_profiles FOR SELECT
    USING (auth.uid() = id OR public.is_admin_staff());

-- 3. Prevent double-booking the exact same scheduled slot at the DB level
CREATE UNIQUE INDEX IF NOT EXISTS idx_appointments_unique_scheduled_slot
    ON public.appointments (scheduled_at)
    WHERE status = 'scheduled';

-- 4. Track explicit consent timestamp on visitors
ALTER TABLE public.visitors
    ADD COLUMN IF NOT EXISTS consent_at TIMESTAMPTZ;
