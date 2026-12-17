import { useCallback, useEffect, useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import {
  Calendar,
  KeyRound,
  LogOut,
  MessageSquare,
  Save,
  Sparkles,
  Trash2,
  User,
} from "lucide-react";
import { Navbar } from "../components/Navbar";
import { Footer } from "../components/Footer";
import { useAuth } from "../contexts/AuthContext";
import { apiFetch } from "../lib/api";
import { supabase } from "../lib/supabase";
import type { Appointment, ChatMessage, Customer, Lead } from "../types/crm";

interface PortalData {
  profile: Customer | null;
  leads: Lead[];
  conversations: Array<{ id: string; status: string; updated_at: string }>;
  appointments: Appointment[];
}

export function CustomerPortalPage() {
  const { signOut } = useAuth();
  const navigate = useNavigate();
  const [data, setData] = useState<PortalData | null>(null);
  const [loading, setLoading] = useState(true);

  const [fullName, setFullName] = useState("");
  const [phone, setPhone] = useState("");
  const [companyName, setCompanyName] = useState("");
  const [profileSaved, setProfileSaved] = useState(false);

  const [newPassword, setNewPassword] = useState("");
  const [pwMsg, setPwMsg] = useState<string | null>(null);

  const [activeConvId, setActiveConvId] = useState<string | null>(null);
  const [convMessages, setConvMessages] = useState<ChatMessage[]>([]);

  const loadPortal = useCallback(async () => {
    setLoading(true);
    try {
      const res = await apiFetch<PortalData>("/api/v1/customers/me");
      setData(res);
      setFullName(res.profile?.full_name ?? "");
      setPhone(res.profile?.phone ?? "");
      setCompanyName(res.profile?.company_name ?? "");
    } catch {
      setData(null);
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    loadPortal();
  }, [loadPortal]);

  async function handleSaveProfile(e: React.FormEvent) {
    e.preventDefault();
    await apiFetch("/api/v1/customers/me", {
      method: "PATCH",
      body: JSON.stringify({
        full_name: fullName,
        phone: phone || null,
        company_name: companyName || null,
      }),
    });
    setProfileSaved(true);
    setTimeout(() => setProfileSaved(false), 2500);
    await loadPortal();
  }

  async function handleChangePassword(e: React.FormEvent) {
    e.preventDefault();
    if (!supabase || newPassword.length < 6) return;
    const { error } = await supabase.auth.updateUser({ password: newPassword });
    setPwMsg(error ? error.message : "Password updated successfully.");
    setNewPassword("");
    setTimeout(() => setPwMsg(null), 3000);
  }

  async function handleOpenConversation(convId: string) {
    setActiveConvId(convId);
    const msgs = await apiFetch<ChatMessage[]>(
      `/api/v1/customers/me/conversations/${convId}/messages`
    );
    setConvMessages(msgs);
  }

  async function handleCancelAppointment(apptId: string) {
    await apiFetch(`/api/v1/customers/me/appointments/${apptId}/cancel`, {
      method: "POST",
    });
    await loadPortal();
  }

  async function handleDeleteAccount() {
    if (!window.confirm("Delete your account and personal enquiry data permanently?")) {
      return;
    }
    await apiFetch("/api/v1/customers/me", { method: "DELETE" });
    await signOut();
    navigate("/");
  }

  async function handleLogout() {
    await signOut();
    navigate("/");
  }

  return (
    <div className="flex min-h-screen flex-col bg-slate-950 text-slate-100">
      <Navbar />
      <main className="mx-auto w-full max-w-6xl flex-1 space-y-8 px-6 py-10">
        <div className="flex flex-wrap items-center justify-between gap-4 border-b border-slate-800 pb-6">
          <div>
            <h1 className="text-2xl font-bold text-white">
              Welcome{data?.profile?.full_name ? `, ${data.profile.full_name}` : ""}
            </h1>
            <p className="text-sm text-slate-400">
              Manage your profile, project enquiries, chat history, and consultations.
            </p>
          </div>
          <div className="flex items-center gap-3">
            <Link
              to="/"
              className="rounded-xl bg-indigo-600 px-4 py-2 text-xs font-medium text-white hover:bg-indigo-500"
            >
              Start New Enquiry
            </Link>
            <button
              onClick={handleLogout}
              className="inline-flex items-center gap-1.5 rounded-xl border border-slate-800 px-3.5 py-2 text-xs text-slate-300 hover:bg-slate-900"
            >
              <LogOut className="h-3.5 w-3.5" />
              Sign Out
            </button>
          </div>
        </div>

        {loading ? (
          <p className="text-sm text-slate-400">Loading your portal...</p>
        ) : (
          <div className="grid grid-cols-1 gap-6 lg:grid-cols-12">
            {/* Enquiries & Conversation History */}
            <section className="space-y-4 rounded-2xl border border-slate-800 bg-slate-900/60 p-6 lg:col-span-7">
              <div className="flex items-center gap-2 text-sm font-semibold text-white">
                <Sparkles className="h-4 w-4 text-indigo-400" />
                My Project Enquiries ({data?.leads.length ?? 0})
              </div>
              {data?.leads.length ? (
                data.leads.map((lead) => (
                  <div
                    key={lead.id}
                    className="rounded-xl border border-slate-800 bg-slate-950/70 p-4"
                  >
                    <div className="flex flex-wrap items-center justify-between gap-2">
                      <span className="font-medium capitalize text-white">
                        {lead.service_type.replace("_", " ")}
                      </span>
                      <div className="flex items-center gap-2">
                        {lead.workflow_stage && (
                          <span className="rounded-full border border-slate-700 px-2.5 py-0.5 text-[11px] capitalize text-slate-300">
                            {lead.workflow_stage.replace(/_/g, " ")}
                          </span>
                        )}
                        <span className="rounded-full bg-indigo-500/20 px-2.5 py-0.5 text-xs uppercase text-indigo-300">
                          {lead.status.replace("_", " ")}
                        </span>
                      </div>
                    </div>
                    <p className="mt-1 text-xs text-slate-400">
                      Budget: {lead.budget_text || "Not specified"} · Timeline:{" "}
                      {lead.timeline || "TBD"}
                    </p>
                  </div>
                ))
              ) : (
                <p className="text-xs text-slate-400">
                  No enquiries yet. Chat with DevLead AI on the home page to start one!
                </p>
              )}

              {/* Conversation History */}
              <div className="border-t border-slate-800 pt-4">
                <div className="mb-3 flex items-center gap-2 text-sm font-semibold text-white">
                  <MessageSquare className="h-4 w-4 text-indigo-400" />
                  Conversation History ({data?.conversations.length ?? 0})
                </div>
                <div className="flex flex-wrap gap-2">
                  {(data?.conversations ?? []).map((conv, idx) => (
                    <button
                      key={conv.id}
                      onClick={() => handleOpenConversation(conv.id)}
                      className={`rounded-xl border px-3 py-1.5 text-xs transition ${
                        activeConvId === conv.id
                          ? "border-indigo-500 bg-indigo-600/20 text-white"
                          : "border-slate-800 bg-slate-950 text-slate-300 hover:border-slate-700"
                      }`}
                    >
                      Session #{idx + 1} · {new Date(conv.updated_at).toLocaleDateString()}
                    </button>
                  ))}
                </div>
                {activeConvId && (
                  <div className="mt-3 max-h-60 space-y-2 overflow-y-auto rounded-xl border border-slate-800 bg-slate-950/80 p-3 text-xs">
                    {convMessages.map((m) => (
                      <div key={m.id} className="leading-relaxed">
                        <span className="font-semibold uppercase text-indigo-400">
                          {m.sender_type}:{" "}
                        </span>
                        <span className="text-slate-200">{m.content}</span>
                      </div>
                    ))}
                  </div>
                )}
              </div>
            </section>

            {/* Consultations & Profile Settings */}
            <section className="space-y-6 lg:col-span-5">
              <div className="space-y-3 rounded-2xl border border-slate-800 bg-slate-900/60 p-6">
                <div className="flex items-center gap-2 text-sm font-semibold text-white">
                  <Calendar className="h-4 w-4 text-emerald-400" />
                  My Consultations ({data?.appointments.length ?? 0})
                </div>
                {data?.appointments.length ? (
                  data.appointments.map((appt) => (
                    <div
                      key={appt.id}
                      className="rounded-xl border border-slate-800 bg-slate-950/70 p-4 text-xs"
                    >
                      <div className="flex items-center justify-between">
                        <span className="font-semibold text-white">
                          {new Date(appt.scheduled_at).toLocaleString()}
                        </span>
                        <span className="rounded bg-slate-800 px-2 py-0.5 text-[10px] uppercase text-slate-300">
                          {appt.status}
                        </span>
                      </div>
                      <p className="mt-1 text-slate-400">{appt.notes}</p>
                      <div className="mt-2 flex items-center gap-4">
                        {appt.meeting_link && appt.status === "scheduled" && (
                          <a
                            href={appt.meeting_link}
                            target="_blank"
                            rel="noreferrer"
                            className="text-indigo-400 hover:underline"
                          >
                            Join Meeting →
                          </a>
                        )}
                        {appt.status === "scheduled" && (
                          <button
                            onClick={() => handleCancelAppointment(appt.id)}
                            className="text-rose-400 hover:underline"
                          >
                            Cancel
                          </button>
                        )}
                      </div>
                    </div>
                  ))
                ) : (
                  <p className="text-xs text-slate-400">No consultations booked yet.</p>
                )}
              </div>

              {/* Edit Profile */}
              <form
                onSubmit={handleSaveProfile}
                className="space-y-3 rounded-2xl border border-slate-800 bg-slate-900/60 p-6"
              >
                <div className="flex items-center gap-2 text-sm font-semibold text-white">
                  <User className="h-4 w-4 text-indigo-400" />
                  Profile Details
                </div>
                <input
                  type="text"
                  value={fullName}
                  onChange={(e) => setFullName(e.target.value)}
                  placeholder="Full Name"
                  className="w-full rounded-xl border border-slate-800 bg-slate-950 px-3 py-2 text-xs text-white"
                />
                <input
                  type="text"
                  value={phone}
                  onChange={(e) => setPhone(e.target.value)}
                  placeholder="Phone (e.g. +91 9876543210)"
                  className="w-full rounded-xl border border-slate-800 bg-slate-950 px-3 py-2 text-xs text-white"
                />
                <input
                  type="text"
                  value={companyName}
                  onChange={(e) => setCompanyName(e.target.value)}
                  placeholder="Company Name"
                  className="w-full rounded-xl border border-slate-800 bg-slate-950 px-3 py-2 text-xs text-white"
                />
                <button
                  type="submit"
                  className="inline-flex items-center gap-1.5 rounded-xl bg-indigo-600 px-3.5 py-2 text-xs font-medium text-white hover:bg-indigo-500"
                >
                  <Save className="h-3.5 w-3.5" />
                  {profileSaved ? "Saved!" : "Save Profile"}
                </button>
              </form>

              {/* Change Password & Delete Account */}
              <div className="space-y-4 rounded-2xl border border-slate-800 bg-slate-900/60 p-6">
                {supabase && (
                  <form onSubmit={handleChangePassword} className="space-y-2.5">
                    <div className="flex items-center gap-2 text-sm font-semibold text-white">
                      <KeyRound className="h-4 w-4 text-indigo-400" />
                      Change Password
                    </div>
                    {pwMsg && <p className="text-xs text-emerald-300">{pwMsg}</p>}
                    <div className="flex gap-2">
                      <input
                        type="password"
                        minLength={6}
                        required
                        value={newPassword}
                        onChange={(e) => setNewPassword(e.target.value)}
                        placeholder="New password (min 6 chars)"
                        className="flex-1 rounded-xl border border-slate-800 bg-slate-950 px-3 py-2 text-xs text-white"
                      />
                      <button
                        type="submit"
                        className="rounded-xl border border-slate-700 bg-slate-800 px-3 py-2 text-xs text-white hover:bg-slate-700"
                      >
                        Update
                      </button>
                    </div>
                  </form>
                )}

                <div className="border-t border-slate-800 pt-3">
                  <button
                    onClick={handleDeleteAccount}
                    className="inline-flex items-center gap-1.5 text-xs text-rose-400 hover:text-rose-300"
                  >
                    <Trash2 className="h-3.5 w-3.5" />
                    Delete Account & Personal Data
                  </button>
                </div>
              </div>
            </section>
          </div>
        )}
      </main>
      <Footer />
    </div>
  );
}
