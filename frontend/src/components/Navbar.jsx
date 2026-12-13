import { NavLink } from "react-router-dom";
import { useAuth } from "../auth/AuthContext.jsx";

function Item({ to, children }) {
  return (
    <NavLink
      to={to}
      end
      className={({ isActive }) =>
        `rounded-lg px-3 py-2 text-sm font-medium ${isActive ? "bg-indigo-50 text-indigo-700" : "text-slate-600 hover:bg-slate-100"}`
      }
    >
      {children}
    </NavLink>
  );
}

export default function Navbar() {
  const { user, logout } = useAuth();

  return (
    <header className="border-b border-slate-200 bg-white">
      <nav className="mx-auto flex max-w-6xl flex-wrap items-center gap-2 px-4 py-3">
        <span className="mr-4 text-lg font-semibold tracking-tight text-indigo-700">Ticketly</span>
        {user && (
          <>
            <Item to="/">Events</Item>
            <Item to="/bookings">My bookings</Item>
            {user.role === "admin" && <Item to="/admin">Manage events</Item>}
            <div className="ml-auto flex items-center gap-3">
              <span className="text-sm text-slate-600">{user.name}</span>
              <button
                type="button"
                onClick={logout}
                className="rounded-lg px-3 py-2 text-sm font-medium text-slate-600 hover:bg-slate-100"
              >
                Log out
              </button>
            </div>
          </>
        )}
      </nav>
    </header>
  );
}
