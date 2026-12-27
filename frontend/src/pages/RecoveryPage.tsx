import { useEffect, useMemo, useState } from "react";
import { Link } from "react-router-dom";
import {
  AlertTriangle,
  CheckSquare,
  ClipboardCheck,
  Info,
  LifeBuoy,
  RotateCcw,
  ShieldCheck,
  Siren,
  Square,
} from "lucide-react";

const STORAGE_KEY = "ransomshield_recovery_checklist_v1";

interface ChecklistItem {
  id: string;
  title: string;
  detail: string;
}

interface RecoveryPhase {
  id: string;
  phaseLabel: string;
  title: string;
  accent: string;
  items: ChecklistItem[];
}

const RECOVERY_PHASES: RecoveryPhase[] = [
  {
    id: "containment",
    phaseLabel: "Phase 1",
    title: "Immediate Containment",
    accent: "text-rose-300 bg-rose-500/15 border-rose-500/30",
    items: [
      {
        id: "c1",
        title: "Isolate affected devices from the network immediately",
        detail:
          "Unplug Ethernet cables and disable Wi-Fi/Bluetooth on suspected endpoints to stop ransomware spreading to shared drives.",
      },
      {
        id: "c2",
        title: "Do not power off or wipe systems before preserving evidence",
        detail:
          "Keep affected hosts isolated rather than formatting immediately so incident responders can capture ransom notes, logs, and volatile indicators.",
      },
      {
        id: "c3",
        title: "Disable suspected compromised user and admin accounts",
        detail:
          "Revoke active sessions, VPN tokens, and remote access credentials linked to the affected host or user.",
      },
      {
        id: "c4",
        title: "Protect offline and immutable backups from network access",
        detail:
          "Confirm backup storage remains disconnected or immutable before connecting any administrative workstation.",
      },
    ],
  },
  {
    id: "assessment",
    phaseLabel: "Phase 2",
    title: "Assessment & Escalation",
    accent: "text-amber-300 bg-amber-500/15 border-amber-500/30",
    items: [
      {
        id: "a1",
        title: "Log the incident internally and notify the Security Officer",
        detail:
          "Record affected hosts, first-seen timestamps, and symptoms in RansomShield AI's Incident Tracker and alert leadership.",
      },
      {
        id: "a2",
        title: "Identify the scope of affected systems and shared folders",
        detail:
          "List impacted workstations, servers, file shares, and cloud sync folders without connecting clean machines to infected shares.",
      },
      {
        id: "a3",
        title: "Notify national CERT / law enforcement and legal counsel as required",
        detail:
          "Follow local breach-notification regulations and consult legal/compliance teams before external communication.",
      },
      {
        id: "a4",
        title: "Do not pay ransom or run unverified third-party decryption tools",
        detail:
          "Paying does not guarantee recovery and may fund further attacks; unverified tools can permanently corrupt encrypted files.",
      },
    ],
  },
  {
    id: "eradication",
    phaseLabel: "Phase 3",
    title: "Eradication & Clean Restoration",
    accent: "text-sky-300 bg-sky-500/15 border-sky-500/30",
    items: [
      {
        id: "e1",
        title: "Rebuild compromised hosts from trusted, clean OS images",
        detail:
          "Do not assume malware is fully removed on an encrypted system; re-image affected machines from verified installation media.",
      },
      {
        id: "e2",
        title: "Patch the initial entry vector before reconnecting",
        detail:
          "Close vulnerable VPNs, exposed RDP ports, unpatched servers, or compromised email/macro pathways prior to restoration.",
      },
      {
        id: "e3",
        title: "Reset all administrative, service, and affected user passwords",
        detail:
          "Rotate credentials after eradication and enforce MFA across all remote and privileged accounts.",
      },
      {
        id: "e4",
        title: "Verify backup integrity and restore in a staging environment first",
        detail:
          "Confirm backups predate the intrusion and are free of persistence mechanisms before restoring production data.",
      },
    ],
  },
  {
    id: "hardening",
    phaseLabel: "Phase 4",
    title: "Post-Incident Hardening & Lessons Learned",
    accent: "text-emerald-300 bg-emerald-500/15 border-emerald-500/30",
    items: [
      {
        id: "h1",
        title: "Monitor restored systems closely for re-infection indicators",
        detail:
          "Watch authentication logs, privilege escalations, and endpoint alerts during the weeks following recovery.",
      },
      {
        id: "h2",
        title: "Update the incident record to Resolved with timeline notes",
        detail:
          "Document containment time, root cause, and recovery steps in the Incidents module for audit traceability.",
      },
      {
        id: "h3",
        title: "Re-run the Organisation Risk Assessment and Prevention Plan",
        detail:
          "Score updated controls across all 6 categories and track remaining remediation actions with owners and due dates.",
      },
      {
        id: "h4",
        title: "Deliver a short staff briefing and schedule a tabletop drill",
        detail:
          "Share lessons learned (without exposing private employee answers) and reinforce safe reporting habits.",
      },
    ],
  },
];

