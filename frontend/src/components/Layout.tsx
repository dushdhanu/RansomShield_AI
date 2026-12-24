import { useEffect, useState } from "react";
import { NavLink, Outlet } from "react-router-dom";
import {
  Activity,
  AlertTriangle,
  BookOpen,
  CheckCircle2,
  ClipboardCheck,
  LayoutDashboard,
  LifeBuoy,
  LogIn,
  Shield,
  ShieldCheck,
  Users,
} from "lucide-react";

import { fetchHealth, type HealthResponse } from "../lib/api";

const navItems = [
  { to: "/", label: "Dashboard", icon: LayoutDashboard, end: true },
  { to: "/assessment", label: "Risk Assessment", icon: ClipboardCheck },
  { to: "/awareness", label: "Employee Awareness", icon: BookOpen },
  { to: "/prevention", label: "Prevention Guide", icon: ShieldCheck },
  { to: "/recovery", label: "Recovery Playbook", icon: LifeBuoy },
  { to: "/admin", label: "Administration", icon: Users },
];

export default function Layout() {
  const [health, setHealth] = useState<HealthResponse | null>(null);
  const [offline, setOffline] = useState(false);

  useEffect(() => {
    let active = true;
    fetchHealth()
      .then((data) => {
        if (active) {
          setHealth(data);
          setOffline(false);
        }
      })
      .catch(() => {
        if (active) {
          setOffline(true);
        }
      });
    return () => {
      active = false;
    };
  }, []);

  return (
    <div className="min-h-screen bg-slate-950 text-slate-100 flex flex-col md:flex-row">
      <aside className="w-full md:w-64 border-b md:border-b-0 md:border-r border-slate-800 bg-slate-900/70 flex flex-col">
        <div className="p-5 border-b border-slate-800 flex items-center gap-3">
          <div className="rounded-xl bg-emerald-500/15 p-2.5 text-emerald-400">
            <Shield className="h-6 w-6" />
          </div>
          <div>
            <p className="font-bold tracking-tight text-white">
              RansomShield AI
            </p>
            <p className="text-xs text-slate-400">Prototype Workspace</p>
          </div>
        </div>

        <nav className="flex-1 p-3 space-y-1">
          {navItems.map(({ to, label, icon: Icon, end }) => (
            <NavLink
              key={to}
              to={to}
              end={end}
              className={({ isActive }) =>
                `flex items-center gap-3 rounded-lg px-3 py-2 text-sm font-medium transition-colors ${
                  isActive
                    ? "bg-emerald-500/15 text-emerald-300"
                    : "text-slate-300 hover:bg-slate-800/80 hover:text-white"
                }`
              }
            >
              <Icon className="h-4 w-4 shrink-0" />
              <span>{label}</span>
            </NavLink>
          ))}
        </nav>

        <div className="p-4 border-t border-slate-800 space-y-3">
          <div className="rounded-lg border border-slate-800 bg-slate-950/70 px-3 py-2 flex items-center justify-between">
            <span className="flex items-center gap-1.5 text-xs text-slate-400">
              <Activity className="h-3.5 w-3.5 text-sky-400" />
              API
            </span>
            {health ? (
              <span className="inline-flex items-center gap-1 text-xs font-medium text-emerald-300">
                <CheckCircle2 className="h-3.5 w-3.5" />
                Online ({health.version})
              </span>
            ) : offline ? (
              <span className="inline-flex items-center gap-1 text-xs font-medium text-amber-300">
                <AlertTriangle className="h-3.5 w-3.5" />
                Offline
              </span>
            ) : (
              <span className="text-xs text-slate-500">Checking...</span>
            )}
          </div>

          <NavLink
            to="/login"
            className="flex items-center justify-center gap-2 rounded-lg border border-slate-700 px-3 py-2 text-xs font-medium text-slate-300 hover:bg-slate-800 hover:text-white transition-colors"
          >
            <LogIn className="h-3.5 w-3.5" />
            Sign In Page
          </NavLink>
        </div>
      </aside>

      <main className="flex-1 p-6 md:p-8 overflow-y-auto">
        <div className="mx-auto max-w-5xl">
          <Outlet />
        </div>
      </main>
    </div>
  );
}
