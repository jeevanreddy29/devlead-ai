import { Link } from "react-router-dom";
import {
  Bot,
  Code2,
  Cpu,
  Globe,
  LayoutDashboard,
  ShoppingCart,
  Smartphone,
  Sparkles,
} from "lucide-react";
import { ChatWidget } from "../components/ChatWidget";

const SERVICES = [
  {
    icon: Globe,
    title: "Websites & Portals",
    desc: "High-converting React & Next.js sites with SEO and CMS.",
  },
  {
    icon: ShoppingCart,
    title: "E-Commerce Platforms",
    desc: "Custom storefronts with Razorpay/Stripe, inventory, and orders.",
  },
  {
    icon: Smartphone,
    title: "Android & iOS Apps",
    desc: "Cross-platform mobile apps with real-time sync and push alerts.",
  },
  {
    icon: Cpu,
    title: "AI & LLM Agents",
    desc: "RAG chatbots, workflow automation, and Gemini-powered assistants.",
  },
  {
    icon: Code2,
    title: "Custom SaaS & Enterprise",
    desc: "Multi-tenant SaaS products, CRMs, and internal automation tools.",
  },
];

export function PublicWebsite() {
  return (
    <div className="min-h-screen bg-slate-950 text-slate-100">
      {/* Navbar */}
      <header className="sticky top-0 z-20 border-b border-slate-800/80 bg-slate-950/85 backdrop-blur">
        <div className="mx-auto flex max-w-7xl items-center justify-between px-6 py-4">
          <div className="flex items-center gap-2.5">
            <div className="flex h-9 w-9 items-center justify-center rounded-xl bg-indigo-600 text-white">
              <Bot className="h-5 w-5" />
            </div>
            <div>
              <span className="text-lg font-bold tracking-tight">DevLead AI</span>
              <span className="ml-2 hidden rounded bg-indigo-500/15 px-2 py-0.5 text-[11px] font-medium text-indigo-300 sm:inline">
                Virtual Sales Assistant
              </span>
            </div>
          </div>

          <div className="flex items-center gap-3">
            <Link
              to="/crm"
              className="inline-flex items-center gap-2 rounded-xl bg-indigo-600 px-4 py-2 text-sm font-medium text-white transition hover:bg-indigo-500"
            >
              <LayoutDashboard className="h-4 w-4" />
              Open CRM Dashboard
            </Link>
          </div>
        </div>
      </header>

      {/* Hero + Live AI Chat Widget */}
      <main className="mx-auto grid max-w-7xl grid-cols-1 gap-12 px-6 py-12 lg:grid-cols-12 lg:items-start lg:py-16">
        <div className="space-y-8 lg:col-span-6">
          <div className="inline-flex items-center gap-2 rounded-full border border-indigo-500/30 bg-indigo-500/10 px-3.5 py-1.5 text-xs font-medium text-indigo-300">
            <Sparkles className="h-3.5 w-3.5" />
            Powered by Gemini AI + Supabase PostgreSQL
          </div>

          <h1 className="text-4xl font-bold tracking-tight text-white sm:text-5xl">
            Turn Software Enquiries Into Qualified Consultations Automatically
          </h1>

          <p className="text-lg leading-relaxed text-slate-400">
            Tell our AI sales assistant what you want to build. DevLead AI
            understands your requirements, calculates project fit, and books a
            consultation directly into our engineering CRM.
          </p>

          <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
            {SERVICES.map((svc) => {
              const Icon = svc.icon;
              return (
                <div
                  key={svc.title}
                  className="rounded-xl border border-slate-800 bg-slate-900/60 p-4 transition hover:border-slate-700"
                >
                  <Icon className="mb-2.5 h-5 w-5 text-indigo-400" />
                  <h3 className="text-sm font-semibold text-white">{svc.title}</h3>
                  <p className="mt-1 text-xs leading-relaxed text-slate-400">
                    {svc.desc}
                  </p>
                </div>
              );
            })}
          </div>
        </div>

        <div className="lg:col-span-6">
          <ChatWidget />
        </div>
      </main>
    </div>
  );
}
