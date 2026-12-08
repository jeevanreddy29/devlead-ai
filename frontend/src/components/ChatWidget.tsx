import { useEffect, useRef, useState } from "react";
import { Bot, Calendar, CheckCircle2, Send, Sparkles, User } from "lucide-react";
import { apiFetch } from "../lib/api";
import type { ChatMessageResponse, SlotOption } from "../types/crm";

interface UIMessage {
  id: string;
  sender: "visitor" | "ai";
  text: string;
}

const QUICK_PROMPTS = [
  "I need an e-commerce website for my clothing business. Budget is ₹1,50,000 and timeline is 6 weeks.",
  "We want an Android & iOS mobile app. Budget ₹5 lakhs, launching in 3 months.",
  "I want an AI chatbot for my clinic website, haven't decided on budget yet.",
];

function getVisitorToken(): string {
  const key = "devlead_visitor_token";
  let token = localStorage.getItem(key);
  if (!token) {
    token = `vis-${crypto.randomUUID()}`;
    localStorage.setItem(key, token);
  }
  return token;
}

export function ChatWidget() {
  const [messages, setMessages] = useState<UIMessage[]>([
    {
      id: "welcome",
      sender: "ai",
      text: "Hi! I'm DevLead AI. Tell me about the website, mobile app, e-commerce store, or AI solution you're looking to build!",
    },
  ]);
  const [input, setInput] = useState("");
  const [loading, setLoading] = useState(false);
  const [conversationId, setConversationId] = useState<string | null>(null);
  const [lastResult, setLastResult] = useState<ChatMessageResponse | null>(null);
  const [slots, setSlots] = useState<SlotOption[]>([]);
  const [bookedSlot, setBookedSlot] = useState<string | null>(null);
  const bottomRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages, slots, bookedSlot]);

  async function sendMessage(text: string) {
    const trimmed = text.trim();
    if (!trimmed || loading) return;

    setMessages((prev) => [
      ...prev,
      { id: crypto.randomUUID(), sender: "visitor", text: trimmed },
    ]);
    setInput("");
    setLoading(true);

    try {
      const res = await apiFetch<ChatMessageResponse>("/api/v1/chat/message", {
        method: "POST",
        body: JSON.stringify({
          visitor_token: getVisitorToken(),
          conversation_id: conversationId,
          message: trimmed,
        }),
      });
      setConversationId(res.conversation_id);
      setLastResult(res);
      setMessages((prev) => [
        ...prev,
        { id: crypto.randomUUID(), sender: "ai", text: res.reply },
      ]);

      if (res.offer_booking && slots.length === 0 && !bookedSlot) {
        const available = await apiFetch<SlotOption[]>("/api/v1/appointments/slots?days=2");
        setSlots(available.slice(0, 4));
      }
    } catch (err) {
      setMessages((prev) => [
        ...prev,
        {
          id: crypto.randomUUID(),
          sender: "ai",
          text:
            err instanceof Error
              ? `Connection issue: ${err.message}`
              : "Unable to reach DevLead AI backend.",
        },
      ]);
    } finally {
      setLoading(false);
    }
  }

  async function handleBookSlot(slot: SlotOption) {
    if (!lastResult) return;
    try {
      await apiFetch("/api/v1/appointments/book", {
        method: "POST",
        body: JSON.stringify({
          lead_id: lastResult.lead_id,
          scheduled_at: slot.scheduled_at,
          duration_mins: 30,
          notes: `Booked via DevLead AI Chat (${lastResult.extracted.service_type})`,
        }),
      });
      setBookedSlot(slot.label);
      setSlots([]);
      setMessages((prev) => [
        ...prev,
        {
          id: crypto.randomUUID(),
          sender: "ai",
          text: `Your free 30-minute consultation is confirmed for ${slot.label}! Our engineering lead will see you then.`,
        },
      ]);
    } catch (err) {
      setMessages((prev) => [
        ...prev,
        {
          id: crypto.randomUUID(),
          sender: "ai",
          text: err instanceof Error ? err.message : "Could not book that slot.",
        },
      ]);
    }
  }

  const tempBadgeColor =
    lastResult?.qualification.temperature === "hot"
      ? "bg-rose-500/20 text-rose-300 border-rose-500/40"
      : lastResult?.qualification.temperature === "warm"
      ? "bg-amber-500/20 text-amber-300 border-amber-500/40"
      : "bg-sky-500/20 text-sky-300 border-sky-500/40";

  return (
    <div className="flex h-[600px] flex-col overflow-hidden rounded-2xl border border-slate-800 bg-slate-900 shadow-2xl">
      {/* Header */}
      <div className="flex items-center justify-between border-b border-slate-800 bg-slate-900/90 px-5 py-3.5">
        <div className="flex items-center gap-3">
          <div className="flex h-9 w-9 items-center justify-center rounded-xl bg-indigo-600 text-white">
            <Bot className="h-5 w-5" />
          </div>
          <div>
            <h3 className="text-sm font-semibold text-white">DevLead AI Assistant</h3>
            <p className="text-xs text-emerald-400">Online · Instant Qualification</p>
          </div>
        </div>
        {lastResult && (
          <div className={`flex items-center gap-2 rounded-full border px-3 py-1 text-xs font-medium ${tempBadgeColor}`}>
            <Sparkles className="h-3.5 w-3.5" />
            <span className="uppercase">{lastResult.qualification.temperature}</span>
            <span>· {lastResult.qualification.score}/100</span>
          </div>
        )}
      </div>

      {/* Live Extraction Bar */}
      {lastResult && (
        <div className="flex flex-wrap gap-2 border-b border-slate-800/80 bg-slate-950/60 px-4 py-2 text-xs text-slate-300">
          <span className="rounded bg-slate-800 px-2 py-0.5">
            Service: <strong className="text-white">{lastResult.extracted.service_type}</strong>
          </span>
          {lastResult.extracted.budget_text && (
            <span className="rounded bg-slate-800 px-2 py-0.5">
              Budget: <strong className="text-white">{lastResult.extracted.budget_text}</strong>
            </span>
          )}
          {lastResult.extracted.timeline && (
            <span className="rounded bg-slate-800 px-2 py-0.5">
              Timeline: <strong className="text-white">{lastResult.extracted.timeline}</strong>
            </span>
          )}
        </div>
      )}

      {/* Messages */}
      <div className="flex-1 space-y-4 overflow-y-auto p-4">
        {messages.map((m) => (
          <div
            key={m.id}
            className={`flex items-start gap-2.5 ${
              m.sender === "visitor" ? "flex-row-reverse" : ""
            }`}
          >
            <div
              className={`flex h-7 w-7 shrink-0 items-center justify-center rounded-full ${
                m.sender === "visitor"
                  ? "bg-slate-700 text-slate-200"
                  : "bg-indigo-600/20 text-indigo-400"
              }`}
            >
              {m.sender === "visitor" ? (
                <User className="h-4 w-4" />
              ) : (
                <Bot className="h-4 w-4" />
              )}
            </div>
            <div
              className={`max-w-[80%] rounded-2xl px-4 py-2.5 text-sm leading-relaxed ${
                m.sender === "visitor"
                  ? "bg-indigo-600 text-white"
                  : "border border-slate-800 bg-slate-950 text-slate-200"
              }`}
            >
              {m.text}
            </div>
          </div>
        ))}

        {loading && (
          <div className="flex items-center gap-2 text-xs text-slate-400">
            <Bot className="h-4 w-4 animate-pulse text-indigo-400" />
            DevLead AI is analyzing requirements...
          </div>
        )}

        {/* Consultation Slot Picker */}
        {slots.length > 0 && !bookedSlot && (
          <div className="rounded-xl border border-indigo-500/30 bg-indigo-500/10 p-3.5">
            <div className="mb-2 flex items-center gap-2 text-xs font-semibold text-indigo-300">
              <Calendar className="h-4 w-4" />
              Select a Free 30-Min Consultation Slot
            </div>
            <div className="grid grid-cols-1 gap-2 sm:grid-cols-2">
              {slots.map((slot) => (
                <button
                  key={slot.scheduled_at}
                  onClick={() => handleBookSlot(slot)}
                  className="rounded-lg border border-indigo-500/30 bg-slate-900 px-3 py-2 text-left text-xs text-slate-200 transition hover:border-indigo-400 hover:bg-indigo-600/20"
                >
                  {slot.label}
                </button>
              ))}
            </div>
          </div>
        )}

        {bookedSlot && (
          <div className="flex items-center gap-2 rounded-xl border border-emerald-500/30 bg-emerald-500/10 px-4 py-2.5 text-xs text-emerald-300">
            <CheckCircle2 className="h-4 w-4 shrink-0" />
            Consultation booked for {bookedSlot}
          </div>
        )}

        <div ref={bottomRef} />
      </div>

      {/* Quick Prompts */}
      {messages.length <= 2 && (
        <div className="flex gap-2 overflow-x-auto border-t border-slate-800/80 px-4 py-2">
          {QUICK_PROMPTS.map((q) => (
            <button
              key={q}
              onClick={() => sendMessage(q)}
              className="shrink-0 rounded-full border border-slate-700 bg-slate-800/70 px-3 py-1 text-xs text-slate-300 hover:border-indigo-500 hover:text-white"
            >
              {q.slice(0, 48)}...
            </button>
          ))}
        </div>
      )}

      {/* Input */}
      <form
        onSubmit={(e) => {
          e.preventDefault();
          sendMessage(input);
        }}
        className="flex items-center gap-2 border-t border-slate-800 bg-slate-950/60 p-3"
      >
        <input
          type="text"
          value={input}
          onChange={(e) => setInput(e.target.value)}
          placeholder="Describe your website, app, budget, or timeline..."
          className="flex-1 rounded-xl border border-slate-800 bg-slate-900 px-4 py-2.5 text-sm text-white placeholder-slate-500 focus:border-indigo-500 focus:outline-none"
        />
        <button
          type="submit"
          disabled={loading || !input.trim()}
          className="inline-flex h-10 w-10 items-center justify-center rounded-xl bg-indigo-600 text-white transition hover:bg-indigo-500 disabled:opacity-40"
        >
          <Send className="h-4 w-4" />
        </button>
      </form>
    </div>
  );
}
