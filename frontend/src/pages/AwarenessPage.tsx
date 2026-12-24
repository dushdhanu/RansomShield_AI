import { BookOpen } from "lucide-react";

export default function AwarenessPage() {
  return (
    <div className="space-y-6">
      <div className="flex items-center gap-3">
        <div className="rounded-xl bg-violet-500/15 p-2.5 text-violet-400">
          <BookOpen className="h-6 w-6" />
        </div>
        <div>
          <h1 className="text-2xl font-bold tracking-tight text-white">
            Employee Awareness
          </h1>
          <p className="text-sm text-slate-400">
            Placeholder page — employees will complete awareness questions and
            view only their own answers.
          </p>
        </div>
      </div>

      <div className="rounded-xl border border-slate-800 bg-slate-900/70 p-6">
        <p className="text-sm text-slate-300">
          Awareness quiz questions and private employee submission history will
          appear here once the awareness API is implemented.
        </p>
      </div>
    </div>
  );
}
