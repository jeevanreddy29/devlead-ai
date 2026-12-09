import { Link } from "react-router-dom";
import { Code2, Cpu, Globe, Mail, Shield, ShoppingCart, Smartphone } from "lucide-react";
import { Navbar } from "../components/Navbar";
import { Footer } from "../components/Footer";

export function AboutPage() {
  return (
    <div className="flex min-h-screen flex-col bg-slate-950 text-slate-100">
      <Navbar />
      <main className="mx-auto max-w-4xl flex-1 space-y-6 px-6 py-14">
        <h1 className="text-3xl font-bold text-white">About DevLead AI Studio</h1>
        <p className="text-base leading-relaxed text-slate-300">
          DevLead AI is a software engineering studio and AI-powered sales automation platform built for modern web, mobile, SaaS, and AI/ML product teams.
        </p>
        <p className="text-sm leading-relaxed text-slate-400">
          Instead of making prospective clients wait days for a basic discovery call, our virtual sales assistant understands technical scope, qualifies budget and timeline transparently, and books engineering consultations directly into our CRM.
        </p>
      </main>
      <Footer />
    </div>
  );
}

export function ServicesPage() {
  const items = [
    { icon: Globe, title: "Websites & Web Portals", range: "₹30,000 – ₹1,20,000", desc: "Fast, SEO-ready React & Next.js sites with CMS and analytics." },
    { icon: ShoppingCart, title: "E-Commerce Platforms", range: "₹80,000 – ₹4,00,000+", desc: "Custom storefronts with Razorpay/Stripe, inventory, and order tracking." },
    { icon: Smartphone, title: "Android & iOS Apps", range: "₹1,50,000 – ₹8,00,000+", desc: "Cross-platform mobile apps with offline sync and push notifications." },
    { icon: Cpu, title: "AI & LLM Agents", range: "₹1,00,000 – ₹6,00,000+", desc: "Gemini-powered chatbots, RAG knowledge bases, and workflow automation." },
    { icon: Code2, title: "Custom SaaS & Enterprise", range: "₹2,00,000 – ₹15,00,000+", desc: "Multi-tenant SaaS products, dashboards, and internal tools." },
  ];

  return (
    <div className="flex min-h-screen flex-col bg-slate-950 text-slate-100">
      <Navbar />
      <main className="mx-auto max-w-6xl flex-1 space-y-8 px-6 py-14">
        <div>
          <h1 className="text-3xl font-bold text-white">Development Services</h1>
          <p className="mt-2 text-sm text-slate-400">
            Explore our core capabilities or chat with DevLead AI on the home page for a tailored estimate.
          </p>
        </div>
        <div className="grid grid-cols-1 gap-6 md:grid-cols-2 lg:grid-cols-3">
          {items.map((item) => {
            const Icon = item.icon;
            return (
              <div key={item.title} className="rounded-2xl border border-slate-800 bg-slate-900/70 p-6">
                <Icon className="mb-3 h-6 w-6 text-indigo-400" />
                <h2 className="text-lg font-semibold text-white">{item.title}</h2>
                <p className="mt-1 text-xs font-medium text-indigo-300">{item.range}</p>
                <p className="mt-3 text-sm text-slate-400">{item.desc}</p>
              </div>
            );
          })}
        </div>
        <Link
          to="/"
          className="inline-block rounded-xl bg-indigo-600 px-5 py-2.5 text-sm font-medium text-white hover:bg-indigo-500"
        >
          Discuss Your Project with DevLead AI →
        </Link>
      </main>
      <Footer />
    </div>
  );
}

export function ContactPage() {
  return (
    <div className="flex min-h-screen flex-col bg-slate-950 text-slate-100">
      <Navbar />
      <main className="mx-auto max-w-3xl flex-1 space-y-6 px-6 py-14">
        <div className="flex items-center gap-3">
          <Mail className="h-6 w-6 text-indigo-400" />
          <h1 className="text-3xl font-bold text-white">Contact Us</h1>
        </div>
        <p className="text-sm leading-relaxed text-slate-300">
          For fastest turnaround, start a conversation with our AI sales assistant on the home page to get qualified and pick a consultation slot immediately.
        </p>
        <div className="rounded-2xl border border-slate-800 bg-slate-900/70 p-6 text-sm text-slate-300 space-y-2">
          <p><strong>Email:</strong> sales@devlead.ai</p>
          <p><strong>Consultation Hours:</strong> Mon – Fri, 10:00 AM – 6:00 PM IST</p>
        </div>
      </main>
      <Footer />
    </div>
  );
}

export function PrivacyPage() {
  return (
    <div className="flex min-h-screen flex-col bg-slate-950 text-slate-100">
      <Navbar />
      <main className="mx-auto max-w-3xl flex-1 space-y-4 px-6 py-14 text-sm text-slate-300">
        <div className="flex items-center gap-2">
          <Shield className="h-5 w-5 text-indigo-400" />
          <h1 className="text-2xl font-bold text-white">Privacy Policy</h1>
        </div>
        <p>
          We collect project enquiry details, optional contact information, and explicit consent timestamps solely to evaluate your software requirements and schedule requested consultations.
        </p>
      </main>
      <Footer />
    </div>
  );
}

export function TermsPage() {
  return (
    <div className="flex min-h-screen flex-col bg-slate-950 text-slate-100">
      <Navbar />
      <main className="mx-auto max-w-3xl flex-1 space-y-4 px-6 py-14 text-sm text-slate-300">
        <h1 className="text-2xl font-bold text-white">Terms of Service</h1>
        <p>
          Automated budget and timeline ranges provided by DevLead AI are preliminary estimates. Final project scope, pricing, and delivery milestones are confirmed in a signed statement of work.
        </p>
      </main>
      <Footer />
    </div>
  );
}
