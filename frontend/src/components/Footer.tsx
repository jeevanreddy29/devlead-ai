import { Link } from "react-router-dom";

export function Footer() {
  return (
    <footer className="border-t border-slate-800/80 bg-slate-950 py-8 text-xs text-slate-400">
      <div className="mx-auto flex max-w-7xl flex-wrap items-center justify-between gap-4 px-6">
        <p>© {new Date().getFullYear()} DevLead AI Studio. Built with FastAPI, Gemini & Supabase.</p>
        <div className="flex flex-wrap gap-5">
          <Link to="/services" className="hover:text-white">Services</Link>
          <Link to="/about" className="hover:text-white">About</Link>
          <Link to="/contact" className="hover:text-white">Contact</Link>
          <Link to="/privacy" className="hover:text-white">Privacy</Link>
          <Link to="/terms" className="hover:text-white">Terms</Link>
          <Link to="/crm/login" className="text-indigo-400 hover:text-indigo-300">Staff Login</Link>
        </div>
      </div>
    </footer>
  );
}
