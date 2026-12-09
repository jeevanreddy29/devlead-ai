import { Calendar, ExternalLink } from "lucide-react";
import type { Appointment } from "../../types/crm";

interface Props {
  appointments: Appointment[];
  onUpdateStatus: (id: string, status: Appointment["status"]) => Promise<void>;
}

export function AppointmentsTab({ appointments, onUpdateStatus }: Props) {
  if (appointments.length === 0) {
    return (
      <div className="rounded-2xl border border-slate-800 bg-slate-900/70 p-8 text-center">
        <Calendar className="mx-auto mb-3 h-8 w-8 text-slate-500" />
        <h3 className="text-sm font-semibold text-white">No Consultations Scheduled</h3>
        <p className="mt-1 text-xs text-slate-400">
          When a qualified visitor books a consultation from the AI chat widget, it will appear here.
        </p>
      </div>
    );
  }

  return (
    <div className="space-y-4">
      {appointments.map((appt) => (
        <div
          key={appt.id}
          className="flex flex-wrap items-center justify-between gap-4 rounded-2xl border border-slate-800 bg-slate-900/70 p-5"
        >
          <div className="flex items-start gap-3.5">
            <div className="rounded-xl bg-indigo-500/15 p-2.5 text-indigo-400">
              <Calendar className="h-5 w-5" />
            </div>
            <div>
              <h3 className="text-sm font-semibold text-white">
                {new Date(appt.scheduled_at).toLocaleString()} ({appt.duration_mins} mins)
              </h3>
              <p className="mt-0.5 text-xs text-slate-400">
                {appt.notes || "Consultation Call"}
              </p>
              {appt.meeting_link && (
                <a
                  href={appt.meeting_link}
                  target="_blank"
                  rel="noreferrer"
                  className="mt-1.5 inline-flex items-center gap-1 text-xs text-indigo-400 hover:underline"
                >
                  {appt.meeting_link}
                  <ExternalLink className="h-3 w-3" />
                </a>
              )}
            </div>
          </div>

          <select
            value={appt.status}
            onChange={(e) =>
              onUpdateStatus(appt.id, e.target.value as Appointment["status"])
            }
            className="rounded-xl border border-slate-800 bg-slate-950 px-3 py-2 text-xs font-medium uppercase text-white"
          >
            {["scheduled", "completed", "cancelled", "no_show"].map((s) => (
              <option key={s} value={s}>
                {s.replace("_", " ")}
              </option>
            ))}
          </select>
        </div>
      ))}
    </div>
  );
}
