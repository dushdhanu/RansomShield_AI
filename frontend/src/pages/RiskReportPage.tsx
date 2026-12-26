import { useCallback, useEffect, useState } from "react";
import {
  AlertCircle,
  BarChart3,
  Calculator,
  Info,
  ShieldAlert,
} from "lucide-react";

import {
  calculateAssessmentRisk,
  extractApiError,
  fetchAssessmentRiskReport,
  fetchRiskSummary,
  type AssessmentRiskSummaryItem,
  type RiskLevel,
  type RiskReportResponse,
} from "../lib/api";

function riskBadgeStyle(level: RiskLevel | null): string {
  switch (level) {
    case "Low":
      return "bg-emerald-500/15 text-emerald-300 border-emerald-500/30";
    case "Medium":
      return "bg-amber-500/15 text-amber-300 border-amber-500/30";
    case "High":
      return "bg-orange-500/15 text-orange-300 border-orange-500/30";
    case "Critical":
      return "bg-rose-500/15 text-rose-300 border-rose-500/30";
    default:
      return "bg-slate-800 text-slate-300 border-slate-700";
  }
}

export default function RiskReportPage() {
  const [assessments, setAssessments] = useState<AssessmentRiskSummaryItem[]>(
    []
  );
  const [selectedId, setSelectedId] = useState<number | null>(null);
  const [report, setReport] = useState<RiskReportResponse | null>(null);

  const [loadingList, setLoadingList] = useState(true);
  const [loadingReport, setLoadingReport] = useState(false);
  const [calculating, setCalculating] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [notCalculatedYet, setNotCalculatedYet] = useState(false);

  const loadSummary = useCallback(async () => {
    setLoadingList(true);
    setError(null);
    try {
      const list = await fetchRiskSummary();
      setAssessments(list);
      setSelectedId((prev) => {
        if (prev && list.some((a) => a.assessment_id === prev)) return prev;
        return list.length > 0 ? list[0].assessment_id : null;
      });
    } catch (err) {
      setError(extractApiError(err, "Failed to load assessments for risk report."));
    } finally {
      setLoadingList(false);
    }
  }, []);

  useEffect(() => {
    void loadSummary();
  }, [loadSummary]);

  useEffect(() => {
    if (selectedId === null) {
      setReport(null);
      setNotCalculatedYet(false);
      return;
    }

    let active = true;
    setLoadingReport(true);
    setError(null);
    setNotCalculatedYet(false);

    fetchAssessmentRiskReport(selectedId)
      .then((data) => {
        if (active) {
          setReport(data);
        }
      })
      .catch(() => {
        if (active) {
          setReport(null);
          setNotCalculatedYet(true);
        }
      })
      .finally(() => {
        if (active) setLoadingReport(false);
      });

    return () => {
      active = false;
    };
  }, [selectedId]);

  async function handleCalculate() {
    if (selectedId === null) return;
    setError(null);
    setCalculating(true);
    try {
      const calculated = await calculateAssessmentRisk(selectedId);
      setReport(calculated);
      setNotCalculatedYet(false);
      setAssessments((prev) =>
        prev.map((item) =>
          item.assessment_id === calculated.assessment_id
            ? {
                ...item,
                status: calculated.status,
                overall_score: calculated.overall_score,
                overall_risk_level: calculated.overall_risk_level,
              }
            : item
        )
      );
    } catch (err) {
      setError(
        extractApiError(
          err,
          "Could not calculate risk score. Ensure answers have been submitted."
        )
      );
    } finally {
      setCalculating(false);
    }
  }

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <div className="flex items-center gap-3">
          <div className="rounded-xl bg-amber-500/15 p-2.5 text-amber-400">
            <BarChart3 className="h-6 w-6" />
          </div>
          <div>
            <h1 className="text-2xl font-bold tracking-tight text-white">
              Ransomware Risk Report
            </h1>
            <p className="text-sm text-slate-400">
              Deterministic category risk scoring with likelihood, impact, and
              plain-English explanations.
            </p>
          </div>
        </div>

        {selectedId !== null && (
          <button
            type="button"
            disabled={calculating}
            onClick={handleCalculate}
            className="inline-flex items-center justify-center gap-2 rounded-lg bg-emerald-600 px-4 py-2 text-sm font-medium text-white hover:bg-emerald-500 disabled:opacity-50 transition-colors"
          >
            <Calculator className="h-4 w-4" />
            {calculating
              ? "Calculating..."
              : report
              ? "Recalculate Risk Score"
              : "Calculate Risk Score"}
          </button>
        )}
      </div>

      {error && (
        <div className="flex items-start gap-2 rounded-xl border border-rose-500/30 bg-rose-500/10 p-4 text-sm text-rose-300">
          <AlertCircle className="h-4 w-4 shrink-0 mt-0.5" />
          <span>{error}</span>
        </div>
      )}

      {loadingList ? (
        <p className="text-sm text-slate-400">Loading assessments...</p>
      ) : assessments.length === 0 ? (
        <div className="rounded-xl border border-slate-800 bg-slate-900/70 p-6 text-sm text-slate-400">
          No assessments found for your organisation yet. Create and submit an
          assessment first to generate a risk report.
        </div>
      ) : (
        <>
          <div className="flex flex-wrap gap-2">
            {assessments.map((item) => (
              <button
                key={item.assessment_id}
                type="button"
                onClick={() => setSelectedId(item.assessment_id)}
                className={`rounded-lg border px-3.5 py-2 text-left text-xs transition-colors ${
                  selectedId === item.assessment_id
                    ? "border-amber-500/60 bg-amber-500/15 text-amber-200"
                    : "border-slate-800 bg-slate-900/70 text-slate-300 hover:border-slate-700"
                }`}
              >
                <p className="font-semibold">{item.title}</p>
                <p className="text-[11px] text-slate-400 mt-0.5">
                  {item.assessment_type} •{" "}
                  {item.overall_risk_level
                    ? `${item.overall_risk_level} (${item.overall_score}/25)`
                    : "Not scored"}
                </p>
              </button>
            ))}
          </div>

          {loadingReport ? (
            <p className="text-sm text-slate-400">Loading risk report...</p>
          ) : notCalculatedYet || !report ? (
            <div className="rounded-xl border border-slate-800 bg-slate-900/70 p-6 text-sm text-slate-300 space-y-2">
              <p className="font-medium text-white">
                Risk score has not been calculated for this assessment yet.
              </p>
              <p className="text-xs text-slate-400">
                Click{" "}
                <strong className="text-slate-200">Calculate Risk Score</strong>{" "}
                above after submitting answers to compute and save category
                scores.
              </p>
            </div>
          ) : (
            <div className="space-y-6">
              <section className="rounded-2xl border border-slate-800 bg-slate-900/80 p-6">
                <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
                  <div className="space-y-1">
                    <p className="text-xs uppercase tracking-wider text-slate-400">
                      Overall Organisation Risk
                    </p>
                    <h2 className="text-xl font-bold text-white">
                      {report.assessment_title}
                    </h2>
                    <p className="text-sm text-slate-300">
                      {report.overall_explanation}
                    </p>
                  </div>

                  <div className="flex items-center gap-4 shrink-0">
                    <div className="text-right">
                      <p className="text-3xl font-extrabold text-white">
                        {report.overall_score}
                        <span className="text-sm font-normal text-slate-400">
                          /25
                        </span>
                      </p>
                      <span
                        className={`mt-1 inline-flex items-center gap-1 rounded-full border px-3 py-0.5 text-xs font-semibold ${riskBadgeStyle(
                          report.overall_risk_level
                        )}`}
                      >
                        <ShieldAlert className="h-3.5 w-3.5" />
                        {report.overall_risk_level}
                      </span>
                    </div>
                  </div>
                </div>
              </section>

              <section className="space-y-3">
                <h3 className="text-base font-semibold text-white">
                  Category Breakdown &amp; Explanations
                </h3>
                <div className="grid gap-4 md:grid-cols-2">
                  {report.categories.map((cat) => (
                    <div
                      key={cat.id}
                      className="rounded-xl border border-slate-800 bg-slate-900/70 p-5 space-y-3"
                    >
                      <div className="flex items-start justify-between gap-2">
                        <div>
                          <h4 className="text-sm font-semibold text-white">
                            {cat.category_label}
                          </h4>
                          <p className="text-[11px] font-mono text-slate-400">
                            {cat.category}
                          </p>
                        </div>
                        <span
                          className={`rounded-full border px-2.5 py-0.5 text-xs font-semibold ${riskBadgeStyle(
                            cat.risk_level
                          )}`}
                        >
                          {cat.risk_level} ({cat.score}/25)
                        </span>
                      </div>

                      <div className="grid grid-cols-3 gap-2 rounded-lg border border-slate-800 bg-slate-950/60 p-3 text-center text-xs">
                        <div>
                          <p className="text-slate-400">Weakness</p>
                          <p className="font-semibold text-white mt-0.5">
                            {cat.weak_count} / {cat.total_count}
                          </p>
                        </div>
                        <div>
                          <p className="text-slate-400">Likelihood</p>
                          <p className="font-semibold text-white mt-0.5">
                            {cat.likelihood} / 5
                          </p>
                        </div>
                        <div>
                          <p className="text-slate-400">Impact</p>
                          <p className="font-semibold text-white mt-0.5">
                            {cat.impact} / 5
                          </p>
                        </div>
                      </div>

                      <p className="text-xs leading-relaxed text-slate-300">
                        {cat.explanation}
                      </p>
                    </div>
                  ))}
                </div>
              </section>

              <section className="rounded-xl border border-slate-800 bg-slate-950/70 p-4 space-y-2 text-xs text-slate-400">
                <div className="flex items-center gap-2 font-medium text-slate-300">
                  <Info className="h-4 w-4 text-sky-400" />
                  Scoring Formula &amp; Scope Notice
                </div>
                <p className="font-mono text-[11px] text-slate-300">
                  {report.formula_note}
                </p>
                <p>{report.prototype_disclaimer}</p>
              </section>
            </div>
          )}
        </>
      )}
    </div>
  );
}
