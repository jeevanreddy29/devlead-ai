import { useEffect, useState } from "react";
import { Download, FileText, MessageSquarePlus, Search, X } from "lucide-react";
import { apiFetch } from "../../lib/api";
import { supabase } from "../../lib/supabase";
import type {
  Customer,
  Lead,
  LeadActivity,
  LeadNote,
  LeadStatus,
  LeadTemperature,
  StaffMember,
} from "../../types/crm";

interface Props {
  leads: Lead[];
  customers: Customer[];
  staffList: StaffMember[];
  selectedLead: Lead | null;
  onSelectLead: (lead: Lead | null) => void;
  onUpdateLead: (leadId: string, updates: Partial<Lead>) => Promise<void>;
}

export function LeadsTab({
  leads,
  customers,
  staffList,
  selectedLead,
  onSelectLead,
  onUpdateLead,
}: Props) {
  const [search, setSearch] = useState("");
  const [tempFilter, setTempFilter] = useState<LeadTemperature | "all">("all");
  const [notes, setNotes] = useState<LeadNote[]>([]);
  const [activities, setActivities] = useState<LeadActivity[]>([]);
  const [noteInput, setNoteInput] = useState("");
  const [proposalText, setProposalText] = useState<string | null>(null);
  const [generatingProposal, setGeneratingProposal] = useState(false);

  const customerMap = new Map(customers.map((c) => [c.id, c]));

  useEffect(() => {
    if (!selectedLead) return;
    setProposalText(null);
    Promise.all([
      apiFetch<LeadNote[]>(`/api/v1/leads/${selectedLead.id}/notes`),
      apiFetch<LeadActivity[]>(`/api/v1/leads/${selectedLead.id}/activities`),
    ])
      .then(([n, a]) => {
        setNotes(n);
        setActivities(a);
      })
      .catch(() => {
        setNotes([]);
        setActivities([]);
      });
  }, [selectedLead]);

  async function handleExportCsv() {
    const baseUrl = import.meta.env.VITE_API_BASE_URL || "http://localhost:8000";
    const headers: Record<string, string> = {};
    if (supabase) {
      const {
        data: { session },
      } = await supabase.auth.getSession();
      if (session?.access_token) {
        headers["Authorization"] = `Bearer ${session.access_token}`;
      }
    }
    const res = await fetch(`${baseUrl}/api/v1/leads/export/csv`, { headers });
    const blob = await res.blob();
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = "devlead-leads.csv";
    a.click();
    URL.revokeObjectURL(url);
  }

  async function handleAddNote(e: React.FormEvent) {
    e.preventDefault();
    if (!selectedLead || !noteInput.trim()) return;
    await apiFetch(`/api/v1/leads/${selectedLead.id}/notes`, {
      method: "POST",
      body: JSON.stringify({ content: noteInput }),
    });
    setNoteInput("");
    const [n, a] = await Promise.all([
      apiFetch<LeadNote[]>(`/api/v1/leads/${selectedLead.id}/notes`),
      apiFetch<LeadActivity[]>(`/api/v1/leads/${selectedLead.id}/activities`),
    ]);
    setNotes(n);
    setActivities(a);
  }

  async function handleGenerateProposal() {
    if (!selectedLead) return;
    setGeneratingProposal(true);
    try {
      const res = await apiFetch<{ proposal_markdown: string }>(
        `/api/v1/leads/${selectedLead.id}/proposal`,
        { method: "POST" }
      );
      setProposalText(res.proposal_markdown);
      await onUpdateLead(selectedLead.id, {
        status: "proposal_sent",
        workflow_stage: "proposal_generated",
      });
    } finally {
      setGeneratingProposal(false);
    }
  }

  const filtered = leads.filter((lead) => {
    if (tempFilter !== "all" && lead.temperature !== tempFilter) return false;
    if (!search.trim()) return true;
    const cust = lead.customer_id ? customerMap.get(lead.customer_id) : undefined;
    const hay = `${lead.service_type} ${lead.budget_text || ""} ${cust?.full_name || ""} ${cust?.email || ""}`.toLowerCase();
    return hay.includes(search.toLowerCase());
  });

  return (
    <div className="space-y-4">
      {/* Filters + Export */}
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div className="relative flex-1 sm:max-w-xs">
          <Search className="absolute left-3 top-2.5 h-4 w-4 text-slate-500" />
          <input
            type="text"
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            placeholder="Search leads or customers..."
            className="w-full rounded-xl border border-slate-800 bg-slate-900 py-2 pl-9 pr-3 text-sm text-white placeholder-slate-500 focus:border-indigo-500 focus:outline-none"
          />
        </div>
        <div className="flex flex-wrap items-center gap-2">
          {(["all", "hot", "warm", "cold"] as const).map((t) => (
            <button
              key={t}
              onClick={() => setTempFilter(t)}
              className={`rounded-xl px-3 py-1.5 text-xs font-medium capitalize transition ${
                tempFilter === t
                  ? "bg-indigo-600 text-white"
                  : "border border-slate-800 bg-slate-900 text-slate-300 hover:bg-slate-800"
              }`}
            >
              {t}
            </button>
          ))}
          <button
            onClick={handleExportCsv}
            className="inline-flex items-center gap-1.5 rounded-xl border border-slate-700 bg-slate-900 px-3 py-1.5 text-xs font-medium text-slate-200 hover:bg-slate-800"
          >
            <Download className="h-3.5 w-3.5" />
            Export CSV
          </button>
        </div>
      </div>

      {/* Table */}
      <div className="overflow-x-auto rounded-2xl border border-slate-800 bg-slate-900/70">
        <table className="w-full text-left text-sm">
          <thead className="border-b border-slate-800 text-xs uppercase text-slate-400">
            <tr>
              <th className="px-4 py-3">Customer</th>
              <th className="px-4 py-3">Service</th>
              <th className="px-4 py-3">Budget</th>
              <th className="px-4 py-3">Score</th>
              <th className="px-4 py-3">Workflow Stage</th>
              <th className="px-4 py-3">Status</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-slate-800/80">
            {filtered.map((lead) => {
              const cust = lead.customer_id ? customerMap.get(lead.customer_id) : undefined;
              return (
                <tr
                  key={lead.id}
                  onClick={() => onSelectLead(lead)}
                  className="cursor-pointer transition hover:bg-slate-800/40"
                >
                  <td className="px-4 py-3">
                    <div className="font-medium text-white">
                      {cust?.full_name || "Anonymous Visitor"}
                    </div>
                    <div className="text-xs text-slate-400">
                      {cust?.email || "No email captured"}
                    </div>
                  </td>
                  <td className="px-4 py-3 capitalize text-slate-200">
                    {lead.service_type.replace("_", " ")}
                  </td>
                  <td className="px-4 py-3 text-slate-300">
                    {lead.budget_text || "—"}
                  </td>
                  <td className="px-4 py-3">
                    <span
                      className={`rounded-full px-2.5 py-0.5 text-xs font-semibold uppercase ${
                        lead.temperature === "hot"
                          ? "bg-rose-500/20 text-rose-300"
                          : lead.temperature === "warm"
                          ? "bg-amber-500/20 text-amber-300"
                          : "bg-sky-500/20 text-sky-300"
                      }`}
                    >
                      {lead.temperature} · {lead.lead_score}
                    </span>
                  </td>
                  <td className="px-4 py-3 text-xs capitalize text-indigo-300">
                    {(lead.workflow_stage || "lead_created").replace(/_/g, " ")}
                  </td>
                  <td className="px-4 py-3 capitalize text-slate-300">
                    {lead.status.replace("_", " ")}
                  </td>
                </tr>
              );
            })}
          </tbody>
        </table>
      </div>

      {/* Lead Detail Drawer */}
      {selectedLead && (
        <div className="fixed inset-y-0 right-0 z-40 w-full max-w-lg overflow-y-auto border-l border-slate-800 bg-slate-950 p-6 shadow-2xl">
          <div className="flex items-center justify-between border-b border-slate-800 pb-4">
            <div>
              <h3 className="text-lg font-semibold capitalize text-white">
                {selectedLead.service_type.replace("_", " ")} Lead
              </h3>
              <p className="text-xs text-slate-400">
                Stage: {(selectedLead.workflow_stage || "lead_created").replace(/_/g, " ")}
              </p>
            </div>
            <button
              onClick={() => onSelectLead(null)}
              className="rounded-lg p-1.5 text-slate-400 hover:bg-slate-800 hover:text-white"
            >
              <X className="h-5 w-5" />
            </button>
          </div>

          <div className="mt-5 space-y-5 text-sm">
            <div>
              <span className="text-xs font-medium uppercase text-slate-400">
                Qualification Score
              </span>
              <div className="mt-1 flex items-center gap-3">
                <span className="text-2xl font-bold text-white">
                  {selectedLead.lead_score}/100
                </span>
                <span className="rounded-full bg-indigo-500/20 px-2.5 py-0.5 text-xs font-semibold uppercase text-indigo-300">
                  {selectedLead.temperature}
                </span>
              </div>
              <p className="mt-2 text-xs leading-relaxed text-slate-300">
                {selectedLead.score_reason || "No qualification rationale yet."}
              </p>
            </div>

            <div className="grid grid-cols-2 gap-3">
              <div>
                <label className="text-xs font-medium uppercase text-slate-400">
                  Pipeline Status
                </label>
                <select
                  value={selectedLead.status}
                  onChange={(e) =>
                    onUpdateLead(selectedLead.id, { status: e.target.value as LeadStatus })
                  }
                  className="mt-1.5 w-full rounded-xl border border-slate-800 bg-slate-900 px-3 py-2 text-xs text-white"
                >
                  {["new", "qualifying", "qualified", "proposal_sent", "won", "lost"].map(
                    (s) => (
                      <option key={s} value={s}>
                        {s.replace("_", " ").toUpperCase()}
                      </option>
                    )
                  )}
                </select>
              </div>

              <div>
                <label className="text-xs font-medium uppercase text-slate-400">
                  Assigned Staff
                </label>
                <select
                  value={selectedLead.assigned_staff_id || ""}
                  onChange={(e) =>
                    onUpdateLead(selectedLead.id, {
                      assigned_staff_id: e.target.value || null,
                    })
                  }
                  className="mt-1.5 w-full rounded-xl border border-slate-800 bg-slate-900 px-3 py-2 text-xs text-white"
                >
                  <option value="">Unassigned</option>
                  {staffList.map((st) => (
                    <option key={st.id} value={st.id}>
                      {st.full_name} ({st.role})
                    </option>
                  ))}
                </select>
              </div>
            </div>

            {/* AI Proposal Generator */}
            <div>
              <button
                onClick={handleGenerateProposal}
                disabled={generatingProposal}
                className="inline-flex items-center gap-2 rounded-xl bg-indigo-600 px-3.5 py-2 text-xs font-medium text-white hover:bg-indigo-500 disabled:opacity-50"
              >
                <FileText className="h-3.5 w-3.5" />
                {generatingProposal ? "Generating Proposal..." : "Generate AI Proposal Draft"}
              </button>
              {proposalText && (
                <pre className="mt-2 whitespace-pre-wrap rounded-xl border border-indigo-500/30 bg-slate-900 p-3 font-sans text-xs text-slate-200">
                  {proposalText}
                </pre>
              )}
            </div>

            {/* Internal Notes */}
            <div>
              <span className="text-xs font-medium uppercase text-slate-400">
                Internal Staff Notes ({notes.length})
              </span>
              <form onSubmit={handleAddNote} className="mt-2 flex gap-2">
                <input
                  type="text"
                  value={noteInput}
                  onChange={(e) => setNoteInput(e.target.value)}
                  placeholder="Add an internal note..."
                  className="flex-1 rounded-xl border border-slate-800 bg-slate-900 px-3 py-1.5 text-xs text-white"
                />
                <button
                  type="submit"
                  className="inline-flex items-center gap-1 rounded-xl border border-slate-700 bg-slate-800 px-3 py-1.5 text-xs text-white hover:bg-slate-700"
                >
                  <MessageSquarePlus className="h-3.5 w-3.5" />
                  Add
                </button>
              </form>
              <div className="mt-2 space-y-2">
                {notes.map((n) => (
                  <div key={n.id} className="rounded-xl border border-slate-800 bg-slate-900/70 p-2.5 text-xs">
                    <div className="font-semibold text-indigo-300">{n.author_name}</div>
                    <p className="mt-0.5 text-slate-200">{n.content}</p>
                  </div>
                ))}
              </div>
            </div>

            {/* Extracted Requirements */}
            <div>
              <span className="text-xs font-medium uppercase text-slate-400">
                Extracted Requirements
              </span>
              <pre className="mt-1.5 overflow-x-auto rounded-xl border border-slate-800 bg-slate-900 p-3 text-xs text-slate-300">
                {JSON.stringify(selectedLead.requirements_json, null, 2)}
              </pre>
            </div>

            {/* Activity Timeline */}
            <div>
              <span className="text-xs font-medium uppercase text-slate-400">
                Activity Timeline ({activities.length})
              </span>
              <div className="mt-2 space-y-1.5">
                {activities.map((a) => (
                  <div key={a.id} className="flex justify-between rounded-lg border border-slate-800/80 bg-slate-900/50 px-3 py-2 text-xs">
                    <span className="capitalize text-slate-200">{a.action.replace(/_/g, " ")}</span>
                    <span className="text-slate-500">{new Date(a.created_at).toLocaleString()}</span>
                  </div>
                ))}
              </div>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
