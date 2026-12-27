import { useCallback, useEffect, useMemo, useState, type FormEvent } from "react";
import {
  AlertCircle,
  CheckCircle2,
  ClipboardCheck,
  Plus,
  Send,
  ShieldAlert,
} from "lucide-react";

import { useAuth } from "../context/AuthContext";
import {
  createAssessment,
  extractApiError,
  fetchAssessmentDetail,
  fetchAssessments,
  submitAssessmentAnswers,
  type Assessment,
  type OrgAnswerValue,
  type Question,
} from "../lib/api";

const CATEGORY_META: Record<string, { label: string; impact: number }> = {
  backup: { label: "Backup & Recovery", impact: 5 },
  access_mfa: { label: "Access Control & MFA", impact: 5 },
  patching: { label: "Patch Management", impact: 4 },
  endpoint: { label: "Endpoint Protection", impact: 4 },
  incident_response: { label: "Incident Response", impact: 4 },
  awareness: { label: "Security Awareness", impact: 3 },
};

const ORG_OPTIONS: { value: OrgAnswerValue; label: string }[] = [
  { value: "yes", label: "Yes" },
  { value: "partial", label: "Partial" },
  { value: "no", label: "No" },
  { value: "not_sure", label: "Not Sure" },
];

export default function AssessmentPage() {
  const { user } = useAuth();
  const canManage = user?.role === "admin" || user?.role === "security_officer";

  const [assessments, setAssessments] = useState<Assessment[]>([]);
  const [selectedId, setSelectedId] = useState<number | null>(null);
  const [questions, setQuestions] = useState<Question[]>([]);
  const [answers, setAnswers] = useState<Record<number, OrgAnswerValue>>({});
  const [notes, setNotes] = useState<Record<number, string>>({});

  const [newTitle, setNewTitle] = useState("");
  const [loadingList, setLoadingList] = useState(true);
  const [loadingDetail, setLoadingDetail] = useState(false);
  const [creating, setCreating] = useState(false);
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [success, setSuccess] = useState<string | null>(null);

  const loadList = useCallback(async () => {
    if (!canManage) {
      setLoadingList(false);
      return;
    }
    setLoadingList(true);
    setError(null);
    try {
      const list = await fetchAssessments("organisation");
      setAssessments(list);
      setSelectedId((prev) => {
        if (prev && list.some((a) => a.id === prev)) return prev;
        return list.length > 0 ? list[0].id : null;
      });
    } catch (err) {
      setError(extractApiError(err, "Failed to load organisation assessments."));
    } finally {
      setLoadingList(false);
    }
  }, [canManage]);

  useEffect(() => {
    void loadList();
  }, [loadList]);

  useEffect(() => {
    if (!canManage || selectedId === null) {
      setQuestions([]);
      setAnswers({});
      setNotes({});
      return;
    }

    let active = true;
    setLoadingDetail(true);
    setError(null);
    setSuccess(null);

    fetchAssessmentDetail(selectedId)
      .then((detail) => {
        if (!active) return;
        setQuestions(detail.questions);
        const nextAnswers: Record<number, OrgAnswerValue> = {};
        const nextNotes: Record<number, string> = {};
        for (const ans of detail.my_answers) {
          if (
            ans.answer_value === "yes" ||
            ans.answer_value === "partial" ||
            ans.answer_value === "no" ||
            ans.answer_value === "not_sure"
          ) {
            nextAnswers[ans.question_id] = ans.answer_value;
          }
          if (ans.notes) {
            nextNotes[ans.question_id] = ans.notes;
          }
        }
        setAnswers(nextAnswers);
        setNotes(nextNotes);
      })
      .catch((err) => {
        if (active) {
          setError(extractApiError(err, "Failed to load assessment questions."));
        }
      })
      .finally(() => {
        if (active) setLoadingDetail(false);
      });

    return () => {
      active = false;
    };
  }, [canManage, selectedId]);

  const groupedQuestions = useMemo(() => {
    const groups: Record<string, Question[]> = {};
    for (const q of questions) {
      if (!groups[q.category]) groups[q.category] = [];
      groups[q.category].push(q);
    }
    return groups;
  }, [questions]);

  const answeredCount = useMemo(
    () => questions.filter((q) => Boolean(answers[q.id])).length,
    [questions, answers]
  );

  async function handleAssign(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setError(null);
    setSuccess(null);
    setCreating(true);
    try {
      const created = await createAssessment({
        title: newTitle,
        assessment_type: "organisation",
      });
      setAssessments((prev) => [created, ...prev]);
      setSelectedId(created.id);
      setNewTitle("");
      setSuccess(`Assigned organisation assessment "${created.title}".`);
    } catch (err) {
      setError(extractApiError(err, "Could not create assessment."));
    } finally {
      setCreating(false);
    }
  }

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (selectedId === null) return;
    setError(null);
    setSuccess(null);

    const payload = questions
      .filter((q) => Boolean(answers[q.id]))
      .map((q) => ({
        question_id: q.id,
        answer_value: answers[q.id],
        notes: notes[q.id]?.trim() || undefined,
      }));

    if (payload.length === 0) {
      setError("Please answer at least one question before submitting.");
      return;
    }

    setSubmitting(true);
    try {
      const res = await submitAssessmentAnswers(selectedId, payload);
      setAssessments((prev) =>
        prev.map((a) => (a.id === res.assessment.id ? res.assessment : a))
      );
      setSuccess(
        `Saved ${res.submitted_count} answer(s) for "${res.assessment.title}".`
      );
    } catch (err) {
      setError(extractApiError(err, "Failed to submit assessment answers."));
    } finally {
      setSubmitting(false);
    }
  }

  if (!canManage) {
    return (
      <div className="rounded-2xl border border-slate-800 bg-slate-900/70 p-8 text-center max-w-xl mx-auto my-8">
        <div className="mx-auto mb-4 flex h-12 w-12 items-center justify-center rounded-xl bg-amber-500/15 text-amber-400">
          <ShieldAlert className="h-6 w-6" />
        </div>
        <h1 className="text-xl font-bold text-white">
          Organisation Assessments Restricted
        </h1>
        <p className="mt-2 text-sm text-slate-400">
          Only organisation admins and security officers can manage and submit
          organisation-level ransomware risk assessments. Please use{" "}
          <span className="text-slate-200 font-medium">Employee Awareness</span>{" "}
          to complete your assigned awareness questionnaire.
        </p>
      </div>
    );
  }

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
            Assign and complete ransomware readiness assessments across all 6
            security domains.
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

      <section className="rounded-xl border border-slate-800 bg-slate-900/70 p-5">
        <form
          onSubmit={handleAssign}
          className="flex flex-col sm:flex-row gap-3 items-stretch sm:items-end"
        >
          <div className="flex-1">
            <label
              htmlFor="orgAssessmentTitle"
              className="block text-xs font-medium text-slate-300 mb-1.5"
            >
              Assign New Organisation Assessment
            </label>
            <input
              id="orgAssessmentTitle"
              type="text"
              required
              minLength={2}
              value={newTitle}
              onChange={(e) => setNewTitle(e.target.value)}
              placeholder="e.g., Q1 2026 Ransomware Readiness Review"
              className="w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-sm text-white placeholder-slate-500 focus:border-emerald-500 focus:outline-none"
            />
          </div>
          <button
            type="submit"
            disabled={creating}
            className="inline-flex items-center justify-center gap-2 rounded-lg bg-emerald-600 px-4 py-2 text-sm font-medium text-white hover:bg-emerald-500 disabled:opacity-50 transition-colors"
          >
            <Plus className="h-4 w-4" />
            {creating ? "Assigning..." : "Assign Assessment"}
          </button>
        </form>
      </section>

      {loadingList ? (
        <p className="text-sm text-slate-400">Loading assessments...</p>
      ) : assessments.length === 0 ? (
        <div className="rounded-xl border border-slate-800 bg-slate-900/70 p-6 text-sm text-slate-400">
          No organisation assessments yet. Assign one above to begin.
        </div>
      ) : (
        <>
          <div className="flex flex-wrap gap-2">
            {assessments.map((item) => (
              <button
                key={item.id}
                type="button"
                onClick={() => setSelectedId(item.id)}
                className={`rounded-lg border px-3.5 py-2 text-left text-xs transition-colors ${
                  selectedId === item.id
                    ? "border-emerald-500/60 bg-emerald-500/15 text-emerald-200"
                    : "border-slate-800 bg-slate-900/70 text-slate-300 hover:border-slate-700"
                }`}
              >
                <p className="font-semibold">{item.title}</p>
                <p className="text-[11px] text-slate-400 mt-0.5">
                  Status: {item.status}
                </p>
              </button>
            ))}
          </div>

          {loadingDetail ? (
            <p className="text-sm text-slate-400">Loading questionnaire...</p>
          ) : (
            <form onSubmit={handleSubmit} className="space-y-6">
              <div className="flex items-center justify-between rounded-xl border border-slate-800 bg-slate-900/70 px-5 py-3">
                <span className="text-xs text-slate-300">
                  Progress:{" "}
                  <strong className="text-white">
                    {answeredCount} / {questions.length}
                  </strong>{" "}
                  questions answered
                </span>
                <button
                  type="submit"
                  disabled={submitting || answeredCount === 0}
                  className="inline-flex items-center gap-2 rounded-lg bg-emerald-600 px-4 py-2 text-xs font-medium text-white hover:bg-emerald-500 disabled:opacity-50 transition-colors"
                >
                  <Send className="h-3.5 w-3.5" />
                  {submitting ? "Submitting..." : "Submit Answers"}
                </button>
              </div>

              {Object.entries(groupedQuestions).map(([category, catQuestions]) => {
                const meta = CATEGORY_META[category] ?? {
                  label: category,
                  impact: 0,
                };
                return (
                  <section
                    key={category}
                    className="rounded-xl border border-slate-800 bg-slate-900/70 p-5 space-y-4"
                  >
                    <div className="flex items-center justify-between border-b border-slate-800 pb-3">
                      <h2 className="text-base font-semibold text-white">
                        {meta.label}
                      </h2>
                      <span className="rounded-full bg-slate-800 px-2.5 py-0.5 text-xs font-medium text-slate-300">
                        Impact {meta.impact}/5
                      </span>
                    </div>

                    <div className="space-y-4">
                      {catQuestions.map((q) => (
                        <div
                          key={q.id}
                          className="rounded-lg border border-slate-800 bg-slate-950/60 p-4 space-y-3"
                        >
                          <div>
                            <p className="text-sm font-medium text-white">
                              {q.prompt}
                            </p>
                            {q.help_text && (
                              <p className="mt-1 text-xs text-slate-400">
                                {q.help_text}
                              </p>
                            )}
                          </div>

                          <div className="flex flex-wrap gap-2">
                            {ORG_OPTIONS.map((opt) => {
                              const selected = answers[q.id] === opt.value;
                              return (
                                <button
                                  key={opt.value}
                                  type="button"
                                  onClick={() =>
                                    setAnswers((prev) => ({
                                      ...prev,
                                      [q.id]: opt.value,
                                    }))
                                  }
                                  className={`rounded-lg border px-3 py-1.5 text-xs font-medium transition-colors ${
                                    selected
                                      ? "border-emerald-500 bg-emerald-500/20 text-emerald-200"
                                      : "border-slate-700 bg-slate-900 text-slate-300 hover:border-slate-600"
                                  }`}
                                >
                                  {opt.label}
                                </button>
                              );
                            })}
                          </div>

                          <input
                            type="text"
                            value={notes[q.id] ?? ""}
                            onChange={(e) =>
                              setNotes((prev) => ({
                                ...prev,
                                [q.id]: e.target.value,
                              }))
                            }
                            placeholder="Optional evidence or notes..."
                            className="w-full rounded-lg border border-slate-800 bg-slate-900/80 px-3 py-1.5 text-xs text-slate-200 placeholder-slate-500 focus:border-emerald-500 focus:outline-none"
                          />
                        </div>
                      ))}
                    </div>
                  </section>
                );
              })}
            </form>
          )}
        </>
      )}
    </div>
  );
}
