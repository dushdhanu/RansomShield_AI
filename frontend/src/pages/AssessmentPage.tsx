import { ClipboardCheck } from "lucide-react";

const categories = [
  { key: "backup", label: "Backup & Recovery", impact: 5 },
  { key: "access_mfa", label: "Access Control & MFA", impact: 5 },
  { key: "patching", label: "Patch Management", impact: 4 },
  { key: "endpoint", label: "Endpoint Protection", impact: 4 },
  { key: "incident_response", label: "Incident Response", impact: 4 },
  { key: "awareness", label: "Security Awareness", impact: 3 },
];

export default function AssessmentPage() {
  return (
    <div className="space-y-6">
      <div className="flex items-center gap-3">
        <div className="rounded-xl bg-emerald-500/15 p-2.5 text-emerald-400">
          <ClipboardCheck className="h-6 w-6" />
        </div>
        <div>
          <h1 className="text-2xl font-bold tracking-tight text-white">
            Organisation Risk Assessment
          </h1>
          <p className="text-sm text-slate-400">
            Placeholder page — questionnaire and risk scoring API will be wired
            in upcoming phases.
          </p>
        </div>
      </div>

      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
        {categories.map((cat) => (
          <div
            key={cat.key}
            className="rounded-xl border border-slate-800 bg-slate-900/70 p-5"
          >
            <div className="flex items-center justify-between mb-2">
              <span className="text-xs font-mono text-slate-400">
                {cat.key}
              </span>
              <span className="rounded-full bg-slate-800 px-2.5 py-0.5 text-xs font-medium text-slate-300">
                Impact {cat.impact}/5
              </span>
            </div>
            <h2 className="text-sm font-semibold text-white">{cat.label}</h2>
            <p className="mt-2 text-xs text-slate-400">
              Assessment questions coming soon.
            </p>
          </div>
        ))}
      </div>
    </div>
  );
}
