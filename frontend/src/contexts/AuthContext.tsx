import { createContext, useCallback, useContext, useEffect, useState } from "react";
import type { Session, User } from "@supabase/supabase-js";
import { supabase } from "../lib/supabase";
import { apiFetch } from "../lib/api";

export interface StaffProfile {
  id: string;
  email: string;
  full_name: string;
  role: "admin" | "sales" | "viewer";
}

export interface StaffVerifyResult {
  profile: StaffProfile | null;
  error: string | null;
}

interface AuthContextValue {
  user: User | null;
  session: Session | null;
  staffProfile: StaffProfile | null;
  staffError: string | null;
  loading: boolean;
  refreshStaffProfile: (overrideToken?: string) => Promise<StaffVerifyResult>;
  signOut: () => Promise<void>;
}

const AuthContext = createContext<AuthContextValue>({
  user: null,
  session: null,
  staffProfile: null,
  staffError: null,
  loading: true,
  refreshStaffProfile: async () => ({ profile: null, error: null }),
  signOut: async () => {},
});

export function AuthProvider({ children }: { children: React.ReactNode }) {
  const [user, setUser] = useState<User | null>(null);
  const [session, setSession] = useState<Session | null>(null);
  const [staffProfile, setStaffProfile] = useState<StaffProfile | null>(null);
  const [staffError, setStaffError] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);

  const refreshStaffProfile = useCallback(
    async (overrideToken?: string): Promise<StaffVerifyResult> => {
      try {
        const headers: Record<string, string> = {};
        if (overrideToken) {
          headers["Authorization"] = `Bearer ${overrideToken}`;
        }
        const profile = await apiFetch<StaffProfile>("/api/v1/staff/me", { headers });
        setStaffProfile(profile);
        setStaffError(null);
        return { profile, error: null };
      } catch (err) {
        setStaffProfile(null);
        const msg = err instanceof Error ? err.message : "Failed to verify staff profile";
        setStaffError(msg);
        return { profile: null, error: msg };
      }
    },
    []
  );

  useEffect(() => {
    let mounted = true;

    async function init() {
      if (supabase) {
        const {
          data: { session: currentSession },
        } = await supabase.auth.getSession();
        if (!mounted) return;
        setSession(currentSession);
        setUser(currentSession?.user ?? null);
        if (currentSession?.access_token) {
          await refreshStaffProfile();
        }
      } else {
        // Local demo mode without Supabase configured
        await refreshStaffProfile();
      }
      if (mounted) setLoading(false);
    }

    init();

    if (!supabase) return () => { mounted = false; };

    const {
      data: { subscription },
    } = supabase.auth.onAuthStateChange(async (_event, newSession) => {
      setSession(newSession);
      setUser(newSession?.user ?? null);
      if (newSession?.access_token) {
        await refreshStaffProfile();
      } else {
        setStaffProfile(null);
      }
      setLoading(false);
    });

    return () => {
      mounted = false;
      subscription.unsubscribe();
    };
  }, [refreshStaffProfile]);

  async function signOut() {
    if (supabase) {
      await supabase.auth.signOut();
    }
    setUser(null);
    setSession(null);
    setStaffProfile(null);
  }

  return (
    <AuthContext.Provider
      value={{ user, session, staffProfile, staffError, loading, refreshStaffProfile, signOut }}
    >
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth() {
  return useContext(AuthContext);
}
