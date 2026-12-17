import { useCallback, useEffect, useState } from "react";
import { Link, useNavigate } from "react-router-dom";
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
import { useAuth } from "../contexts/AuthContext";
import { apiFetch } from "../lib/api";
import type {
  AnalyticsSummary,
  Appointment,
  CompanySettings,
  ConversationSummary,
  Customer,
  FollowUp,
  Lead,
  StaffMember,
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
  const { staffProfile, signOut } = useAuth();
  const navigate = useNavigate();
  const [activeTab, setActiveTab] = useState<TabKey>("dashboard");
  const [leads, setLeads] = useState<Lead[]>([]);
  const [customers, setCustomers] = useState<Customer[]>([]);
  const [conversations, setConversations] = useState<ConversationSummary[]>([]);
  const [appointments, setAppointments] = useState<Appointment[]>([]);
  const [followUps, setFollowUps] = useState<FollowUp[]>([]);
  const [analytics, setAnalytics] = useState<AnalyticsSummary | null>(null);
  const [settings, setSettings] = useState<CompanySettings | null>(null);
  const [staffList, setStaffList] = useState<StaffMember[]>([]);
  const [selectedLead, setSelectedLead] = useState<Lead | null>(null);
  const [loading, setLoading] = useState(true);

  const loadAll = useCallback(async () => {
    setLoading(true);
    try {
      const [l, c, conv, appt, fu, an, st, staff] = await Promise.all([
        apiFetch<Lead[]>("/api/v1/leads"),
        apiFetch<Customer[]>("/api/v1/customers"),
        apiFetch<ConversationSummary[]>("/api/v1/conversations"),
        apiFetch<Appointment[]>("/api/v1/appointments"),
        apiFetch<FollowUp[]>("/api/v1/followups"),
        apiFetch<AnalyticsSummary>("/api/v1/analytics/summary"),
        apiFetch<CompanySettings>("/api/v1/settings"),
        apiFetch<StaffMember[]>("/api/v1/staff"),
      ]);
      setLeads(l);
      setCustomers(c);
      setConversations(conv);
      setAppointments(appt);
      setFollowUps(fu);
      setAnalytics(an);
      setSettings(st);
      setStaffList(staff);
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    loadAll();
  }, [loadAll]);

  async function handleSignOut() {
    await signOut();
    navigate("/crm/login");
  }

  async function handleUpdateLead(leadId: string, updates: Partial<Lead>) {
    const updated = await apiFetch<Lead>(`/api/v1/leads/${leadId}`, {
      method: "PATCH",
      body: JSON.stringify(updates),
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
        <div className="mb-6 flex items-center justify-between px-2">
          <div className="flex items-center gap-2.5">
            <div className="flex h-8 w-8 items-center justify-center rounded-lg bg-indigo-600 text-white">
              <Bot className="h-4 w-4" />
            </div>
            <span className="font-bold tracking-tight text-white">DevLead CRM</span>
          </div>
          {staffProfile && (
            <span className="rounded bg-indigo-500/20 px-2 py-0.5 text-[10px] font-semibold uppercase text-indigo-300">
              {staffProfile.role}
            </span>
          )}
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
        <button
          onClick={handleSignOut}
          className="mt-2 inline-flex items-center justify-center gap-1.5 rounded-xl border border-slate-800 px-3 py-2 text-xs text-slate-400 hover:bg-slate-800 hover:text-white"
        >
          <LogOut className="h-3.5 w-3.5" />
          Sign Out
        </button>
      </aside>

      {/* Main Content */}
      <div className="flex flex-1 flex-col">
        <header className="flex flex-col gap-3 border-b border-slate-800 px-6 py-4">
          <div className="flex items-center justify-between">
            <div>
              <h1 className="text-lg font-semibold capitalize text-white">
                {NAV_ITEMS.find((n) => n.key === activeTab)?.label}
              </h1>
              {staffProfile && (
                <p className="text-xs text-slate-400">
                  Signed in as {staffProfile.full_name} ({staffProfile.email})
                </p>
              )}
            </div>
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
              staffList={staffList}
              selectedLead={selectedLead}
              onSelectLead={setSelectedLead}
              onUpdateLead={handleUpdateLead}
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
            <SettingsTab
              settings={settings}
              staffList={staffList}
              isAdmin={staffProfile?.role === "admin"}
              onSave={handleSaveSettings}
              onRefresh={loadAll}
            />
          )}
        </main>
      </div>
    </div>
  );
}
