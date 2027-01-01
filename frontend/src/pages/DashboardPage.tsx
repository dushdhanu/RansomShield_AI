import { useCallback, useEffect, useState } from "react";
import { Link } from "react-router-dom";
import {
  AlertCircle,
  BarChart3,
  BookOpen,
  ClipboardCheck,
  LifeBuoy,
  RefreshCw,
  ShieldAlert,
  ShieldCheck,
  Siren,
  Users,
} from "lucide-react";

import { useAuth } from "../context/AuthContext";
import {
  extractApiError,
  fetchDashboardSummary,
  type DashboardSummary,
  type RiskLevel,
} from "../lib/api";

function riskAccent(level: RiskLevel | null): string {
  switch (level) {
    case "Low":
      return "text-emerald-400 bg-emerald-500/15";
    case "Medium":
      return "text-amber-400 bg-amber-500/15";
    case "High":
      return "text-orange-400 bg-orange-500/15";
    case "Critical":
      return "text-rose-400 bg-rose-500/15";
    default:
      return "text-slate-400 bg-slate-800";
  }
}

export default function DashboardPage() {
  const { user } = useAuth();
  const [summary, setSummary] = useState<DashboardSummary | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const loadSummary = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const data = await fetchDashboardSummary();
      setSummary(data);
    } catch (err) {
      setError(extractApiError(err, "Unable to load company dashboard summary."));
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    void loadSummary();
  }, [loadSummary]);

  const isEmployee = user?.role === "employee";
  const hasNoOrgData =
    summary &&
    !isEmployee &&
    summary.org_assessments_total === 0 &&
    summary.open_recommendations === 0 &&
    summary.active_incidents === 0;

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-3">
        <div>
          <h1 className="text-2xl font-bold tracking-tight text-white">
            {summary?.organisation_name || "Company"} Security Dashboard
          </h1>
          <p className="mt-1 text-sm text-slate-400">
            Enterprise ransomware readiness, remediation tracking, and incident
            overview.
          </p>
        </div>

        <button
          type="button"
          onClick={() => void loadSummary()}
          disabled={loading}
          className="inline-flex items-center justify-center gap-2 rounded-lg border border-slate-700 px-3.5 py-2 text-xs font-medium text-slate-300 hover:bg-slate-800 hover:text-white disabled:opacity-50 transition-colors"
        >
          <RefreshCw className={`h-3.5 w-3.5 ${loading ? "animate-spin" : ""}`} />
          Refresh
        </button>
      </div>

      {error && (
        <div className="rounded-xl border border-rose-500/30 bg-rose-500/10 p-4 flex flex-col sm:flex-row sm:items-center sm:justify-between gap-3">
          <div className="flex items-start gap-2 text-sm text-rose-300">
            <AlertCircle className="h-4 w-4 shrink-0 mt-0.5" />
            <span>{error}</span>
          </div>
          <button
            type="button"
            onClick={() => void loadSummary()}
            className="rounded-lg bg-rose-600 px-3 py-1.5 text-xs font-medium text-white hover:bg-rose-500 transition-colors shrink-0"
          >
            Retry
          </button>
        </div>
      )}

      {loading ? (
        <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
          {[1, 2, 3, 4].map((n) => (
            <div
              key={n}
              className="rounded-xl border border-slate-800 bg-slate-900/70 p-5 animate-pulse space-y-3"
            >
              <div className="h-3 w-24 rounded bg-slate-800" />
              <div className="h-6 w-20 rounded bg-slate-800" />
              <div className="h-3 w-full rounded bg-slate-800" />
            </div>
          ))}
        </div>
      ) : summary ? (
        <>
          {isEmployee ? (
            <div className="grid gap-4 sm:grid-cols-2">
              <div className="rounded-xl border border-slate-800 bg-slate-900/70 p-5">
                <div className="flex items-center justify-between mb-3">
                  <span className="text-xs font-medium text-slate-400">
                    My Awareness Progress
                  </span>
                  <span className="rounded-lg p-2 text-violet-400 bg-violet-500/15">
                    <BookOpen className="h-4 w-4" />
                  </span>
                </div>
                <p className="text-2xl font-bold text-white">
                  {summary.my_awareness_answered_count} answered
                </p>
                <p className="mt-1 text-xs text-slate-400">
                  {summary.awareness_assessments_total} awareness cycle(s)
                  assigned • {summary.awareness_questions_total} active
                  scenarios
                </p>
              </div>

              <div className="rounded-xl border border-slate-800 bg-slate-900/70 p-5">
                <div className="flex items-center justify-between mb-3">
                  <span className="text-xs font-medium text-slate-400">
                    My Reported Incidents
                  </span>
                  <span className="rounded-lg p-2 text-rose-400 bg-rose-500/15">
                    <Siren className="h-4 w-4" />
                  </span>
                </div>
                <p className="text-2xl font-bold text-white">
                  {summary.active_incidents} active
                </p>
                <p className="mt-1 text-xs text-slate-400">
                  {summary.open_incidents} open • {summary.resolved_incidents}{" "}
                  resolved
                </p>
              </div>
            </div>
          ) : (
            <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
              <div className="rounded-xl border border-slate-800 bg-slate-900/70 p-5">
                <div className="flex items-center justify-between mb-3">
                  <span className="text-xs font-medium text-slate-400">
                    Overall Risk Score
                  </span>
                  <span
                    className={`rounded-lg p-2 ${riskAccent(
                      summary.overall_risk_level
                    )}`}
                  >
                    <ShieldAlert className="h-4 w-4" />
                  </span>
                </div>
                <p className="text-2xl font-bold text-white">
                  {summary.overall_risk_score !== null
                    ? `${summary.overall_risk_score}/25 (${summary.overall_risk_level})`
                    : "Not scored"}
                </p>
                <p className="mt-1 text-xs text-slate-400 truncate">
                  {summary.latest_scored_assessment_title
                    ? `Latest: ${summary.latest_scored_assessment_title}`
                    : "Run and score an assessment to view risk posture"}
                </p>
              </div>

              <div className="rounded-xl border border-slate-800 bg-slate-900/70 p-5">
                <div className="flex items-center justify-between mb-3">
                  <span className="text-xs font-medium text-slate-400">
                    Assessment Progress
                  </span>
                  <span className="rounded-lg p-2 text-emerald-400 bg-emerald-500/15">
                    <ClipboardCheck className="h-4 w-4" />
                  </span>
                </div>
                <p className="text-2xl font-bold text-white">
                  {summary.org_assessments_completed} /{" "}
                  {summary.org_assessments_total}
                </p>
                <p className="mt-1 text-xs text-slate-400">
                  Org assessments completed •{" "}
                  {summary.awareness_assessments_total} awareness cycle(s)
                </p>
              </div>

              <div className="rounded-xl border border-slate-800 bg-slate-900/70 p-5">
                <div className="flex items-center justify-between mb-3">
                  <span className="text-xs font-medium text-slate-400">
                    Open Prevention Actions
                  </span>
                  <span className="rounded-lg p-2 text-sky-400 bg-sky-500/15">
                    <ShieldCheck className="h-4 w-4" />
                  </span>
                </div>
                <p className="text-2xl font-bold text-white">
                  {summary.open_recommendations +
                    summary.in_progress_recommendations}
                </p>
                <p className="mt-1 text-xs text-slate-400">
                  {summary.open_recommendations} open •{" "}
                  {summary.in_progress_recommendations} in progress •{" "}
                  {summary.completed_recommendations} done
                </p>
              </div>

              <div className="rounded-xl border border-slate-800 bg-slate-900/70 p-5">
                <div className="flex items-center justify-between mb-3">
                  <span className="text-xs font-medium text-slate-400">
                    Active Incidents
                  </span>
                  <span className="rounded-lg p-2 text-rose-400 bg-rose-500/15">
                    <Siren className="h-4 w-4" />
                  </span>
                </div>
                <p className="text-2xl font-bold text-white">
                  {summary.active_incidents}
                </p>
                <p className="mt-1 text-xs text-slate-400">
                  {summary.open_incidents} open • {summary.resolved_incidents}{" "}
                  resolved
                  {summary.total_users !== null
                    ? ` • ${summary.total_users} user(s)`
                    : ""}
                </p>
              </div>
            </div>
          )}

          {hasNoOrgData && (
            <section className="rounded-xl border border-emerald-500/30 bg-emerald-500/10 p-5 flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
              <div>
                <h2 className="text-sm font-semibold text-emerald-300">
                  Your company workspace is ready
                </h2>
                <p className="mt-1 text-xs text-slate-300">
                  Start by assigning your first ransomware readiness assessment
                  to calculate your risk score and generate prevention actions.
                </p>
              </div>
              <Link
                to="/assessment"
                className="inline-flex items-center justify-center gap-2 rounded-lg bg-emerald-600 px-4 py-2 text-xs font-medium text-white hover:bg-emerald-500 transition-colors shrink-0"
              >
                <ClipboardCheck className="h-4 w-4" />
                Start First Assessment
              </Link>
            </section>
          )}
        </>
      ) : null}

      <div className="rounded-xl border border-slate-800 bg-slate-900/70 p-6">
        <h2 className="text-base font-semibold text-white mb-3">
          Quick Navigation
        </h2>
        <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
          {!isEmployee && (
            <>
              <Link
                to="/assessment"
                className="flex items-center gap-3 rounded-lg border border-slate-800 bg-slate-950/60 p-4 hover:border-emerald-500/50 transition-colors"
              >
                <ClipboardCheck className="h-5 w-5 text-emerald-400 shrink-0" />
                <div>
                  <p className="text-sm font-medium text-white">
                    Risk Assessment
                  </p>
                  <p className="text-xs text-slate-400">
                    Evaluate controls across 6 security domains
                  </p>
                </div>
              </Link>

              <Link
                to="/risk-report"
                className="flex items-center gap-3 rounded-lg border border-slate-800 bg-slate-950/60 p-4 hover:border-amber-500/50 transition-colors"
              >
                <BarChart3 className="h-5 w-5 text-amber-400 shrink-0" />
                <div>
                  <p className="text-sm font-medium text-white">Risk Report</p>
                  <p className="text-xs text-slate-400">
                    View category scores and explanations
                  </p>
                </div>
              </Link>

              <Link
                to="/prevention"
                className="flex items-center gap-3 rounded-lg border border-slate-800 bg-slate-950/60 p-4 hover:border-sky-500/50 transition-colors"
              >
                <ShieldCheck className="h-5 w-5 text-sky-400 shrink-0" />
                <div>
                  <p className="text-sm font-medium text-white">
                    Prevention Plan
                  </p>
                  <p className="text-xs text-slate-400">
                    Track owners, due dates, and remediation status
                  </p>
                </div>
              </Link>
            </>
          )}

          <Link
            to="/awareness"
            className="flex items-center gap-3 rounded-lg border border-slate-800 bg-slate-950/60 p-4 hover:border-violet-500/50 transition-colors"
          >
            <BookOpen className="h-5 w-5 text-violet-400 shrink-0" />
            <div>
              <p className="text-sm font-medium text-white">
                Employee Awareness
              </p>
              <p className="text-xs text-slate-400">
                Complete private phishing &amp; ransomware checks
              </p>
            </div>
          </Link>

          <Link
            to="/incidents"
            className="flex items-center gap-3 rounded-lg border border-slate-800 bg-slate-950/60 p-4 hover:border-rose-500/50 transition-colors"
          >
            <Siren className="h-5 w-5 text-rose-400 shrink-0" />
            <div>
              <p className="text-sm font-medium text-white">Incidents</p>
              <p className="text-xs text-slate-400">
                Report and track suspected ransomware events
              </p>
            </div>
          </Link>

          <Link
            to="/recovery"
            className="flex items-center gap-3 rounded-lg border border-slate-800 bg-slate-950/60 p-4 hover:border-amber-500/50 transition-colors"
          >
            <LifeBuoy className="h-5 w-5 text-amber-400 shrink-0" />
            <div>
              <p className="text-sm font-medium text-white">
                Recovery Playbook
              </p>
              <p className="text-xs text-slate-400">
                Safe containment and restoration checklist
              </p>
            </div>
          </Link>

          {user?.role === "admin" && (
            <Link
              to="/admin"
              className="flex items-center gap-3 rounded-lg border border-slate-800 bg-slate-950/60 p-4 hover:border-rose-500/50 transition-colors"
            >
              <Users className="h-5 w-5 text-rose-400 shrink-0" />
              <div>
                <p className="text-sm font-medium text-white">
                  User Management
                </p>
                <p className="text-xs text-slate-400">
                  Manage company accounts and roles
                </p>
              </div>
            </Link>
          )}
        </div>
      </div>
    </div>
  );
}
