import { useState } from "react";
import { Search, X } from "lucide-react";
import type { Customer, Lead, LeadStatus, LeadTemperature } from "../../types/crm";

interface Props {
  leads: Lead[];
  customers: Customer[];
  selectedLead: Lead | null;
  onSelectLead: (lead: Lead | null) => void;
  onUpdateStatus: (leadId: string, status: LeadStatus) => Promise<void>;
}

export function LeadsTab({
  leads,
  customers,
  selectedLead,
  onSelectLead,
  onUpdateStatus,
}: Props) {
  const [search, setSearch] = useState("");
  const [tempFilter, setTempFilter] = useState<LeadTemperature | "all">("all");

  const customerMap = new Map(customers.map((c) => [c.id, c]));

  const filtered = leads.filter((lead) => {
    if (tempFilter !== "all" && lead.temperature !== tempFilter) return false;
    if (!search.trim()) return true;
    const cust = lead.customer_id ? customerMap.get(lead.customer_id) : undefined;
    const hay = `${lead.service_type} ${lead.budget_text || ""} ${cust?.full_name || ""} ${cust?.email || ""}`.toLowerCase();
    return hay.includes(search.toLowerCase());
  });

  return (
    <div className="space-y-4">
      {/* Filters */}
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
        <div className="flex gap-2">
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
              <th className="px-4 py-3">Timeline</th>
              <th className="px-4 py-3">Score</th>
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
                  <td className="px-4 py-3 text-slate-300">
                    {lead.timeline || "—"}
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
        <div className="fixed inset-y-0 right-0 z-40 w-full max-w-md overflow-y-auto border-l border-slate-800 bg-slate-950 p-6 shadow-2xl">
          <div className="flex items-center justify-between border-b border-slate-800 pb-4">
            <div>
              <h3 className="text-lg font-semibold capitalize text-white">
                {selectedLead.service_type.replace("_", " ")} Lead
              </h3>
              <p className="text-xs text-slate-400">ID: {selectedLead.id}</p>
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

            <div>
              <label className="text-xs font-medium uppercase text-slate-400">
                Pipeline Status
              </label>
              <select
                value={selectedLead.status}
                onChange={(e) =>
                  onUpdateStatus(selectedLead.id, e.target.value as LeadStatus)
                }
                className="mt-1.5 w-full rounded-xl border border-slate-800 bg-slate-900 px-3 py-2 text-sm text-white"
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
              <span className="text-xs font-medium uppercase text-slate-400">
                Extracted Requirements
              </span>
              <pre className="mt-1.5 overflow-x-auto rounded-xl border border-slate-800 bg-slate-900 p-3 text-xs text-slate-300">
                {JSON.stringify(selectedLead.requirements_json, null, 2)}
              </pre>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
