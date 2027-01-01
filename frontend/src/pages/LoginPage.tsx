import { useState, type FormEvent } from "react";
import { Link, Navigate, useLocation, useNavigate } from "react-router-dom";
import {
  AlertCircle,
  Eye,
  EyeOff,
  LogIn,
  Shield,
  ShieldCheck,
  Sparkles,
  User as UserIcon,
  Users,
} from "lucide-react";

import ThemeToggle from "../components/ThemeToggle";
import { useAuth } from "../context/AuthContext";
import { extractApiError, type UserRole } from "../lib/api";

interface RoleOption {
  value: UserRole;
  label: string;
  placeholder: string;
  summary: string;
  demoEmail: string;
  icon: typeof Users;
}

const ROLE_OPTIONS: RoleOption[] = [
  {
    value: "admin",
    label: "Admin",
    placeholder: "admin@company.com",
    summary:
      "Full company workspace access including user management, assessments, risk reports, prevention actions, and incidents.",
    demoEmail: "admin@apex-demo.local",
    icon: Users,
  },
  {
    value: "security_officer",
    label: "Security Officer",
    placeholder: "officer@company.com",
    summary:
      "Manage company risk assessments, risk reports, rule-based prevention plans, and incident updates.",
    demoEmail: "officer@apex-demo.local",
    icon: ShieldCheck,
  },
  {
    value: "employee",
    label: "Employee",
    placeholder: "employee@company.com",
    summary:
      "Complete private awareness questionnaires, report suspected incidents, and view the recovery playbook.",
    demoEmail: "employee@apex-demo.local",
    icon: UserIcon,
  },
];

export default function LoginPage() {
  const { isAuthenticated, login } = useAuth();
  const navigate = useNavigate();
  const location = useLocation();

  const [selectedRole, setSelectedRole] = useState<UserRole>("admin");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [showPassword, setShowPassword] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);

  const activeRoleMeta =
    ROLE_OPTIONS.find((r) => r.value === selectedRole) ?? ROLE_OPTIONS[0];

  const from =
    (location.state as { from?: { pathname?: string } } | null)?.from
      ?.pathname || "/";

  if (isAuthenticated) {
    return <Navigate to={from} replace />;
  }

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setError(null);
    setSubmitting(true);
    try {
      await login({ email, password, role: selectedRole });
      navigate(from, { replace: true });
    } catch (err) {
      setError(
        extractApiError(
          err,
          "Unable to sign in. Please check your credentials."
        )
      );
    } finally {
      setSubmitting(false);
    }
  }

  function handleFillDemo() {
    setEmail(activeRoleMeta.demoEmail);
    setPassword("DemoPassword123!");
    setError(null);
  }

  return (
    <div className="min-h-screen bg-slate-950 text-slate-100 flex flex-col items-center justify-center p-6 relative">
      <div className="absolute top-5 right-5">
        <ThemeToggle />
      </div>

      <div className="w-full max-w-md rounded-2xl border border-slate-800 bg-slate-900/80 p-8 shadow-xl">
        <div className="flex items-center gap-3 mb-6">
          <div className="rounded-xl bg-emerald-500/15 p-3 text-emerald-400">
            <Shield className="h-6 w-6" />
          </div>
          <div>
            <h1 className="text-xl font-bold text-white">RansomShield AI</h1>
            <p className="text-xs text-slate-400">
              Sign in to your company workspace
            </p>
          </div>
        </div>

        <div className="mb-5 space-y-2.5">
          <p className="text-xs font-medium text-slate-300">Select your role</p>
          <div className="grid grid-cols-3 gap-2">
            {ROLE_OPTIONS.map((option) => {
              const Icon = option.icon;
              const active = option.value === selectedRole;
              return (
                <button
                  key={option.value}
                  type="button"
                  onClick={() => {
                    setSelectedRole(option.value);
                    setError(null);
                  }}
                  className={`flex flex-col items-center justify-center gap-1 rounded-xl border px-2 py-2.5 text-xs font-medium transition-colors ${
                    active
                      ? "border-emerald-500 bg-emerald-500/15 text-emerald-300"
                      : "border-slate-800 bg-slate-950/60 text-slate-400 hover:border-slate-700 hover:text-white"
                  }`}
                >
                  <Icon className="h-4 w-4" />
                  <span className="truncate">{option.label}</span>
                </button>
              );
            })}
          </div>
          <p className="text-[11px] leading-relaxed text-slate-400">
            {activeRoleMeta.summary}
          </p>
        </div>

        {error && (
          <div className="mb-4 flex items-start gap-2 rounded-lg border border-rose-500/30 bg-rose-500/10 p-3 text-xs text-rose-300">
            <AlertCircle className="h-4 w-4 shrink-0 mt-0.5" />
            <span>{error}</span>
          </div>
        )}

        <form onSubmit={handleSubmit} className="space-y-4">
          <div>
            <label
              htmlFor="email"
              className="block text-xs font-medium text-slate-300 mb-1.5"
            >
              Email
            </label>
            <input
              id="email"
              type="email"
              required
              autoComplete="email"
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              placeholder={activeRoleMeta.placeholder}
              className="w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-sm text-white placeholder-slate-500 focus:border-emerald-500 focus:outline-none"
            />
          </div>

          <div>
            <label
              htmlFor="password"
              className="block text-xs font-medium text-slate-300 mb-1.5"
            >
              Password
            </label>
            <div className="relative">
              <input
                id="password"
                type={showPassword ? "text" : "password"}
                required
                autoComplete="current-password"
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                placeholder="••••••••"
                className="w-full rounded-lg border border-slate-700 bg-slate-950 pl-3 pr-10 py-2 text-sm text-white placeholder-slate-500 focus:border-emerald-500 focus:outline-none"
              />
              <button
                type="button"
                onClick={() => setShowPassword((prev) => !prev)}
                aria-label={showPassword ? "Hide password" : "Show password"}
                className="absolute inset-y-0 right-0 flex items-center px-3 text-slate-400 hover:text-white"
              >
                {showPassword ? (
                  <EyeOff className="h-4 w-4" />
                ) : (
                  <Eye className="h-4 w-4" />
                )}
              </button>
            </div>
          </div>

          <button
            type="submit"
            disabled={submitting}
            className="w-full inline-flex items-center justify-center gap-2 rounded-lg bg-emerald-600 px-4 py-2 text-sm font-medium text-white hover:bg-emerald-500 disabled:opacity-50 transition-colors"
          >
            <LogIn className="h-4 w-4" />
            {submitting ? "Signing in..." : `Sign In as ${activeRoleMeta.label}`}
          </button>
        </form>

        <div className="mt-4 flex justify-center">
          <button
            type="button"
            onClick={handleFillDemo}
            className="inline-flex items-center gap-1.5 text-[11px] font-medium text-sky-400 hover:text-sky-300"
          >
            <Sparkles className="h-3.5 w-3.5" />
            Use Synthetic Demo {activeRoleMeta.label} Credentials
          </button>
        </div>

        <div className="mt-5 pt-5 border-t border-slate-800 text-center text-xs text-slate-400">
          New company?{" "}
          <Link
            to="/register"
            className="font-medium text-emerald-400 hover:text-emerald-300"
          >
            Register company workspace
          </Link>
        </div>
      </div>
    </div>
  );
}
