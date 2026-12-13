import { Navigate, Outlet } from "react-router-dom";
import { useAuth } from "./AuthContext.jsx";

/** Pages inside this route need a logged-in user; visitors are sent to the login page. */
export function RequireAuth() {
  const { user, loading } = useAuth();
  if (loading) return <p className="p-6 text-slate-500">Loading…</p>;
  if (!user) return <Navigate to="/login" replace />;
  return <Outlet />;
}

/** Pages inside this route are for administrators only. */
export function RequireAdmin() {
  const { user } = useAuth();
  if (user?.role !== "admin") {
    return (
      <p role="alert" className="rounded-lg bg-amber-50 p-4 text-amber-900">
        This page is for administrators only.
      </p>
    );
  }
  return <Outlet />;
}