export default function RecoveryPage() {
  const [checked, setChecked] = useState<Record<string, boolean>>(() => {
    try {
      const raw = localStorage.getItem(STORAGE_KEY);
      if (raw) {
        return JSON.parse(raw) as Record<string, boolean>;
      }
    } catch {
      // Ignore invalid localStorage state
    }
    return {};
  });

  useEffect(() => {
    try {
      localStorage.setItem(STORAGE_KEY, JSON.stringify(checked));
    } catch {
      // Ignore storage quota errors
    }
  }, [checked]);

  const totalItems = useMemo(
    () => RECOVERY_PHASES.reduce((sum, p) => sum + p.items.length, 0),
    []
  );
  const completedCount = useMemo(
    () =>
      RECOVERY_PHASES.reduce(
        (sum, p) => sum + p.items.filter((i) => checked[i.id]).length,
        0
      ),
    [checked]
  );
  const progressPct = totalItems > 0 ? Math.round((completedCount / totalItems) * 100) : 0;

  function toggleItem(id: string) {
    setChecked((prev) => ({ ...prev, [id]: !prev[id] }));
  }

  function handleReset() {
    setChecked({});
  }

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <div className="flex items-center gap-3">
          <div className="rounded-xl bg-amber-500/15 p-2.5 text-amber-400">
            <LifeBuoy className="h-6 w-6" />
          </div>
          <div>
            <h1 className="text-2xl font-bold tracking-tight text-white">
              Ransomware Recovery Guide
            </h1>
            <p className="text-sm text-slate-400">
              Safe, step-by-step response and recovery checklist for suspected
              or confirmed ransomware incidents.
            </p>
          </div>
        </div>

        <button
          type="button"
          onClick={handleReset}
          disabled={completedCount === 0}
          className="inline-flex items-center justify-center gap-2 rounded-lg border border-slate-700 px-3.5 py-2 text-xs font-medium text-slate-300 hover:bg-slate-800 hover:text-white disabled:opacity-40 transition-colors"
        >
          <RotateCcw className="h-3.5 w-3.5" />
          Reset Checklist
        </button>
      </div>

      <section
        role="note"
        className="rounded-xl border border-amber-500/30 bg-amber-500/10 p-4 flex items-start gap-3"
      >
        <AlertTriangle className="h-5 w-5 text-amber-400 shrink-0 mt-0.5" />
        <div className="space-y-1 text-xs leading-relaxed text-amber-100">
          <p className="font-semibold text-amber-300">
            Guidance Only — Not an Antivirus or Decryption Tool
          </p>
          <p className="text-amber-100/90">
            RansomShield AI provides structured educational and operational
            guidance only. It does <strong>not</strong> scan, delete, or decrypt
            files, and it does not replace qualified incident response
            professionals, legal counsel, or national CERT authorities.
          </p>
        </div>
      </section>

      <section className="rounded-xl border border-slate-800 bg-slate-900/70 p-5 space-y-3">
        <div className="flex items-center justify-between text-xs">
          <span className="font-medium text-slate-300">
            Checklist Progress (saved locally in this browser)
          </span>
          <span className="font-semibold text-white">
            {completedCount} / {totalItems} steps ({progressPct}%)
          </span>
        </div>
        <div className="h-2 w-full rounded-full bg-slate-800 overflow-hidden">
          <div
            className="h-full rounded-full bg-emerald-500 transition-all duration-300"
            style={{ width: `${progressPct}%` }}
          />
        </div>
      </section>

      <div className="space-y-5">
        {RECOVERY_PHASES.map((phase) => {
          const phaseDone = phase.items.filter((i) => checked[i.id]).length;
          return (
            <section
              key={phase.id}
              className="rounded-xl border border-slate-800 bg-slate-900/70 p-5 space-y-4"
            >
              <div className="flex flex-wrap items-center justify-between gap-2 border-b border-slate-800 pb-3">
                <div className="flex items-center gap-2.5">
                  <span
                    className={`rounded-full border px-2.5 py-0.5 text-xs font-semibold ${phase.accent}`}
                  >
                    {phase.phaseLabel}
                  </span>
                  <h2 className="text-base font-semibold text-white">
                    {phase.title}
                  </h2>
                </div>
                <span className="text-xs text-slate-400">
                  {phaseDone} / {phase.items.length} completed
                </span>
              </div>

              <div className="space-y-2.5">
                {phase.items.map((item) => {
                  const isDone = Boolean(checked[item.id]);
                  return (
                    <button
                      key={item.id}
                      type="button"
                      onClick={() => toggleItem(item.id)}
                      className={`w-full rounded-lg border p-4 text-left flex items-start gap-3 transition-colors ${
                        isDone
                          ? "border-emerald-500/40 bg-emerald-500/10"
                          : "border-slate-800 bg-slate-950/60 hover:border-slate-700"
                      }`}
                    >
                      {isDone ? (
                        <CheckSquare className="h-5 w-5 text-emerald-400 shrink-0 mt-0.5" />
                      ) : (
                        <Square className="h-5 w-5 text-slate-500 shrink-0 mt-0.5" />
                      )}
                      <div>
                        <p
                          className={`text-sm font-medium ${
                            isDone
                              ? "text-emerald-200 line-through"
                              : "text-white"
                          }`}
                        >
                          {item.title}
                        </p>
                        <p className="mt-1 text-xs leading-relaxed text-slate-400">
                          {item.detail}
                        </p>
                      </div>
                    </button>
                  );
                })}
              </div>
            </section>
          );
        })}
      </div>

      <section className="rounded-xl border border-slate-800 bg-slate-900/70 p-5 space-y-3">
        <div className="flex items-center gap-2 text-sm font-semibold text-white">
          <Info className="h-4 w-4 text-sky-400" />
          Related RansomShield AI Modules
        </div>
        <div className="grid gap-3 sm:grid-cols-3">
          <Link
            to="/incidents"
            className="flex items-center gap-2.5 rounded-lg border border-slate-800 bg-slate-950/60 p-3 text-xs font-medium text-slate-200 hover:border-rose-500/50 transition-colors"
          >
            <Siren className="h-4 w-4 text-rose-400 shrink-0" />
            Log or Update Incident
          </Link>
          <Link
            to="/assessment"
            className="flex items-center gap-2.5 rounded-lg border border-slate-800 bg-slate-950/60 p-3 text-xs font-medium text-slate-200 hover:border-emerald-500/50 transition-colors"
          >
            <ClipboardCheck className="h-4 w-4 text-emerald-400 shrink-0" />
            Re-run Risk Assessment
          </Link>
          <Link
            to="/prevention"
            className="flex items-center gap-2.5 rounded-lg border border-slate-800 bg-slate-950/60 p-3 text-xs font-medium text-slate-200 hover:border-sky-500/50 transition-colors"
          >
            <ShieldCheck className="h-4 w-4 text-sky-400 shrink-0" />
            Review Prevention Plan
          </Link>
        </div>
      </section>
    </div>
  );
}
