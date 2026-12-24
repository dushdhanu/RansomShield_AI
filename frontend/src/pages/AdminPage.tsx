import { Users } from "lucide-react";

export default function AdminPage() {
  return (
    <div className="space-y-6">
      <div className="flex items-center gap-3">
        <div className="rounded-xl bg-rose-500/15 p-2.5 text-rose-400">
          <Users className="h-6 w-6" />
        </div>
        <div>
          <h1 className="text-2xl font-bold tracking-tight text-white">
            Administration
          </h1>
          <p className="text-sm text-slate-400">
            Placeholder page — tenant user and role management (`admin`,
            `security_officer`, `employee`).
          </p>
        </div>
      </div>

      <div className="rounded-xl border border-slate-800 bg-slate-900/70 p-6">
        <p className="text-sm text-slate-300">
          Organisation settings and role-based user management controls will be
          connected once authentication and RBAC endpoints are ready.
        </p>
      </div>
    </div>
  );
}
