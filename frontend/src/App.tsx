import { useEffect, useState } from "react";
import { BrowserRouter, Route, Routes } from "react-router-dom";
import { Activity, AlertTriangle, CheckCircle2, Shield } from "lucide-react";

import { fetchHealth, type HealthResponse } from "./lib/api";

function HomePage() {
  const [health, setHealth] = useState<HealthResponse | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let active = true;
    fetchHealth()
      .then((data) => {
        if (active) {
          setHealth(data);
          setError(null);
        }
      })
      .catch(() => {
        if (active) {
          setError("Backend API is not reachable yet.");
        }
      });
    return () => {
      active = false;
    };
  }, []);

  return (
    <main className="min-h-screen flex items-center justify-center p-6">
      <div className="w-full max-w-xl rounded-2xl border border-slate-800 bg-slate-900/80 p-8 shadow-xl">
        <div className="flex items-center gap-3 mb-4">
          <div className="rounded-xl bg-emerald-500/15 p-3 text-emerald-400">
            <Shield className="h-7 w-7" />
          </div>
          <div>
            <h1 className="text-2xl font-bold tracking-tight text-white">
              RansomShield AI
            </h1>
            <p className="text-sm text-slate-400">
              Ransomware Risk Assessment, Prevention &amp; Recovery Guidance
            </p>
          </div>
        </div>

        <p className="text-sm leading-relaxed text-slate-300 mb-6">
          Phase 0 workspace scaffold is ready. Use this platform to assess
          organisational readiness, track employee awareness, and follow
          structured recovery checklists.
        </p>

        <div className="rounded-xl border border-slate-800 bg-slate-950/70 p-4">
          <div className="flex items-center justify-between">
            <span className="flex items-center gap-2 text-sm font-medium text-slate-300">
              <Activity className="h-4 w-4 text-sky-400" />
              Backend API Status
            </span>
            {health ? (
              <span className="inline-flex items-center gap-1.5 rounded-full bg-emerald-500/15 px-3 py-1 text-xs font-medium text-emerald-300">
                <CheckCircle2 className="h-3.5 w-3.5" />
                Online ({health.version})
              </span>
            ) : error ? (
              <span className="inline-flex items-center gap-1.5 rounded-full bg-amber-500/15 px-3 py-1 text-xs font-medium text-amber-300">
                <AlertTriangle className="h-3.5 w-3.5" />
                Offline
              </span>
            ) : (
              <span className="text-xs text-slate-400">Checking...</span>
            )}
          </div>
          {error && <p className="mt-2 text-xs text-slate-400">{error}</p>}
        </div>
      </div>
    </main>
  );
}

export default function App() {
  return (
    <BrowserRouter>
      <Routes>
        <Route path="/" element={<HomePage />} />
      </Routes>
    </BrowserRouter>
  );
}
