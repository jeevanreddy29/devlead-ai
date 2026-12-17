import { useEffect, useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { Eye, EyeOff, ShieldCheck } from "lucide-react";
import { Navbar } from "../components/Navbar";
import { Footer } from "../components/Footer";
import { useAuth } from "../contexts/AuthContext";
import { supabase } from "../lib/supabase";

type Mode = "login" | "forgot" | "set_new";

export function CrmLoginPage() {
  const navigate = useNavigate();
  const { refreshStaffProfile } = useAuth();
  const [mode, setMode] = useState<Mode>(() =>
    window.location.hash.includes("type=recovery") ? "set_new" : "login"
  );
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [newPassword, setNewPassword] = useState("");
  const [showPassword, setShowPassword] = useState(false);
  const [message, setMessage] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);

  useEffect(() => {
    if (!supabase) return;
    const {
      data: { subscription },
    } = supabase.auth.onAuthStateChange((event) => {
      if (event === "PASSWORD_RECOVERY") {
        setMode("set_new");
      }
    });
    return () => subscription.unsubscribe();
  }, []);

  async function handleLogin(e: React.FormEvent) {
    e.preventDefault();
    if (!supabase) {
      await refreshStaffProfile();
      navigate("/crm");
      return;
    }
    setError(null);
    setLoading(true);
    const { data, error: signInErr } = await supabase.auth.signInWithPassword({
      email,
      password,
    });
    if (signInErr) {
      setError(signInErr.message);
      setLoading(false);
      return;
    }
    const { profile: staff, error: verifyErr } = await refreshStaffProfile(
      data.session?.access_token
    );
    setLoading(false);
    if (!staff) {
      if (verifyErr && verifyErr.toLowerCase().includes("failed to fetch")) {
        setError(
          `Cannot reach backend API (${import.meta.env.VITE_API_BASE_URL || "http://localhost:8000"}). Please wait 30s if Render is waking up and try again.`
        );
      } else {
        setError(verifyErr || "This account is not registered as CRM staff. Contact an administrator.");
      }
      await supabase.auth.signOut();
      return;
    }
    navigate("/crm");
  }

  async function handleSendReset(e: React.FormEvent) {
    e.preventDefault();
    if (!supabase) return;
    setError(null);
    setMessage(null);
    setLoading(true);
    const { error: err } = await supabase.auth.resetPasswordForEmail(email, {
      redirectTo: `${window.location.origin}/crm/login`,
    });
    setLoading(false);
    if (err) {
      setError(err.message);
      return;
    }
    setMessage("Password reset link sent! Open the link in your email to set your new CRM password.");
  }

  async function handleUpdatePassword(e: React.FormEvent) {
    e.preventDefault();
    if (!supabase) return;
    setError(null);
    setLoading(true);
    const { error: err } = await supabase.auth.updateUser({ password: newPassword });
    if (err) {
      setLoading(false);
      setError(err.message);
      return;
    }
    const { profile: staff } = await refreshStaffProfile();
    setLoading(false);
    if (!staff) {
      setError("Password updated, but this email is not registered in staff_profiles.");
      return;
    }
    navigate("/crm");
  }

  return (
    <div className="flex min-h-screen flex-col bg-slate-950 text-slate-100">
      <Navbar />
      <main className="flex flex-1 items-center justify-center px-4 py-12">
        <form
          onSubmit={
            mode === "login"
              ? handleLogin
              : mode === "forgot"
              ? handleSendReset
              : handleUpdatePassword
          }
          className="w-full max-w-md space-y-5 rounded-2xl border border-slate-800 bg-slate-900/80 p-8 shadow-xl"
        >
          <div className="flex items-center gap-3">
            <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-indigo-600 text-white">
              <ShieldCheck className="h-5 w-5" />
            </div>
            <div>
              <h1 className="text-xl font-bold text-white">
                {mode === "login"
                  ? "CRM Staff Sign In"
                  : mode === "forgot"
                  ? "Reset Staff Password"
                  : "Set New Staff Password"}
              </h1>
              <p className="text-xs text-slate-400">
                Invite-only access for Admin, Sales & Viewer staff
              </p>
            </div>
          </div>

          {error && (
            <div className="rounded-xl border border-rose-500/40 bg-rose-500/10 px-3.5 py-2.5 text-xs text-rose-300">
              {error}
            </div>
          )}
          {message && (
            <div className="rounded-xl border border-emerald-500/40 bg-emerald-500/10 px-3.5 py-2.5 text-xs text-emerald-300">
              {message}
            </div>
          )}

          {mode !== "set_new" && (
            <div>
              <label className="text-xs font-medium text-slate-300">Staff Email</label>
              <input
                type="email"
                required
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                className="mt-1.5 w-full rounded-xl border border-slate-800 bg-slate-950 px-3.5 py-2.5 text-sm text-white"
              />
            </div>
          )}

          {mode === "login" && (
            <div>
              <div className="flex items-center justify-between">
                <label className="text-xs font-medium text-slate-300">Password</label>
                <button
                  type="button"
                  onClick={() => {
                    setError(null);
                    setMessage(null);
                    setMode("forgot");
                  }}
                  className="text-xs text-indigo-400 hover:underline"
                >
                  Forgot password?
                </button>
              </div>
              <div className="relative mt-1.5">
                <input
                  type={showPassword ? "text" : "password"}
                  required
                  value={password}
                  onChange={(e) => setPassword(e.target.value)}
                  className="w-full rounded-xl border border-slate-800 bg-slate-950 py-2.5 pl-3.5 pr-10 text-sm text-white"
                />
                <button
                  type="button"
                  onClick={() => setShowPassword((v) => !v)}
                  aria-label={showPassword ? "Hide password" : "Show password"}
                  className="absolute right-3 top-2.5 text-slate-400 hover:text-white"
                >
                  {showPassword ? <EyeOff className="h-4 w-4" /> : <Eye className="h-4 w-4" />}
                </button>
              </div>
            </div>
          )}

          {mode === "set_new" && (
            <div>
              <label className="text-xs font-medium text-slate-300">
                New Password (min 6 chars)
              </label>
              <div className="relative mt-1.5">
                <input
                  type={showPassword ? "text" : "password"}
                  required
                  minLength={6}
                  value={newPassword}
                  onChange={(e) => setNewPassword(e.target.value)}
                  className="w-full rounded-xl border border-slate-800 bg-slate-950 py-2.5 pl-3.5 pr-10 text-sm text-white"
                />
                <button
                  type="button"
                  onClick={() => setShowPassword((v) => !v)}
                  aria-label={showPassword ? "Hide password" : "Show password"}
                  className="absolute right-3 top-2.5 text-slate-400 hover:text-white"
                >
                  {showPassword ? <EyeOff className="h-4 w-4" /> : <Eye className="h-4 w-4" />}
                </button>
              </div>
            </div>
          )}

          <button
            type="submit"
            disabled={loading}
            className="w-full rounded-xl bg-indigo-600 py-2.5 text-sm font-medium text-white hover:bg-indigo-500 disabled:opacity-50"
          >
            {loading
              ? "Please wait..."
              : mode === "login"
              ? "Sign In to CRM"
              : mode === "forgot"
              ? "Send Reset Link"
              : "Save Password & Open CRM"}
          </button>

          {mode === "forgot" && (
            <button
              type="button"
              onClick={() => {
                setError(null);
                setMessage(null);
                setMode("login");
              }}
              className="block w-full text-center text-xs text-indigo-400 hover:underline"
            >
              ← Back to Staff Sign In
            </button>
          )}

          <p className="border-t border-slate-800 pt-4 text-center text-xs text-slate-400">
            Looking for your project enquiries?{" "}
            <Link to="/login" className="text-indigo-400 hover:underline">
              Customer Login
            </Link>
          </p>
        </form>
      </main>
      <Footer />
    </div>
  );
}
