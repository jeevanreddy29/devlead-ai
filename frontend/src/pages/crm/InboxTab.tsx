import { useEffect, useState } from "react";
import { Send } from "lucide-react";
import { apiFetch } from "../../lib/api";
import type { ChatMessage, ConversationSummary } from "../../types/crm";

interface Props {
  conversations: ConversationSummary[];
  onRefresh: () => void;
}

export function InboxTab({ conversations, onRefresh }: Props) {
  const [selectedId, setSelectedId] = useState<string | null>(
    conversations[0]?.id ?? null
  );
  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [replyText, setReplyText] = useState("");

  useEffect(() => {
    if (!selectedId) return;
    apiFetch<ChatMessage[]>(`/api/v1/chat/history/${selectedId}`)
      .then(setMessages)
      .catch(() => setMessages([]));
  }, [selectedId]);

  async function handleStaffReply(e: React.FormEvent) {
    e.preventDefault();
    if (!selectedId || !replyText.trim()) return;
    await apiFetch(`/api/v1/conversations/${selectedId}/reply`, {
      method: "POST",
      body: JSON.stringify({ message: replyText }),
    });
    setReplyText("");
    const updated = await apiFetch<ChatMessage[]>(`/api/v1/chat/history/${selectedId}`);
    setMessages(updated);
    onRefresh();
  }

  return (
    <div className="grid h-[620px] grid-cols-1 overflow-hidden rounded-2xl border border-slate-800 bg-slate-900/70 lg:grid-cols-12">
      {/* Thread list */}
      <div className="border-b border-slate-800 lg:col-span-4 lg:border-b-0 lg:border-r">
        <div className="border-b border-slate-800 px-4 py-3 text-xs font-semibold uppercase text-slate-400">
          AI & Visitor Conversations ({conversations.length})
        </div>
        <div className="divide-y divide-slate-800/80 overflow-y-auto">
          {conversations.map((conv) => (
            <button
              key={conv.id}
              onClick={() => setSelectedId(conv.id)}
              className={`w-full px-4 py-3 text-left transition ${
                selectedId === conv.id ? "bg-indigo-600/15" : "hover:bg-slate-800/40"
              }`}
            >
              <div className="flex items-center justify-between">
                <span className="text-sm font-medium text-white">
                  {conv.customer?.full_name || "Website Visitor"}
                </span>
                <span className="rounded bg-slate-800 px-2 py-0.5 text-[10px] uppercase text-slate-300">
                  {conv.lead?.temperature || conv.status}
                </span>
              </div>
              <p className="mt-1 truncate text-xs text-slate-400">
                {conv.last_message || "No messages"}
              </p>
            </button>
          ))}
        </div>
      </div>

      {/* Transcript + Staff Takeover */}
      <div className="flex flex-col lg:col-span-8">
        <div className="flex-1 space-y-3 overflow-y-auto p-4">
          {messages.map((m) => (
            <div
              key={m.id}
              className={`flex flex-col ${
                m.sender_type === "visitor" ? "items-start" : "items-end"
              }`}
            >
              <span className="mb-1 text-[10px] uppercase text-slate-500">
                {m.sender_type}
              </span>
              <div
                className={`max-w-[80%] rounded-2xl px-4 py-2.5 text-sm ${
                  m.sender_type === "visitor"
                    ? "border border-slate-800 bg-slate-950 text-slate-200"
                    : m.sender_type === "staff"
                    ? "bg-emerald-600 text-white"
                    : "bg-indigo-600 text-white"
                }`}
              >
                {m.content}
              </div>
            </div>
          ))}
        </div>
        <form
          onSubmit={handleStaffReply}
          className="flex gap-2 border-t border-slate-800 bg-slate-950/60 p-3"
        >
          <input
            type="text"
            value={replyText}
            onChange={(e) => setReplyText(e.target.value)}
            placeholder="Send a manual staff reply (takes over from AI)..."
            className="flex-1 rounded-xl border border-slate-800 bg-slate-900 px-3 py-2 text-sm text-white placeholder-slate-500 focus:border-indigo-500 focus:outline-none"
          />
          <button
            type="submit"
            className="inline-flex items-center gap-1.5 rounded-xl bg-indigo-600 px-4 py-2 text-sm font-medium text-white hover:bg-indigo-500"
          >
            <Send className="h-4 w-4" />
            Reply
          </button>
        </form>
      </div>
    </div>
  );
}
