import { LifeBuoy } from "lucide-react";

export default function RecoveryPage() {
  return (
    <div className="space-y-6">
      <div className="flex items-center gap-3">
        <div className="rounded-xl bg-amber-500/15 p-2.5 text-amber-400">
          <LifeBuoy className="h-6 w-6" />
        </div>
        <div>
          <h1 className="text-2xl font-bold tracking-tight text-white">
            Recovery Playbook
          </h1>
          <p className="text-sm text-slate-400">
            Placeholder page — structured ransomware containment, eradication,
            and recovery steps.
          </p>
        </div>
      </div>

      <div className="rounded-xl border border-slate-800 bg-slate-900/70 p-6">
        <p className="text-sm text-slate-300">
          Interactive incident response and recovery checklists will be added
          here in a later phase.
        </p>
      </div>
    </div>
  );
}
