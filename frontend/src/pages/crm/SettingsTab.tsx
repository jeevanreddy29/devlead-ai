import { useState } from "react";
import { Save } from "lucide-react";
import type { CompanySettings } from "../../types/crm";

interface Props {
  settings: CompanySettings | null;
  onSave: (updates: Partial<CompanySettings>) => Promise<void>;
}

export function SettingsTab({ settings, onSave }: Props) {
  const [companyName, setCompanyName] = useState(settings?.company_name ?? "DevLead Studio");
  const [hotThreshold, setHotThreshold] = useState(settings?.hot_score_threshold ?? 70);
  const [warmThreshold, setWarmThreshold] = useState(settings?.warm_score_threshold ?? 40);
  const [autoSend, setAutoSend] = useState(settings?.auto_send_followups ?? false);
  const [saved, setSaved] = useState(false);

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
          className="inline-flex items-center gap-2 rounded-xl bg-indigo-600 px-4 py-2 text-sm font-medium text-white hover:bg-indigo-500"
        >
          <Save className="h-4 w-4" />
          {saved ? "Saved!" : "Save Settings"}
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
    </div>
  );
}
