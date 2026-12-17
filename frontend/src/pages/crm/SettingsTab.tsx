import { useState } from "react";
import { Save, UserPlus, Users } from "lucide-react";
import { apiFetch } from "../../lib/api";
import type { CompanySettings, StaffMember } from "../../types/crm";

interface Props {
  settings: CompanySettings | null;
  staffList: StaffMember[];
  isAdmin: boolean;
  onSave: (updates: Partial<CompanySettings>) => Promise<void>;
  onRefresh: () => Promise<void>;
}

export function SettingsTab({
  settings,
  staffList,
  isAdmin,
  onSave,
  onRefresh,
}: Props) {
  const [companyName, setCompanyName] = useState(settings?.company_name ?? "DevLead Studio");
  const [hotThreshold, setHotThreshold] = useState(settings?.hot_score_threshold ?? 70);
  const [warmThreshold, setWarmThreshold] = useState(settings?.warm_score_threshold ?? 40);
  const [autoSend, setAutoSend] = useState(settings?.auto_send_followups ?? false);
  const [saved, setSaved] = useState(false);

  const [inviteEmail, setInviteEmail] = useState("");
  const [inviteName, setInviteName] = useState("");
  const [inviteRole, setInviteRole] = useState<"admin" | "sales" | "viewer">("sales");
  const [inviteMsg, setInviteMsg] = useState<string | null>(null);

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    await onSave({
      company_name: companyName,
      hot_score_threshold: hotThreshold,
      warm_score_threshold: warmThreshold,
      auto_send_followups: autoSend,
    });
    setSaved(true);
    setTimeout(() => setSaved(false), 2500);
  }

  async function handleInviteStaff(e: React.FormEvent) {
    e.preventDefault();
    setInviteMsg(null);
    try {
      await apiFetch("/api/v1/staff/invite", {
        method: "POST",
        body: JSON.stringify({
          email: inviteEmail,
          full_name: inviteName,
          role: inviteRole,
        }),
      });
      setInviteEmail("");
      setInviteName("");
      setInviteMsg("Staff invitation sent!");
      await onRefresh();
    } catch (err) {
      setInviteMsg(err instanceof Error ? err.message : "Failed to invite staff.");
    }
  }

  async function handleChangeRole(staffId: string, role: StaffMember["role"]) {
    await apiFetch(`/api/v1/staff/${staffId}`, {
      method: "PATCH",
      body: JSON.stringify({ role }),
    });
    await onRefresh();
  }

  return (
    <div className="grid grid-cols-1 gap-6 lg:grid-cols-12">
      <form
        onSubmit={handleSubmit}
        className="space-y-4 rounded-2xl border border-slate-800 bg-slate-900/70 p-6 lg:col-span-6"
      >
        <h2 className="text-sm font-semibold text-white">
          Qualification & Company Settings
        </h2>
        <div>
          <label className="text-xs text-slate-400">Company Name</label>
          <input
            type="text"
            value={companyName}
            onChange={(e) => setCompanyName(e.target.value)}
            className="mt-1 w-full rounded-xl border border-slate-800 bg-slate-950 px-3 py-2 text-sm text-white"
          />
        </div>
        <div className="grid grid-cols-2 gap-4">
          <div>
            <label className="text-xs text-slate-400">Hot Threshold (0-100)</label>
            <input
              type="number"
              value={hotThreshold}
              onChange={(e) => setHotThreshold(Number(e.target.value))}
              className="mt-1 w-full rounded-xl border border-slate-800 bg-slate-950 px-3 py-2 text-sm text-white"
            />
          </div>
          <div>
            <label className="text-xs text-slate-400">Warm Threshold (0-100)</label>
            <input
              type="number"
              value={warmThreshold}
              onChange={(e) => setWarmThreshold(Number(e.target.value))}
              className="mt-1 w-full rounded-xl border border-slate-800 bg-slate-950 px-3 py-2 text-sm text-white"
            />
          </div>
        </div>
        <label className="flex items-center gap-2 text-xs text-slate-300">
          <input
            type="checkbox"
            checked={autoSend}
            onChange={(e) => setAutoSend(e.target.checked)}
            className="rounded border-slate-700"
          />
          Auto-send AI follow-up emails without manual approval
        </label>
        <button
          type="submit"
          disabled={!isAdmin}
          className="inline-flex items-center gap-2 rounded-xl bg-indigo-600 px-4 py-2 text-sm font-medium text-white hover:bg-indigo-500 disabled:opacity-40"
        >
          <Save className="h-4 w-4" />
          {saved ? "Saved!" : isAdmin ? "Save Settings" : "Admin Only"}
        </button>
      </form>

      <div className="rounded-2xl border border-slate-800 bg-slate-900/70 p-6 lg:col-span-6">
        <h2 className="mb-3 text-sm font-semibold text-white">
          RAG Service Knowledge Catalog
        </h2>
        <div className="space-y-2.5">
          {(settings?.services_config ?? []).map((svc) => (
            <div
              key={svc.service_type}
              className="rounded-xl border border-slate-800 bg-slate-950/60 px-3.5 py-2.5 text-xs"
            >
              <div className="font-semibold text-white">{svc.title}</div>
              <div className="mt-0.5 text-slate-400">
                {svc.typical_budget_inr} · {svc.typical_timeline_weeks}
              </div>
            </div>
          ))}
        </div>
      </div>

      {/* Staff Management (Admin) */}
      <div className="space-y-4 rounded-2xl border border-slate-800 bg-slate-900/70 p-6 lg:col-span-12">
        <div className="flex items-center gap-2 text-sm font-semibold text-white">
          <Users className="h-4 w-4 text-indigo-400" />
          CRM Staff Management ({staffList.length})
        </div>

        {isAdmin && (
          <form onSubmit={handleInviteStaff} className="grid grid-cols-1 gap-3 sm:grid-cols-4">
            <input
              type="text"
              required
              value={inviteName}
              onChange={(e) => setInviteName(e.target.value)}
              placeholder="Full Name"
              className="rounded-xl border border-slate-800 bg-slate-950 px-3 py-2 text-xs text-white"
            />
            <input
              type="email"
              required
              value={inviteEmail}
              onChange={(e) => setInviteEmail(e.target.value)}
              placeholder="staff@company.com"
              className="rounded-xl border border-slate-800 bg-slate-950 px-3 py-2 text-xs text-white"
            />
            <select
              value={inviteRole}
              onChange={(e) => setInviteRole(e.target.value as StaffMember["role"])}
              className="rounded-xl border border-slate-800 bg-slate-950 px-3 py-2 text-xs text-white"
            >
              <option value="sales">Sales</option>
              <option value="viewer">Viewer</option>
              <option value="admin">Admin</option>
            </select>
            <button
              type="submit"
              className="inline-flex items-center justify-center gap-1.5 rounded-xl bg-indigo-600 px-3 py-2 text-xs font-medium text-white hover:bg-indigo-500"
            >
              <UserPlus className="h-3.5 w-3.5" />
              Invite Staff
            </button>
          </form>
        )}
        {inviteMsg && <p className="text-xs text-indigo-300">{inviteMsg}</p>}

        <div className="divide-y divide-slate-800 rounded-xl border border-slate-800 bg-slate-950/60">
          {staffList.map((st) => (
            <div key={st.id} className="flex flex-wrap items-center justify-between gap-3 px-4 py-3 text-xs">
              <div>
                <span className="font-semibold text-white">{st.full_name}</span>
                <span className="ml-2 text-slate-400">{st.email}</span>
              </div>
              <select
                disabled={!isAdmin}
                value={st.role}
                onChange={(e) => handleChangeRole(st.id, e.target.value as StaffMember["role"])}
                className="rounded-lg border border-slate-800 bg-slate-900 px-2.5 py-1 text-xs uppercase text-white disabled:opacity-60"
              >
                <option value="admin">admin</option>
                <option value="sales">sales</option>
                <option value="viewer">viewer</option>
              </select>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}
