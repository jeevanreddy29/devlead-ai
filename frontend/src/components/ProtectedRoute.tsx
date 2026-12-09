import { Navigate } from "react-router-dom";
import { useAuth } from "../contexts/AuthContext";
import { supabase } from "../lib/supabase";

interface Props {
  requireStaff?: boolean;
  children: React.ReactNode;
}

export function ProtectedRoute({ requireStaff = false, children }: Props) {
  const { user, staffProfile, loading } = useAuth();

  if (loading) {
    return (
      <div className="flex min-h-screen items-center justify-center bg-slate-950 text-sm text-slate-400">
        Verifying session...
      </div>
    );
  }

  if (requireStaff) {
    if (!staffProfile) {
      return <Navigate to="/crm/login" replace />;
    }
    return <>{children}</>;
  }

  // Customer portal route
  if (supabase && !user) {
    return <Navigate to="/login" replace />;
  }

  return <>{children}</>;
}
