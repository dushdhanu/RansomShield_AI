import { useCallback, useEffect, useMemo, useState, type FormEvent } from "react";
import {
  AlertCircle,
  BookOpen,
  CheckCircle2,
  Lock,
  Plus,
  Send,
} from "lucide-react";

import { useAuth } from "../context/AuthContext";
import {
  createAssessment,
  extractApiError,
  fetchAssessmentDetail,
  fetchAssessments,
  submitAssessmentAnswers,
  type Assessment,
  type AwarenessAnswerValue,
  type Question,
} from "../lib/api";

const AWARENESS_OPTIONS: { value: AwarenessAnswerValue; label: string }[] = [
  { value: "correct", label: "Follow Safe Action (Correct)" },
  { value: "wrong", label: "Take Risky Action (Wrong)" },
];

export default function AwarenessPage() {
  const { user } = useAuth();
  const canAssign = user?.role === "admin" || user?.role === "security_officer";

  const [assessments, setAssessments] = useState<Assessment[]>([]);
  const [selectedId, setSelectedId] = useState<number | null>(null);
  const [questions, setQuestions] = useState<Question[]>([]);
  const [answers, setAnswers] = useState<Record<number, AwarenessAnswerValue>>(
    {}
  );

  const [newTitle, setNewTitle] = useState("");
  const [loadingList, setLoadingList] = useState(true);
  const [loadingDetail, setLoadingDetail] = useState(false);
  const [creating, setCreating] = useState(false);
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [success, setSuccess] = useState<string | null>(null);

  const loadList = useCallback(async () => {
    setLoadingList(true);
    setError(null);
    try {
      const list = await fetchAssessments("awareness");
      setAssessments(list);
      setSelectedId((prev) => {
        if (prev && list.some((a) => a.id === prev)) return prev;
        return list.length > 0 ? list[0].id : null;
      });
    } catch (err) {
      setError(extractApiError(err, "Failed to load awareness assessments."));
    } finally {
      setLoadingList(false);
    }
  }, []);

  useEffect(() => {
    void loadList();
  }, [loadList]);

  useEffect(() => {
    if (selectedId === null) {
      setQuestions([]);
      setAnswers({});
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
        const nextAnswers: Record<number, AwarenessAnswerValue> = {};
        for (const ans of detail.my_answers) {
          if (ans.answer_value === "correct" || ans.answer_value === "wrong") {
            nextAnswers[ans.question_id] = ans.answer_value;
          }
        }
        setAnswers(nextAnswers);
      })
      .catch((err) => {
        if (active) {
          setError(extractApiError(err, "Failed to load awareness questions."));
        }
      })
      .finally(() => {
        if (active) setLoadingDetail(false);
      });

    return () => {
      active = false;
    };
  }, [selectedId]);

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
        assessment_type: "awareness",
      });
      setAssessments((prev) => [created, ...prev]);
      setSelectedId(created.id);
      setNewTitle("");
      setSuccess(`Assigned awareness questionnaire "${created.title}".`);
    } catch (err) {
      setError(extractApiError(err, "Could not assign awareness questionnaire."));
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
      }));

    if (payload.length === 0) {
      setError("Please answer at least one awareness question before submitting.");
      return;
    }

    setSubmitting(true);
    try {
      const res = await submitAssessmentAnswers(selectedId, payload);
      setSuccess(
        `Saved ${res.submitted_count} private awareness answer(s) for "${res.assessment.title}".`
      );
    } catch (err) {
      setError(extractApiError(err, "Failed to submit awareness answers."));
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <div className="space-y-6">
      <div className="flex items-center gap-3">
        <div className="rounded-xl bg-violet-500/15 p-2.5 text-violet-400">
          <BookOpen className="h-6 w-6" />
        </div>
        <div>
          <h1 className="text-2xl font-bold tracking-tight text-white">
            Employee Awareness Questionnaire
          </h1>
          <p className="text-sm text-slate-400">
            Complete ransomware &amp; phishing readiness scenarios. Your
            individual answers remain private to your account.
          </p>
        </div>
      </div>

      <div className="flex items-center gap-2 rounded-xl border border-slate-800 bg-slate-900/60 px-4 py-3 text-xs text-slate-300">
        <Lock className="h-4 w-4 text-emerald-400 shrink-0" />
        <span>
          Privacy notice: You can only view and update your own awareness
          answers.
        </span>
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

      {canAssign && (
        <section className="rounded-xl border border-slate-800 bg-slate-900/70 p-5">
          <form
            onSubmit={handleAssign}
            className="flex flex-col sm:flex-row gap-3 items-stretch sm:items-end"
          >
            <div className="flex-1">
              <label
                htmlFor="awarenessTitle"
                className="block text-xs font-medium text-slate-300 mb-1.5"
              >
                Assign New Employee Awareness Cycle
              </label>
              <input
                id="awarenessTitle"
                type="text"
                required
                minLength={2}
                value={newTitle}
                onChange={(e) => setNewTitle(e.target.value)}
                placeholder="e.g., Q1 2026 Phishing & Ransomware Check"
                className="w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-sm text-white placeholder-slate-500 focus:border-emerald-500 focus:outline-none"
              />
            </div>
            <button
              type="submit"
              disabled={creating}
              className="inline-flex items-center justify-center gap-2 rounded-lg bg-violet-600 px-4 py-2 text-sm font-medium text-white hover:bg-violet-500 disabled:opacity-50 transition-colors"
            >
              <Plus className="h-4 w-4" />
              {creating ? "Assigning..." : "Assign Awareness"}
            </button>
          </form>
        </section>
      )}

      {loadingList ? (
        <p className="text-sm text-slate-400">Loading awareness questionnaires...</p>
      ) : assessments.length === 0 ? (
        <div className="rounded-xl border border-slate-800 bg-slate-900/70 p-6 text-sm text-slate-400">
          No awareness questionnaires have been assigned to your organisation
          yet.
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
                    ? "border-violet-500/60 bg-violet-500/15 text-violet-200"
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
            <p className="text-sm text-slate-400">Loading scenarios...</p>
          ) : (
            <form onSubmit={handleSubmit} className="space-y-4">
              <div className="flex items-center justify-between rounded-xl border border-slate-800 bg-slate-900/70 px-5 py-3">
                <span className="text-xs text-slate-300">
                  Progress:{" "}
                  <strong className="text-white">
                    {answeredCount} / {questions.length}
                  </strong>{" "}
                  scenarios answered
                </span>
                <button
                  type="submit"
                  disabled={submitting || answeredCount === 0}
                  className="inline-flex items-center gap-2 rounded-lg bg-violet-600 px-4 py-2 text-xs font-medium text-white hover:bg-violet-500 disabled:opacity-50 transition-colors"
                >
                  <Send className="h-3.5 w-3.5" />
                  {submitting ? "Submitting..." : "Submit My Answers"}
                </button>
              </div>

              {questions.map((q, index) => (
                <div
                  key={q.id}
                  className="rounded-xl border border-slate-800 bg-slate-900/70 p-5 space-y-3"
                >
                  <div>
                    <span className="text-xs font-mono text-violet-300">
                      Question {index + 1}
                    </span>
                    <p className="mt-1 text-sm font-medium text-white">
                      {q.prompt}
                    </p>
                    {q.help_text && (
                      <p className="mt-1 text-xs text-slate-400">
                        {q.help_text}
                      </p>
                    )}
                  </div>

                  <div className="flex flex-wrap gap-2">
                    {AWARENESS_OPTIONS.map((opt) => {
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
                          className={`rounded-lg border px-3.5 py-2 text-xs font-medium transition-colors ${
                            selected
                              ? opt.value === "correct"
                                ? "border-emerald-500 bg-emerald-500/20 text-emerald-200"
                                : "border-amber-500 bg-amber-500/20 text-amber-200"
                              : "border-slate-700 bg-slate-950 text-slate-300 hover:border-slate-600"
                          }`}
                        >
                          {opt.label}
                        </button>
                      );
                    })}
                  </div>
                </div>
              ))}
            </form>
          )}
        </>
      )}
    </div>
  );
}
