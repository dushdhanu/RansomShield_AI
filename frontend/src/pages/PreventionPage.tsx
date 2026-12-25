import { ShieldCheck } from "lucide-react";

export default function PreventionPage() {
  return (
    <div className="space-y-6">
      <div className="flex items-center gap-3">
        <div className="rounded-xl bg-sky-500/15 p-2.5 text-sky-400">
          <ShieldCheck className="h-6 w-6" />
        </div>
        <div>
          <h1 className="text-2xl font-bold tracking-tight text-white">
            Prevention Guidance
          </h1>
          <p className="text-sm text-slate-400">
            Placeholder page — tailored ransomware hardening recommendations by
            risk category.
          </p>
        </div>
      </div>

      <div className="rounded-xl border border-slate-800 bg-slate-900/70 p-6">
        <p className="text-sm text-slate-300">
          Prioritised prevention actions (offline immutable backups, MFA
          enforcement, timely patching, and least-privilege access) will be
          displayed here based on your organisation&apos;s risk scores.
        </p>
      </div>
    </div>
  );
}
