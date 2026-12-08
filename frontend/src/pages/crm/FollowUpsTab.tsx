import { Send, Sparkles } from "lucide-react";
import type { FollowUp, Lead } from "../../types/crm";

interface Props {
  followUps: FollowUp[];
  leads: Lead[];
  onDraft: (leadId: string) => Promise<void>;
  onSend: (followupId: string) => Promise<void>;
}

export function FollowUpsTab({ followUps, leads, onDraft, onSend }: Props) {
  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3 rounded-2xl border border-slate-800 bg-slate-900/70 p-4">
        <div>
          <h2 className="text-sm font-semibold text-white">
            AI Follow-Up Automation
          </h2>
          <p className="text-xs text-slate-400">
            Generate personalized follow-up drafts for Warm/Cold leads and send with one click.
          </p>
        </div>
        <div className="flex flex-wrap gap-2">
          {leads.slice(0, 3).map((lead) => (
            <button
              key={lead.id}
              onClick={() => onDraft(lead.id)}
              className="inline-flex items-center gap-1.5 rounded-xl border border-indigo-500/40 bg-indigo-500/10 px-3 py-1.5 text-xs font-medium text-indigo-300 hover:bg-indigo-500/20"
            >
              <Sparkles className="h-3.5 w-3.5" />
              Draft for {lead.service_type.replace("_", " ")}
            </button>
          ))}
        </div>
      </div>

      <div className="space-y-4">
        {followUps.map((f) => (
          <div
            key={f.id}
            className="rounded-2xl border border-slate-800 bg-slate-900/70 p-5"
          >
            <div className="flex flex-wrap items-center justify-between gap-2">
              <div>
                <h3 className="text-sm font-semibold text-white">
                  {f.subject || "Follow-up Message"}
                </h3>
                <p className="text-xs text-slate-400">
                  Channel: {f.channel.toUpperCase()} · Created{" "}
                  {new Date(f.created_at).toLocaleString()}
                </p>
              </div>
              <div className="flex items-center gap-2">
                <span
                  className={`rounded-full px-2.5 py-0.5 text-xs font-medium uppercase ${
                    f.status === "sent"
                      ? "bg-emerald-500/20 text-emerald-300"
                      : "bg-amber-500/20 text-amber-300"
                  }`}
                >
                  {f.status}
                </span>
                {f.status !== "sent" && (
                  <button
                    onClick={() => onSend(f.id)}
                    className="inline-flex items-center gap-1.5 rounded-xl bg-indigo-600 px-3 py-1.5 text-xs font-medium text-white hover:bg-indigo-500"
                  >
                    <Send className="h-3.5 w-3.5" />
                    Approve & Send
                  </button>
                )}
              </div>
            </div>
            <pre className="mt-3 whitespace-pre-wrap rounded-xl border border-slate-800 bg-slate-950/70 p-3.5 font-sans text-xs leading-relaxed text-slate-300">
              {f.message_body}
            </pre>
          </div>
        ))}
      </div>
    </div>
  );
}
