import { useCallback, useEffect, useState } from "react";
import {
  AlertCircle,
  Calendar,
  CheckCircle2,
  Save,
  ShieldAlert,
  ShieldCheck,
  Sparkles,
  UserCheck,
} from "lucide-react";

import { useAuth } from "../context/AuthContext";
import {
  extractApiError,
  fetchRecommendations,
  fetchRiskSummary,
  generateRecommendations,
  updateRecommendation,
  type AssessmentRiskSummaryItem,
  type PriorityLevel,
  type Recommendation,
  type RecommendationStatus,
} from "../lib/api";

interface DraftFields {
  owner: string;
  status: RecommendationStatus;
  due_date: string;
  priority: PriorityLevel;
}

function priorityStyle(priority: PriorityLevel): string {
  switch (priority) {
    case "critical":
      return "bg-rose-500/15 text-rose-300 border-rose-500/30";
    case "high":
      return "bg-orange-500/15 text-orange-300 border-orange-500/30";
    case "medium":
      return "bg-amber-500/15 text-amber-300 border-amber-500/30";
    case "low":
      return "bg-emerald-500/15 text-emerald-300 border-emerald-500/30";
  }
}

export default function PreventionPage() {
  const { user } = useAuth();
  const canManage = user?.role === "admin" || user?.role === "security_officer";

  const [assessments, setAssessments] = useState<AssessmentRiskSummaryItem[]>(
    []
  );
  const [selectedAssessmentId, setSelectedAssessmentId] = useState<
    number | null
  >(null);
  const [recommendations, setRecommendations] = useState<Recommendation[]>([]);
  const [drafts, setDrafts] = useState<Record<number, DraftFields>>({});

  const [statusFilter, setStatusFilter] = useState<RecommendationStatus | "">(
    ""
  );
  const [priorityFilter, setPriorityFilter] = useState<PriorityLevel | "">("");

  const [loading, setLoading] = useState(true);
  const [generating, setGenerating] = useState(false);
  const [savingId, setSavingId] = useState<number | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [success, setSuccess] = useState<string | null>(null);

  const syncDrafts = useCallback((items: Recommendation[]) => {
    const next: Record<number, DraftFields> = {};
    for (const item of items) {
      next[item.id] = {
        owner: item.owner ?? "",
        status: item.status,
        due_date: item.due_date ?? "",
        priority: item.priority,
      };
    }
    setDrafts(next);
  }, []);

  const loadData = useCallback(async () => {
    if (!canManage) {
      setLoading(false);
      return;
    }
    setLoading(true);
    setError(null);
    try {
      const [summaryList, recList] = await Promise.all([
        fetchRiskSummary(),
        fetchRecommendations({
          status: statusFilter || undefined,
          priority: priorityFilter || undefined,
        }),
      ]);
      setAssessments(summaryList);
      setSelectedAssessmentId((prev) => {
        if (prev && summaryList.some((a) => a.assessment_id === prev)) {
          return prev;
        }
        const firstScored = summaryList.find((a) => a.overall_score !== null);
        return firstScored
          ? firstScored.assessment_id
          : summaryList[0]?.assessment_id ?? null;
      });
      setRecommendations(recList);
      syncDrafts(recList);
    } catch (err) {
      setError(extractApiError(err, "Failed to load recommendations."));
    } finally {
      setLoading(false);
    }
  }, [canManage, statusFilter, priorityFilter, syncDrafts]);

  useEffect(() => {
    void loadData();
  }, [loadData]);

  async function handleGenerate() {
    if (selectedAssessmentId === null) return;
    setError(null);
    setSuccess(null);
    setGenerating(true);
    try {
      const res = await generateRecommendations(selectedAssessmentId);
      setSuccess(
        res.generated_count > 0
          ? `Generated ${res.generated_count} rule-based recommendation(s) for categories with risk score ≥ 5.`
          : "All assessed categories scored below 5 (Low risk) — no new recommendations needed."
      );
      await loadData();
    } catch (err) {
      setError(
        extractApiError(
          err,
          "Could not generate recommendations. Make sure risk scores are calculated first."
        )
      );
    } finally {
      setGenerating(false);
    }
  }

  async function handleSave(recId: number) {
    const draft = drafts[recId];
    if (!draft) return;
    setError(null);
    setSuccess(null);
    setSavingId(recId);
    try {
      const updated = await updateRecommendation(recId, {
        owner: draft.owner.trim() || null,
        status: draft.status,
        due_date: draft.due_date || null,
        priority: draft.priority,
      });
      setRecommendations((prev) =>
        prev.map((item) => (item.id === updated.id ? updated : item))
      );
      setSuccess(`Updated recommendation "${updated.title}".`);
    } catch (err) {
      setError(extractApiError(err, "Could not update recommendation."));
    } finally {
      setSavingId(null);
    }
  }

  if (!canManage) {
    return (
      <div className="rounded-2xl border border-slate-800 bg-slate-900/70 p-8 text-center max-w-xl mx-auto my-8">
        <div className="mx-auto mb-4 flex h-12 w-12 items-center justify-center rounded-xl bg-amber-500/15 text-amber-400">
          <ShieldAlert className="h-6 w-6" />
        </div>
        <h1 className="text-xl font-bold text-white">
          Prevention Action Plan Restricted
        </h1>
        <p className="mt-2 text-sm text-slate-400">
          Rule-based remediation recommendations are managed by organisation
          admins and security officers.
        </p>
      </div>
    );
  }

  return (
    <div className="space-y-6">
      <div className="flex items-center gap-3">
        <div className="rounded-xl bg-sky-500/15 p-2.5 text-sky-400">
          <ShieldCheck className="h-6 w-6" />
        </div>
        <div>
          <h1 className="text-2xl font-bold tracking-tight text-white">
            Prevention &amp; Recommendations
          </h1>
          <p className="text-sm text-slate-400">
            Rule-based remediation actions generated for any risk category with
            score 5 or higher, with priority, owner, status, and due date
            tracking.
          </p>
        </div>
      </div>

      {error && (
        <div className="flex items-start gap-2 rounded-xl border border-rose-500/30 bg-rose-500/10 p-4 text-sm text-rose-300">
          <AlertCircle className="h-4 w-4 shrink-0 mt-0.5" />
          <span>{error}</span>
        </div>
      )}

      {success && (
        <div className="flex items-start gap-2 rounded-xl border border-emerald-500/30 bg-emerald-500/10 p-4 text-sm text-emerald-300">
          <CheckCircle2 className="h-4 w-4 shrink-0 mt-0.5" />
          <span>{success}</span>
        </div>
      )}

      <section className="rounded-xl border border-slate-800 bg-slate-900/70 p-5 flex flex-col lg:flex-row gap-4 lg:items-end justify-between">
        <div className="flex-1 flex flex-col sm:flex-row gap-3 sm:items-end">
          <div className="flex-1">
            <label
              htmlFor="recAssessment"
              className="block text-xs font-medium text-slate-300 mb-1.5"
            >
              Generate From Scored Assessment
            </label>
            <select
              id="recAssessment"
              value={selectedAssessmentId ?? ""}
              onChange={(e) =>
                setSelectedAssessmentId(
                  e.target.value ? Number(e.target.value) : null
                )
              }
              className="w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-sm text-white focus:border-emerald-500 focus:outline-none"
            >
              {assessments.length === 0 ? (
                <option value="">No assessments available</option>
              ) : (
                assessments.map((a) => (
                  <option key={a.assessment_id} value={a.assessment_id}>
                    {a.title} (
                    {a.overall_score !== null
                      ? `Score ${a.overall_score}/25`
                      : "Not scored"}
                    )
                  </option>
                ))
              )}
            </select>
          </div>
          <button
            type="button"
            disabled={generating || selectedAssessmentId === null}
            onClick={handleGenerate}
            className="inline-flex items-center justify-center gap-2 rounded-lg bg-sky-600 px-4 py-2 text-sm font-medium text-white hover:bg-sky-500 disabled:opacity-50 transition-colors"
          >
            <Sparkles className="h-4 w-4" />
            {generating ? "Generating..." : "Generate Recommendations"}
          </button>
        </div>

        <div className="flex flex-wrap gap-3">
          <div>
            <label
              htmlFor="statusFilter"
              className="block text-xs font-medium text-slate-400 mb-1"
            >
              Status
            </label>
            <select
              id="statusFilter"
              value={statusFilter}
              onChange={(e) =>
                setStatusFilter(e.target.value as RecommendationStatus | "")
              }
              className="rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-xs text-white focus:border-emerald-500 focus:outline-none"
            >
              <option value="">All statuses</option>
              <option value="open">open</option>
              <option value="in_progress">in_progress</option>
              <option value="completed">completed</option>
            </select>
          </div>

          <div>
            <label
              htmlFor="priorityFilter"
              className="block text-xs font-medium text-slate-400 mb-1"
            >
              Priority
            </label>
            <select
              id="priorityFilter"
              value={priorityFilter}
              onChange={(e) =>
                setPriorityFilter(e.target.value as PriorityLevel | "")
              }
              className="rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-xs text-white focus:border-emerald-500 focus:outline-none"
            >
              <option value="">All priorities</option>
              <option value="critical">critical</option>
              <option value="high">high</option>
              <option value="medium">medium</option>
              <option value="low">low</option>
            </select>
          </div>
        </div>
      </section>

      {loading ? (
        <p className="text-sm text-slate-400">Loading recommendations...</p>
      ) : recommendations.length === 0 ? (
        <div className="rounded-xl border border-slate-800 bg-slate-900/70 p-6 text-sm text-slate-400">
          No recommendations match the current filter. Calculate an
          assessment&apos;s risk score and click{" "}
          <strong className="text-slate-200">Generate Recommendations</strong>.
        </div>
      ) : (
        <div className="space-y-4">
          {recommendations.map((rec) => {
            const draft = drafts[rec.id] ?? {
              owner: rec.owner ?? "",
              status: rec.status,
              due_date: rec.due_date ?? "",
              priority: rec.priority,
            };

            return (
              <article
                key={rec.id}
                className="rounded-xl border border-slate-800 bg-slate-900/70 p-5 space-y-4"
              >
                <div className="flex flex-wrap items-start justify-between gap-2">
                  <div>
                    <span className="text-xs font-mono text-slate-400">
                      {rec.category}
                    </span>
                    <h2 className="text-base font-semibold text-white mt-0.5">
                      {rec.title}
                    </h2>
                  </div>
                  <span
                    className={`rounded-full border px-2.5 py-0.5 text-xs font-semibold uppercase ${priorityStyle(
                      draft.priority
                    )}`}
                  >
                    {draft.priority}
                  </span>
                </div>

                <p className="text-xs leading-relaxed text-slate-300">
                  {rec.description}
                </p>

                <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-5 items-end pt-3 border-t border-slate-800">
                  <div>
                    <label className="flex items-center gap-1 text-[11px] font-medium text-slate-400 mb-1">
                      <UserCheck className="h-3 w-3" />
                      Owner
                    </label>
                    <input
                      type="text"
                      value={draft.owner}
                      onChange={(e) =>
                        setDrafts((prev) => ({
                          ...prev,
                          [rec.id]: { ...draft, owner: e.target.value },
                        }))
                      }
                      placeholder="Assign owner"
                      className="w-full rounded-lg border border-slate-700 bg-slate-950 px-2.5 py-1.5 text-xs text-white focus:border-emerald-500 focus:outline-none"
                    />
                  </div>

                  <div>
                    <label className="flex items-center gap-1 text-[11px] font-medium text-slate-400 mb-1">
                      <Calendar className="h-3 w-3" />
                      Due Date
                    </label>
                    <input
                      type="date"
                      value={draft.due_date}
                      onChange={(e) =>
                        setDrafts((prev) => ({
                          ...prev,
                          [rec.id]: { ...draft, due_date: e.target.value },
                        }))
                      }
                      className="w-full rounded-lg border border-slate-700 bg-slate-950 px-2.5 py-1.5 text-xs text-white focus:border-emerald-500 focus:outline-none"
                    />
                  </div>

                  <div>
                    <label className="block text-[11px] font-medium text-slate-400 mb-1">
                      Status
                    </label>
                    <select
                      value={draft.status}
                      onChange={(e) =>
                        setDrafts((prev) => ({
                          ...prev,
                          [rec.id]: {
                            ...draft,
                            status: e.target.value as RecommendationStatus,
                          },
                        }))
                      }
                      className="w-full rounded-lg border border-slate-700 bg-slate-950 px-2.5 py-1.5 text-xs text-white focus:border-emerald-500 focus:outline-none"
                    >
                      <option value="open">open</option>
                      <option value="in_progress">in_progress</option>
                      <option value="completed">completed</option>
                    </select>
                  </div>

                  <div>
                    <label className="block text-[11px] font-medium text-slate-400 mb-1">
                      Priority
                    </label>
                    <select
                      value={draft.priority}
                      onChange={(e) =>
                        setDrafts((prev) => ({
                          ...prev,
                          [rec.id]: {
                            ...draft,
                            priority: e.target.value as PriorityLevel,
                          },
                        }))
                      }
                      className="w-full rounded-lg border border-slate-700 bg-slate-950 px-2.5 py-1.5 text-xs text-white focus:border-emerald-500 focus:outline-none"
                    >
                      <option value="critical">critical</option>
                      <option value="high">high</option>
                      <option value="medium">medium</option>
                      <option value="low">low</option>
                    </select>
                  </div>

                  <div>
                    <button
                      type="button"
                      disabled={savingId === rec.id}
                      onClick={() => handleSave(rec.id)}
                      className="w-full inline-flex items-center justify-center gap-1.5 rounded-lg bg-emerald-600 px-3 py-1.5 text-xs font-medium text-white hover:bg-emerald-500 disabled:opacity-50 transition-colors"
                    >
                      <Save className="h-3.5 w-3.5" />
                      {savingId === rec.id ? "Saving..." : "Save"}
                    </button>
                  </div>
                </div>
              </article>
            );
          })}
        </div>
      )}
    </div>
  );
}
