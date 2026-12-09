import {
  Code2,
  Cpu,
  Globe,
  ShoppingCart,
  Smartphone,
  Sparkles,
} from "lucide-react";
import { ChatWidget } from "../components/ChatWidget";
import { Navbar } from "../components/Navbar";
import { Footer } from "../components/Footer";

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
    <div className="flex min-h-screen flex-col bg-slate-950 text-slate-100">
      <Navbar />

      <main className="mx-auto grid w-full max-w-7xl flex-1 grid-cols-1 gap-8 px-4 py-8 sm:px-6 lg:grid-cols-12 lg:items-start lg:gap-10 lg:py-10">
        <div className="space-y-6 lg:col-span-6">
          <div className="inline-flex items-center gap-2 rounded-full border border-indigo-500/30 bg-indigo-500/10 px-3.5 py-1.5 text-xs font-medium text-indigo-300">
            <Sparkles className="h-3.5 w-3.5" />
            Powered by Gemini AI + Supabase PostgreSQL
          </div>

          <h1 className="text-3xl font-bold leading-tight tracking-tight text-white sm:text-4xl">
            Turn Software Enquiries Into Qualified Consultations Automatically
          </h1>

          <p className="text-base leading-relaxed text-slate-400">
            Tell our AI sales assistant what you want to build. DevLead AI
            understands your requirements, calculates project fit, and books a
            consultation directly into our engineering CRM.
          </p>

          <div className="grid grid-cols-1 gap-3.5 sm:grid-cols-2">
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

        <div className="min-w-0 lg:sticky lg:top-24 lg:col-span-6">
          <ChatWidget />
        </div>
      </main>

      <Footer />
    </div>
  );
}
