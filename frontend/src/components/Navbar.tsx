import { Link, useLocation } from "react-router-dom";
import { Bot, LayoutDashboard, LogIn, UserCheck } from "lucide-react";
import { useAuth } from "../contexts/AuthContext";

export function Navbar() {
  const { user, staffProfile } = useAuth();
  const location = useLocation();

  const navLink = (to: string, label: string) => {
    const active = location.pathname === to;
    return (
      <Link
        to={to}
        className={`text-sm font-medium transition ${
          active ? "text-white" : "text-slate-400 hover:text-white"
        }`}
      >
        {label}
      </Link>
    );
  };

  return (
    <header className="sticky top-0 z-20 border-b border-slate-800/80 bg-slate-950/90 backdrop-blur">
      <div className="mx-auto flex max-w-7xl flex-wrap items-center justify-between gap-4 px-6 py-4">
        <Link to="/" className="flex items-center gap-2.5">
          <div className="flex h-9 w-9 items-center justify-center rounded-xl bg-indigo-600 text-white">
            <Bot className="h-5 w-5" />
          </div>
          <div>
            <span className="text-lg font-bold tracking-tight text-white">
              DevLead AI
            </span>
            <span className="ml-2 hidden rounded bg-indigo-500/15 px-2 py-0.5 text-[11px] font-medium text-indigo-300 sm:inline">
              Virtual Sales Assistant
            </span>
          </div>
        </Link>

        <nav className="hidden items-center gap-6 md:flex">
          {navLink("/", "Home")}
          {navLink("/services", "Services")}
          {navLink("/about", "About")}
          {navLink("/contact", "Contact")}
        </nav>

        <div className="flex items-center gap-2.5">
          {user ? (
            <Link
              to="/portal"
              className="inline-flex items-center gap-1.5 rounded-xl border border-slate-700 bg-slate-900 px-3.5 py-2 text-xs font-medium text-slate-200 hover:bg-slate-800"
            >
              <UserCheck className="h-4 w-4 text-emerald-400" />
              My Enquiries
            </Link>
          ) : (
            <Link
              to="/login"
              className="inline-flex items-center gap-1.5 rounded-xl border border-slate-700 bg-slate-900 px-3.5 py-2 text-xs font-medium text-slate-200 hover:bg-slate-800"
            >
              <LogIn className="h-4 w-4" />
              Customer Login
            </Link>
          )}

          <Link
            to={staffProfile ? "/crm" : "/crm/login"}
            className="inline-flex items-center gap-1.5 rounded-xl bg-indigo-600 px-3.5 py-2 text-xs font-medium text-white transition hover:bg-indigo-500"
          >
            <LayoutDashboard className="h-4 w-4" />
            CRM
          </Link>
        </div>
      </div>
    </header>
  );
}
