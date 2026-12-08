import { CalendarCheck, Flame, TrendingUp, Users } from "lucide-react";
import type { AnalyticsSummary, Lead } from "../../types/crm";

interface Props {
  analytics: AnalyticsSummary | null;
  leads: Lead[];
  onSelectLead: (lead: Lead) => void;
}

export function DashboardTab({ analytics, leads, onSelectLead }: Props) {
  const kpis = [
    {
      label: "Total Leads",
      value: analytics?.total_leads ?? leads.length,
      icon: Users,
      accent: "text-indigo-400 bg-indigo-500/10",
    },
    {
      label: "Hot Leads",
      value: analytics?.hot_leads ?? 0,
      icon: Flame,
      accent: "text-rose-400 bg-rose-500/10",
    },
    {
      label: "Appointments",
      value: analytics?.scheduled_appointments ?? 0,
      icon: CalendarCheck,
      accent: "text-emerald-400 bg-emerald-500/10",
    },
    {
      label: "Booking Rate",
      value: `${analytics?.booking_conversion_rate ?? 0}%`,
      icon: TrendingUp,
      accent: "text-amber-400 bg-amber-500/10",
    },
  ];

  return (
    <div className="space-y-6">
      <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-4">
        {kpis.map((kpi) => {
          const Icon = kpi.icon;
          return (
            <div
              key={kpi.label}
              className="rounded-2xl border border-slate-800 bg-slate-900/70 p-5"
            >
              <div className="flex items-center justify-between">
                <span className="text-xs font-medium uppercase tracking-wider text-slate-400">
                  {kpi.label}
                </span>
                <div className={`rounded-xl p-2 ${kpi.accent}`}>
                  <Icon className="h-4 w-4" />
                </div>
              </div>
              <div className="mt-3 text-3xl font-bold text-white">{kpi.value}</div>
            </div>
          );
        })}
      </div>

      <div className="grid grid-cols-1 gap-6 lg:grid-cols-12">
        <div className="rounded-2xl border border-slate-800 bg-slate-900/70 p-5 lg:col-span-7">
          <h2 className="mb-4 text-sm font-semibold text-white">Top Qualified Leads</h2>
          <div className="space-y-3">
            {leads.slice(0, 5).map((lead) => (
              <button
                key={lead.id}
                onClick={() => onSelectLead(lead)}
                className="flex w-full items-center justify-between rounded-xl border border-slate-800 bg-slate-950/60 px-4 py-3 text-left transition hover:border-indigo-500/50"
              >
                <div>
                  <p className="text-sm font-medium capitalize text-white">
                    {lead.service_type.replace("_", " ")}
                  </p>
                  <p className="text-xs text-slate-400">
                    Budget: {lead.budget_text || "Not specified"} · Timeline:{" "}
                    {lead.timeline || "TBD"}
                  </p>
                </div>
                <div className="flex items-center gap-3">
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
                </div>
              </button>
            ))}
          </div>
        </div>

        <div className="rounded-2xl border border-slate-800 bg-slate-900/70 p-5 lg:col-span-5">
          <h2 className="mb-4 text-sm font-semibold text-white">Recent CRM Activity</h2>
          <div className="space-y-3">
            {(analytics?.recent_activities ?? []).map((act) => (
              <div
                key={act.id}
                className="rounded-xl border border-slate-800/80 bg-slate-950/60 px-3.5 py-2.5 text-xs"
              >
                <div className="flex items-center justify-between text-slate-300">
                  <span className="font-medium capitalize">
                    {act.action.replace(/_/g, " ")}
                  </span>
                  <span className="rounded bg-slate-800 px-1.5 py-0.5 text-[10px] uppercase text-slate-400">
                    {act.actor_type}
                  </span>
                </div>
                <p className="mt-1 text-slate-500">
                  {new Date(act.created_at).toLocaleString()}
                </p>
              </div>
            ))}
          </div>
        </div>
      </div>
    </div>
  );
}
