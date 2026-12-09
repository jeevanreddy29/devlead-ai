import { useEffect, useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { Calendar, LogOut, MessageSquare, Sparkles } from "lucide-react";
import { Navbar } from "../components/Navbar";
import { Footer } from "../components/Footer";
import { useAuth } from "../contexts/AuthContext";
import { apiFetch } from "../lib/api";
import type { Appointment, Customer, Lead } from "../types/crm";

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

  useEffect(() => {
    apiFetch<PortalData>("/api/v1/customers/me")
      .then(setData)
      .catch(() => setData(null))
      .finally(() => setLoading(false));
  }, []);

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
              Track your project enquiries, AI chat sessions, and scheduled consultations.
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
          <p className="text-sm text-slate-400">Loading your enquiries...</p>
        ) : (
          <div className="grid grid-cols-1 gap-6 lg:grid-cols-12">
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
                    <div className="flex items-center justify-between">
                      <span className="font-medium capitalize text-white">
                        {lead.service_type.replace("_", " ")}
                      </span>
                      <span className="rounded-full bg-indigo-500/20 px-2.5 py-0.5 text-xs uppercase text-indigo-300">
                        {lead.status.replace("_", " ")}
                      </span>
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
            </section>

            <section className="space-y-4 rounded-2xl border border-slate-800 bg-slate-900/60 p-6 lg:col-span-5">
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
                    <div className="font-semibold text-white">
                      {new Date(appt.scheduled_at).toLocaleString()}
                    </div>
                    <p className="mt-1 text-slate-400">{appt.notes}</p>
                    {appt.meeting_link && (
                      <a
                        href={appt.meeting_link}
                        target="_blank"
                        rel="noreferrer"
                        className="mt-2 inline-block text-indigo-400 hover:underline"
                      >
                        Join Meeting →
                      </a>
                    )}
                  </div>
                ))
              ) : (
                <p className="text-xs text-slate-400">No consultations booked yet.</p>
              )}

              <div className="border-t border-slate-800 pt-4">
                <div className="mb-2 flex items-center gap-2 text-xs font-semibold text-slate-300">
                  <MessageSquare className="h-3.5 w-3.5 text-indigo-400" />
                  Chat Sessions ({data?.conversations.length ?? 0})
                </div>
                <p className="text-xs text-slate-500">
                  Your previous chat messages are automatically restored when you open the AI assistant on the home page.
                </p>
              </div>
            </section>
          </div>
        )}
      </main>
      <Footer />
    </div>
  );
}
