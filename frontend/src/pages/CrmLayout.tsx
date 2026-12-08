import { useCallback, useEffect, useState } from "react";
import { Link } from "react-router-dom";
import {
  BarChart3,
  Bot,
  Calendar,
  LayoutDashboard,
  LogOut,
  Mail,
  MessageSquare,
  RefreshCw,
  Settings,
  Users,
} from "lucide-react";
import { apiFetch } from "../lib/api";
import { supabase } from "../lib/supabase";
import type {
  AnalyticsSummary,
  Appointment,
  CompanySettings,
  ConversationSummary,
  Customer,
  FollowUp,
  Lead,
  LeadStatus,
} from "../types/crm";
import { DashboardTab } from "./crm/DashboardTab";
import { LeadsTab } from "./crm/LeadsTab";
import { InboxTab } from "./crm/InboxTab";
import { FollowUpsTab } from "./crm/FollowUpsTab";
import { AppointmentsTab } from "./crm/AppointmentsTab";
import { AnalyticsTab } from "./crm/AnalyticsTab";
import { SettingsTab } from "./crm/SettingsTab";

type TabKey =
  | "dashboard"
  | "leads"
  | "inbox"
  | "followups"
  | "appointments"
  | "analytics"
  | "settings";

const NAV_ITEMS: Array<{ key: TabKey; label: string; icon: typeof LayoutDashboard }> = [
  { key: "dashboard", label: "Dashboard", icon: LayoutDashboard },
  { key: "leads", label: "Leads", icon: Users },
  { key: "inbox", label: "AI Assistant", icon: MessageSquare },
  { key: "followups", label: "Follow-ups", icon: Mail },
  { key: "appointments", label: "Appointments", icon: Calendar },
  { key: "analytics", label: "Analytics", icon: BarChart3 },
  { key: "settings", label: "Settings", icon: Settings },
];

