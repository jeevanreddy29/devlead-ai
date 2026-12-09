import { BarChart3 } from "lucide-react";
import type { AnalyticsSummary } from "../../types/crm";

interface Props {
  analytics: AnalyticsSummary | null;
}

export function AnalyticsTab({ analytics }: Props) {
  if (!analytics) {
    return (
      <div className="rounded-2xl border border-slate-800 bg-slate-900/70 p-8 text-center">
        <BarChart3 className="mx-auto mb-3 h-8 w-8 text-slate-500" />
        <h3 className="text-sm font-semibold text-white">Analytics Unavailable</h3>
        <p className="mt-1 text-xs text-slate-400">
          Sign in or refresh once leads are recorded to view pipeline metrics.
        </p>
      </div>
    );
  }

  const services = Object.entries(analytics.by_service);
  const maxServiceCount = Math.max(1, ...services.map(([, v]) => v));

  return (
    <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
      <div className="rounded-2xl border border-slate-800 bg-slate-900/70 p-6">
        <h2 className="text-sm font-semibold text-white">
          Lead Temperature Breakdown
        </h2>
        <p className="mt-1 text-xs text-slate-400">
          Average Lead Score: <strong className="text-white">{analytics.average_lead_score}/100</strong>
        </p>
        <div className="mt-5 grid grid-cols-3 gap-4 text-center">
          <div className="rounded-xl border border-rose-500/30 bg-rose-500/10 p-4">
            <div className="text-2xl font-bold text-rose-300">{analytics.hot_leads}</div>
            <div className="mt-1 text-xs uppercase text-rose-200/80">Hot</div>
          </div>
          <div className="rounded-xl border border-amber-500/30 bg-amber-500/10 p-4">
            <div className="text-2xl font-bold text-amber-300">{analytics.warm_leads}</div>
            <div className="mt-1 text-xs uppercase text-amber-200/80">Warm</div>
          </div>
          <div className="rounded-xl border border-sky-500/30 bg-sky-500/10 p-4">
            <div className="text-2xl font-bold text-sky-300">{analytics.cold_leads}</div>
            <div className="mt-1 text-xs uppercase text-sky-200/80">Cold</div>
          </div>
        </div>
      </div>

      <div className="rounded-2xl border border-slate-800 bg-slate-900/70 p-6">
        <h2 className="mb-4 text-sm font-semibold text-white">
          Enquiries by Service Category
        </h2>
        {services.length === 0 ? (
          <p className="text-xs text-slate-400">No service enquiries recorded yet.</p>
        ) : (
          <div className="space-y-3">
            {services.map(([svc, count]) => (
              <div key={svc}>
                <div className="mb-1 flex justify-between text-xs">
                  <span className="capitalize text-slate-300">{svc.replace("_", " ")}</span>
                  <span className="font-semibold text-white">{count}</span>
                </div>
                <div className="h-2 overflow-hidden rounded-full bg-slate-800">
                  <div
                    className="h-full rounded-full bg-indigo-500"
                    style={{ width: `${(count / maxServiceCount) * 100}%` }}
                  />
                </div>
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  );
}
