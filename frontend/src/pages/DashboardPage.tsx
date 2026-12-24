import { Link } from "react-router-dom";
import {
  BookOpen,
  ClipboardCheck,
  LifeBuoy,
  ShieldAlert,
  ShieldCheck,
} from "lucide-react";

const summaryCards = [
  {
    title: "Overall Risk Score",
    value: "Not assessed",
    detail: "Highest score across 6 security categories (1–25 scale)",
    icon: ShieldAlert,
    accent: "text-amber-400 bg-amber-500/15",
  },
  {
    title: "Organisation Assessment",
    value: "0 / 6 categories",
    detail: "Backup, Access & MFA, Patching, Endpoint, IR, Awareness",
    icon: ClipboardCheck,
    accent: "text-sky-400 bg-sky-500/15",
  },
  {
    title: "Employee Awareness",
    value: "Pending",
    detail: "Role-isolated awareness quiz results",
    icon: BookOpen,
    accent: "text-emerald-400 bg-emerald-500/15",
  },
];

export default function DashboardPage() {
  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold tracking-tight text-white">
          Dashboard
        </h1>
        <p className="mt-1 text-sm text-slate-400">
          Ransomware risk assessment, prevention, and recovery guidance
          overview.
        </p>
      </div>

      <div className="grid gap-4 sm:grid-cols-3">
        {summaryCards.map(({ title, value, detail, icon: Icon, accent }) => (
          <div
            key={title}
            className="rounded-xl border border-slate-800 bg-slate-900/70 p-5"
          >
            <div className="flex items-center justify-between mb-3">
              <span className="text-xs font-medium text-slate-400">
                {title}
              </span>
              <span className={`rounded-lg p-2 ${accent}`}>
                <Icon className="h-4 w-4" />
              </span>
            </div>
            <p className="text-xl font-semibold text-white">{value}</p>
            <p className="mt-1 text-xs text-slate-400">{detail}</p>
          </div>
        ))}
      </div>

      <div className="rounded-xl border border-slate-800 bg-slate-900/70 p-6">
        <h2 className="text-base font-semibold text-white mb-3">
          Quick Navigation
        </h2>
        <div className="grid gap-3 sm:grid-cols-2">
          <Link
            to="/assessment"
            className="flex items-center gap-3 rounded-lg border border-slate-800 bg-slate-950/60 p-4 hover:border-emerald-500/50 transition-colors"
          >
            <ClipboardCheck className="h-5 w-5 text-emerald-400" />
            <div>
              <p className="text-sm font-medium text-white">
                Start Risk Assessment
              </p>
              <p className="text-xs text-slate-400">
                Evaluate organisational controls across 6 risk domains
              </p>
            </div>
          </Link>

          <Link
            to="/prevention"
            className="flex items-center gap-3 rounded-lg border border-slate-800 bg-slate-950/60 p-4 hover:border-emerald-500/50 transition-colors"
          >
            <ShieldCheck className="h-5 w-5 text-sky-400" />
            <div>
              <p className="text-sm font-medium text-white">
                Prevention Guidance
              </p>
              <p className="text-xs text-slate-400">
                Prioritised remediation steps based on risk findings
              </p>
            </div>
          </Link>

          <Link
            to="/awareness"
            className="flex items-center gap-3 rounded-lg border border-slate-800 bg-slate-950/60 p-4 hover:border-emerald-500/50 transition-colors"
          >
            <BookOpen className="h-5 w-5 text-violet-400" />
            <div>
              <p className="text-sm font-medium text-white">
                Employee Awareness Quiz
              </p>
              <p className="text-xs text-slate-400">
                Phishing and ransomware readiness checks for staff
              </p>
            </div>
          </Link>

          <Link
            to="/recovery"
            className="flex items-center gap-3 rounded-lg border border-slate-800 bg-slate-950/60 p-4 hover:border-emerald-500/50 transition-colors"
          >
            <LifeBuoy className="h-5 w-5 text-amber-400" />
            <div>
              <p className="text-sm font-medium text-white">
                Recovery Playbook
              </p>
              <p className="text-xs text-slate-400">
                Step-by-step containment and restoration checklist
              </p>
            </div>
          </Link>
        </div>
      </div>
    </div>
  );
}