export function CrmLayout() {
  const [activeTab, setActiveTab] = useState<TabKey>("dashboard");
  const [leads, setLeads] = useState<Lead[]>([]);
  const [customers, setCustomers] = useState<Customer[]>([]);
  const [conversations, setConversations] = useState<ConversationSummary[]>([]);
  const [appointments, setAppointments] = useState<Appointment[]>([]);
  const [followUps, setFollowUps] = useState<FollowUp[]>([]);
  const [analytics, setAnalytics] = useState<AnalyticsSummary | null>(null);
  const [settings, setSettings] = useState<CompanySettings | null>(null);
  const [selectedLead, setSelectedLead] = useState<Lead | null>(null);
  const [loading, setLoading] = useState(true);
  const [authRequired, setAuthRequired] = useState(false);
  const [loginEmail, setLoginEmail] = useState("");
  const [loginPassword, setLoginPassword] = useState("");
  const [loginError, setLoginError] = useState<string | null>(null);

  const loadAll = useCallback(async () => {
    setLoading(true);
    try {
      const [l, c, conv, appt, fu, an, st] = await Promise.all([
        apiFetch<Lead[]>("/api/v1/leads"),
        apiFetch<Customer[]>("/api/v1/customers"),
        apiFetch<ConversationSummary[]>("/api/v1/conversations"),
        apiFetch<Appointment[]>("/api/v1/appointments"),
        apiFetch<FollowUp[]>("/api/v1/followups"),
        apiFetch<AnalyticsSummary>("/api/v1/analytics/summary"),
        apiFetch<CompanySettings>("/api/v1/settings"),
      ]);
      setLeads(l);
      setCustomers(c);
      setConversations(conv);
      setAppointments(appt);
      setFollowUps(fu);
      setAnalytics(an);
      setSettings(st);
      setAuthRequired(false);
    } catch (err) {
      const msg = err instanceof Error ? err.message : "";
      if (msg.includes("401") || msg.toLowerCase().includes("token")) {
        setAuthRequired(true);
      }
    } finally {
      setLoading(false);
    }
  }, []);

  async function handleStaffLogin(e: React.FormEvent) {
    e.preventDefault();
    if (!supabase) {
      setLoginError("Supabase client is not configured in frontend/.env");
      return;
    }
    setLoginError(null);
    const { error } = await supabase.auth.signInWithPassword({
      email: loginEmail,
      password: loginPassword,
    });
    if (error) {
      setLoginError(error.message);
      return;
    }
    await loadAll();
  }

  async function handleSignOut() {
    if (supabase) {
      await supabase.auth.signOut();
    }
    await loadAll();
  }

  useEffect(() => {
    loadAll();
  }, [loadAll]);

  async function handleUpdateLeadStatus(leadId: string, status: LeadStatus) {
    const updated = await apiFetch<Lead>(`/api/v1/leads/${leadId}`, {
      method: "PATCH",
      body: JSON.stringify({ status }),
    });
    setSelectedLead(updated);
    await loadAll();
  }

  async function handleDraftFollowUp(leadId: string) {
    await apiFetch("/api/v1/followups/draft", {
      method: "POST",
      body: JSON.stringify({ lead_id: leadId, channel: "email" }),
    });
    await loadAll();
  }

  async function handleSendFollowUp(followupId: string) {
    await apiFetch(`/api/v1/followups/${followupId}/send`, { method: "POST" });
    await loadAll();
  }

  async function handleUpdateAppointment(id: string, status: Appointment["status"]) {
    await apiFetch(`/api/v1/appointments/${id}`, {
      method: "PATCH",
      body: JSON.stringify({ status }),
    });
    await loadAll();
  }

  async function handleSaveSettings(updates: Partial<CompanySettings>) {
    await apiFetch("/api/v1/settings", {
      method: "PATCH",
      body: JSON.stringify(updates),
    });
    await loadAll();
  }

  return (
    <div className="flex min-h-screen bg-slate-950 text-slate-100">
      {/* Sidebar */}
      <aside className="hidden w-64 flex-col border-r border-slate-800 bg-slate-900/50 p-4 md:flex">
        <div className="mb-6 flex items-center gap-2.5 px-2">
          <div className="flex h-8 w-8 items-center justify-center rounded-lg bg-indigo-600 text-white">
            <Bot className="h-4 w-4" />
          </div>
          <span className="font-bold tracking-tight text-white">DevLead CRM</span>
        </div>

        <nav className="flex-1 space-y-1">
          {NAV_ITEMS.map((item) => {
            const Icon = item.icon;
            const active = activeTab === item.key;
            return (
              <button
                key={item.key}
                onClick={() => setActiveTab(item.key)}
                className={`flex w-full items-center gap-3 rounded-xl px-3 py-2.5 text-sm font-medium transition ${
                  active
                    ? "bg-indigo-600 text-white"
                    : "text-slate-400 hover:bg-slate-800/60 hover:text-white"
                }`}
              >
                <Icon className="h-4 w-4" />
                {item.label}
              </button>
            );
          })}
        </nav>

        <Link
          to="/"
          className="mt-4 rounded-xl border border-slate-800 px-3 py-2 text-center text-xs text-slate-300 hover:bg-slate-800"
        >
          ← Public Website & Chat
        </Link>
        {supabase && (
          <button
            onClick={handleSignOut}
            className="mt-2 inline-flex items-center justify-center gap-1.5 rounded-xl border border-slate-800 px-3 py-2 text-xs text-slate-400 hover:bg-slate-800 hover:text-white"
          >
            <LogOut className="h-3.5 w-3.5" />
            Sign Out
          </button>
        )}
      </aside>

      {/* Main Content */}
      <div className="flex flex-1 flex-col">
        <header className="flex flex-col gap-3 border-b border-slate-800 px-6 py-4">
          <div className="flex items-center justify-between">
            <h1 className="text-lg font-semibold capitalize text-white">
              {NAV_ITEMS.find((n) => n.key === activeTab)?.label}
            </h1>
            <div className="flex items-center gap-3">
              <button
                onClick={loadAll}
                className="inline-flex items-center gap-1.5 rounded-xl border border-slate-800 bg-slate-900 px-3 py-1.5 text-xs text-slate-300 hover:bg-slate-800"
              >
                <RefreshCw className={`h-3.5 w-3.5 ${loading ? "animate-spin" : ""}`} />
                Refresh
              </button>
            </div>
          </div>
          <div className="flex gap-2 overflow-x-auto md:hidden">
            {NAV_ITEMS.map((item) => (
              <button
                key={item.key}
                onClick={() => setActiveTab(item.key)}
                className={`shrink-0 rounded-lg px-2.5 py-1 text-xs font-medium ${
                  activeTab === item.key
                    ? "bg-indigo-600 text-white"
                    : "bg-slate-900 text-slate-400"
                }`}
              >
                {item.label}
              </button>
            ))}
          </div>
        </header>

        <main className="flex-1 p-6">
          {authRequired ? (
            <form
              onSubmit={handleStaffLogin}
              className="mx-auto mt-12 max-w-sm space-y-4 rounded-2xl border border-slate-800 bg-slate-900/80 p-6"
            >
              <h2 className="text-lg font-semibold text-white">CRM Staff Sign In</h2>
              <p className="text-xs text-slate-400">
                Sign in with your Supabase Auth staff account to access DevLead CRM.
              </p>
              {loginError && (
                <div className="rounded-lg border border-rose-500/40 bg-rose-500/10 px-3 py-2 text-xs text-rose-300">
                  {loginError}
                </div>
              )}
              <div>
                <label className="text-xs text-slate-400">Email</label>
                <input
                  type="email"
                  required
                  value={loginEmail}
                  onChange={(e) => setLoginEmail(e.target.value)}
                  className="mt-1 w-full rounded-xl border border-slate-800 bg-slate-950 px-3 py-2 text-sm text-white"
                />
              </div>
              <div>
                <label className="text-xs text-slate-400">Password</label>
                <input
                  type="password"
                  required
                  value={loginPassword}
                  onChange={(e) => setLoginPassword(e.target.value)}
                  className="mt-1 w-full rounded-xl border border-slate-800 bg-slate-950 px-3 py-2 text-sm text-white"
                />
              </div>
              <button
                type="submit"
                className="w-full rounded-xl bg-indigo-600 py-2.5 text-sm font-medium text-white hover:bg-indigo-500"
              >
                Sign In
              </button>
            </form>
          ) : (
            <>
          {activeTab === "dashboard" && (
            <DashboardTab
              analytics={analytics}
              leads={leads}
              onSelectLead={(lead) => {
                setSelectedLead(lead);
                setActiveTab("leads");
              }}
            />
          )}
          {activeTab === "leads" && (
            <LeadsTab
              leads={leads}
              customers={customers}
              selectedLead={selectedLead}
              onSelectLead={setSelectedLead}
              onUpdateStatus={handleUpdateLeadStatus}
            />
          )}
          {activeTab === "inbox" && (
            <InboxTab conversations={conversations} onRefresh={loadAll} />
          )}
          {activeTab === "followups" && (
            <FollowUpsTab
              followUps={followUps}
              leads={leads}
              onDraft={handleDraftFollowUp}
              onSend={handleSendFollowUp}
            />
          )}
          {activeTab === "appointments" && (
            <AppointmentsTab
              appointments={appointments}
              onUpdateStatus={handleUpdateAppointment}
            />
          )}
          {activeTab === "analytics" && <AnalyticsTab analytics={analytics} />}
          {activeTab === "settings" && (
            <SettingsTab settings={settings} onSave={handleSaveSettings} />
          )}
            </>
          )}
        </main>
      </div>
    </div>
  );
}
