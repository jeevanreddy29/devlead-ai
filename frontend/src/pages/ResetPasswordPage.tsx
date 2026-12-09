import { useEffect, useState } from "react";
import { Link, useNavigate, useSearchParams } from "react-router-dom";
import { CheckCircle2, KeyRound } from "lucide-react";
import { Navbar } from "../components/Navbar";
import { Footer } from "../components/Footer";
import { useAuth } from "../contexts/AuthContext";
import { supabase } from "../lib/supabase";

export function ResetPasswordPage() {
  const navigate = useNavigate();
  const [searchParams] = useSearchParams();
  const { refreshStaffProfile } = useAuth();
  const isCrmParam = searchParams.get("next") === "crm";
  const [targetRoute, setTargetRoute] = useState(isCrmParam ? "/crm" : "/login");
  const [password, setPassword] = useState("");
  const [confirmPassword, setConfirmPassword] = useState("");
  const [ready, setReady] = useState(false);
  const [done, setDone] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);

  useEffect(() => {
    if (!supabase) return;
    // Supabase automatically exchanges the recovery hash/code into a session
    supabase.auth.getSession().then(({ data: { session } }) => {
      if (session) setReady(true);
    });
    const {
      data: { subscription },
    } = supabase.auth.onAuthStateChange((event, session) => {
      if (event === "PASSWORD_RECOVERY" || session) {
        setReady(true);
      }
    });
    return () => subscription.unsubscribe();
  }, []);

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    if (!supabase) return;
    if (password.length < 6) {
      setError("Password must be at least 6 characters.");
      return;
    }
    if (password !== confirmPassword) {
      setError("Passwords do not match.");
      return;
    }
    setError(null);
    setLoading(true);
    const { error: updateErr } = await supabase.auth.updateUser({ password });
    setLoading(false);
    if (updateErr) {
      setError(updateErr.message);
      return;
    }
    const staff = await refreshStaffProfile();
    const dest = isCrmParam || staff ? "/crm" : "/login";
    setTargetRoute(dest);
    setDone(true);
    setTimeout(() => navigate(dest), 1500);
  }

  return (
    <div className="flex min-h-screen flex-col bg-slate-950 text-slate-100">
      <Navbar />
      <main className="flex flex-1 items-center justify-center px-4 py-12">
        {done ? (
          <div className="w-full max-w-md space-y-4 rounded-2xl border border-emerald-500/30 bg-slate-900/80 p-8 text-center">
            <CheckCircle2 className="mx-auto h-10 w-10 text-emerald-400" />
            <h1 className="text-xl font-bold text-white">Password Updated</h1>
            <p className="text-sm text-slate-300">
              Your password has been reset. Redirecting to{" "}
              {targetRoute === "/crm" ? "CRM Dashboard" : "Login"}...
            </p>
            <Link
              to={targetRoute}
              className="inline-block rounded-xl bg-indigo-600 px-5 py-2.5 text-sm font-medium text-white"
            >
              {targetRoute === "/crm" ? "Go to CRM Dashboard" : "Go to Login"}
            </Link>
          </div>
        ) : (
          <form
            onSubmit={handleSubmit}
            className="w-full max-w-md space-y-5 rounded-2xl border border-slate-800 bg-slate-900/80 p-8"
          >
            <div className="flex items-center gap-3">
              <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-indigo-600 text-white">
                <KeyRound className="h-5 w-5" />
              </div>
              <div>
                <h1 className="text-xl font-bold text-white">Set New Password</h1>
                <p className="text-xs text-slate-400">
                  Enter a new password for your DevLead AI account
                </p>
              </div>
            </div>

            {!ready && (
              <div className="rounded-xl border border-amber-500/30 bg-amber-500/10 px-3 py-2 text-xs text-amber-300">
                Verifying your recovery link... If this persists, request a fresh link on Forgot Password.
              </div>
            )}

            {error && (
              <div className="rounded-xl border border-rose-500/40 bg-rose-500/10 px-3 py-2 text-xs text-rose-300">
                {error}
              </div>
            )}

            <div>
              <label className="text-xs font-medium text-slate-300">New Password</label>
              <input
                type="password"
                required
                minLength={6}
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                className="mt-1.5 w-full rounded-xl border border-slate-800 bg-slate-950 px-3.5 py-2.5 text-sm text-white"
              />
            </div>

            <div>
              <label className="text-xs font-medium text-slate-300">Confirm Password</label>
              <input
                type="password"
                required
                minLength={6}
                value={confirmPassword}
                onChange={(e) => setConfirmPassword(e.target.value)}
                className="mt-1.5 w-full rounded-xl border border-slate-800 bg-slate-950 px-3.5 py-2.5 text-sm text-white"
              />
            </div>

            <button
              type="submit"
              disabled={loading}
              className="w-full rounded-xl bg-indigo-600 py-2.5 text-sm font-medium text-white hover:bg-indigo-500 disabled:opacity-50"
            >
              {loading ? "Updating password..." : "Update Password"}
            </button>
          </form>
        )}
      </main>
      <Footer />
    </div>
  );
}
