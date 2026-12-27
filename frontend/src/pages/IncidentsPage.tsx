import { useCallback, useEffect, useState, type FormEvent } from "react";
import {
  AlertCircle,
  CheckCircle2,
  Plus,
  Save,
  Siren,
} from "lucide-react";

import { useAuth } from "../context/AuthContext";
import {
  createIncident,
  extractApiError,
  fetchIncident,
  fetchIncidents,
  updateIncident,
  type Incident,
  type IncidentStatus,
  type PriorityLevel,
} from "../lib/api";

function severityStyle(severity: PriorityLevel): string {
  switch (severity) {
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

function statusStyle(status: IncidentStatus): string {
  switch (status) {
    case "open":
      return "bg-rose-500/15 text-rose-300";
    case "contained":
      return "bg-amber-500/15 text-amber-300";
    case "recovering":
      return "bg-sky-500/15 text-sky-300";
    case "resolved":
      return "bg-emerald-500/15 text-emerald-300";
  }
}

export default function IncidentsPage() {
  const { user } = useAuth();
  const canUpdate = user?.role === "admin" || user?.role === "security_officer";

  const [incidents, setIncidents] = useState<Incident[]>([]);
  const [selectedId, setSelectedId] = useState<number | null>(null);
  const [selectedIncident, setSelectedIncident] = useState<Incident | null>(
    null
  );

  const [statusFilter, setStatusFilter] = useState<IncidentStatus | "">("");
  const [severityFilter, setSeverityFilter] = useState<PriorityLevel | "">("");

  const [title, setTitle] = useState("");
  const [description, setDescription] = useState("");
  const [severity, setSeverity] = useState<PriorityLevel>("high");

  const [editStatus, setEditStatus] = useState<IncidentStatus>("open");
  const [editSeverity, setEditSeverity] = useState<PriorityLevel>("high");
  const [editDescription, setEditDescription] = useState("");

  const [loading, setLoading] = useState(true);
  const [loadingDetail, setLoadingDetail] = useState(false);
  const [creating, setCreating] = useState(false);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [success, setSuccess] = useState<string | null>(null);

  const loadIncidents = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const list = await fetchIncidents({
        status: statusFilter || undefined,
        severity: severityFilter || undefined,
      });
      setIncidents(list);
      setSelectedId((prev) => {
        if (prev && list.some((i) => i.id === prev)) return prev;
        return list.length > 0 ? list[0].id : null;
      });
    } catch (err) {
      setError(extractApiError(err, "Failed to load incidents."));
    } finally {
      setLoading(false);
    }
  }, [statusFilter, severityFilter]);

  useEffect(() => {
    void loadIncidents();
  }, [loadIncidents]);

  useEffect(() => {
    if (selectedId === null) {
      setSelectedIncident(null);
      return;
    }

    let active = true;
    setLoadingDetail(true);
    fetchIncident(selectedId)
      .then((item) => {
        if (!active) return;
        setSelectedIncident(item);
        setEditStatus(item.status);
        setEditSeverity(item.severity);
        setEditDescription(item.description);
      })
      .catch((err) => {
        if (active) {
          setError(extractApiError(err, "Failed to load incident details."));
        }
      })
      .finally(() => {
        if (active) setLoadingDetail(false);
      });

    return () => {
      active = false;
    };
  }, [selectedId]);

  async function handleCreate(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setError(null);
    setSuccess(null);
    setCreating(true);
    try {
      const created = await createIncident({ title, description, severity });
      setIncidents((prev) => [created, ...prev]);
      setSelectedId(created.id);
      setTitle("");
      setDescription("");
      setSeverity("high");
      setSuccess(`Incident "${created.title}" reported and logged.`);
    } catch (err) {
      setError(extractApiError(err, "Could not report incident."));
    } finally {
      setCreating(false);
    }
  }

  async function handleUpdate(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!selectedIncident) return;
    setError(null);
    setSuccess(null);
    setSaving(true);
    try {
      const updated = await updateIncident(selectedIncident.id, {
        status: editStatus,
        severity: editSeverity,
        description: editDescription,
      });
      setSelectedIncident(updated);
      setIncidents((prev) =>
        prev.map((item) => (item.id === updated.id ? updated : item))
      );
      setSuccess(`Updated incident "${updated.title}" to status "${updated.status}".`);
    } catch (err) {
      setError(extractApiError(err, "Could not update incident."));
    } finally {
      setSaving(false);
    }
  }

  return (
    <div className="space-y-6">
      <div className="flex items-center gap-3">
        <div className="rounded-xl bg-rose-500/15 p-2.5 text-rose-400">
          <Siren className="h-6 w-6" />
        </div>
        <div>
          <h1 className="text-2xl font-bold tracking-tight text-white">
            Incident Tracking
          </h1>
          <p className="text-sm text-slate-400">
            Report suspected ransomware events and track containment, recovery,
            and resolution with audit logging.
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
        <h2 className="text-base font-semibold text-white mb-4 flex items-center gap-2">
          <Plus className="h-4 w-4 text-rose-400" />
          Report Suspected Incident
        </h2>
        <form onSubmit={handleCreate} className="grid gap-4 sm:grid-cols-3">
          <div className="sm:col-span-2">
            <label
              htmlFor="incidentTitle"
              className="block text-xs font-medium text-slate-300 mb-1.5"
            >
              Title
            </label>
            <input
              id="incidentTitle"
              type="text"
              required
              minLength={3}
              value={title}
              onChange={(e) => setTitle(e.target.value)}
              placeholder="e.g., Suspicious file encryption alert on Finance PC"
              className="w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-sm text-white placeholder-slate-500 focus:border-emerald-500 focus:outline-none"
            />
          </div>

          <div>
            <label
              htmlFor="incidentSeverity"
              className="block text-xs font-medium text-slate-300 mb-1.5"
            >
              Severity
            </label>
            <select
              id="incidentSeverity"
              value={severity}
              onChange={(e) => setSeverity(e.target.value as PriorityLevel)}
              className="w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-sm text-white focus:border-emerald-500 focus:outline-none"
            >
              <option value="low">low</option>
              <option value="medium">medium</option>
              <option value="high">high</option>
              <option value="critical">critical</option>
            </select>
          </div>

          <div className="sm:col-span-3">
            <label
              htmlFor="incidentDescription"
              className="block text-xs font-medium text-slate-300 mb-1.5"
            >
              Description
            </label>
            <textarea
              id="incidentDescription"
              required
              minLength={5}
              rows={3}
              value={description}
              onChange={(e) => setDescription(e.target.value)}
              placeholder="Describe what was observed, affected workstation/share, and immediate actions taken..."
              className="w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-sm text-white placeholder-slate-500 focus:border-emerald-500 focus:outline-none"
            />
          </div>

          <div className="sm:col-span-3 flex justify-end">
            <button
              type="submit"
              disabled={creating}
              className="inline-flex items-center gap-2 rounded-lg bg-rose-600 px-4 py-2 text-sm font-medium text-white hover:bg-rose-500 disabled:opacity-50 transition-colors"
            >
              <Siren className="h-4 w-4" />
              {creating ? "Reporting..." : "Report Incident"}
            </button>
          </div>
        </form>
      </section>

      <div className="flex flex-wrap gap-3">
        <select
          aria-label="Filter by status"
          value={statusFilter}
          onChange={(e) =>
            setStatusFilter(e.target.value as IncidentStatus | "")
          }
          className="rounded-lg border border-slate-700 bg-slate-900 px-3 py-2 text-xs text-white focus:border-emerald-500 focus:outline-none"
        >
          <option value="">All statuses</option>
          <option value="open">open</option>
          <option value="contained">contained</option>
          <option value="recovering">recovering</option>
          <option value="resolved">resolved</option>
        </select>

        <select
          aria-label="Filter by severity"
          value={severityFilter}
          onChange={(e) =>
            setSeverityFilter(e.target.value as PriorityLevel | "")
          }
          className="rounded-lg border border-slate-700 bg-slate-900 px-3 py-2 text-xs text-white focus:border-emerald-500 focus:outline-none"
        >
          <option value="">All severities</option>
          <option value="critical">critical</option>
          <option value="high">high</option>
          <option value="medium">medium</option>
          <option value="low">low</option>
        </select>
      </div>

      {loading ? (
        <p className="text-sm text-slate-400">Loading incidents...</p>
      ) : incidents.length === 0 ? (
        <div className="rounded-xl border border-slate-800 bg-slate-900/70 p-6 text-sm text-slate-400">
          No incidents recorded yet.
        </div>
      ) : (
        <div className="grid gap-6 lg:grid-cols-5">
          <div className="lg:col-span-2 space-y-2">
            {incidents.map((item) => (
              <button
                key={item.id}
                type="button"
                onClick={() => setSelectedId(item.id)}
                className={`w-full rounded-xl border p-4 text-left transition-colors ${
                  selectedId === item.id
                    ? "border-rose-500/60 bg-rose-500/10"
                    : "border-slate-800 bg-slate-900/70 hover:border-slate-700"
                }`}
              >
                <div className="flex items-start justify-between gap-2">
                  <p className="text-sm font-semibold text-white">
                    {item.title}
                  </p>
                  <span
                    className={`rounded-full border px-2 py-0.5 text-[10px] font-semibold uppercase ${severityStyle(
                      item.severity
                    )}`}
                  >
                    {item.severity}
                  </span>
                </div>
                <div className="mt-2 flex items-center justify-between text-xs">
                  <span
                    className={`rounded-full px-2 py-0.5 text-[11px] font-medium ${statusStyle(
                      item.status
                    )}`}
                  >
                    {item.status}
                  </span>
                  <span className="text-slate-400">#{item.id}</span>
                </div>
              </button>
            ))}
          </div>

          <div className="lg:col-span-3">
            {loadingDetail ? (
              <div className="rounded-xl border border-slate-800 bg-slate-900/70 p-6 text-sm text-slate-400">
                Loading incident details...
              </div>
            ) : selectedIncident ? (
              <div className="rounded-xl border border-slate-800 bg-slate-900/70 p-6 space-y-4">
                <div className="flex flex-wrap items-start justify-between gap-2">
                  <div>
                    <p className="text-xs font-mono text-slate-400">
                      Incident #{selectedIncident.id}
                    </p>
                    <h2 className="text-lg font-bold text-white">
                      {selectedIncident.title}
                    </h2>
                  </div>
                  <span
                    className={`rounded-full border px-2.5 py-0.5 text-xs font-semibold uppercase ${severityStyle(
                      selectedIncident.severity
                    )}`}
                  >
                    {selectedIncident.severity}
                  </span>
                </div>

                {canUpdate ? (
                  <form onSubmit={handleUpdate} className="space-y-4">
                    <div className="grid gap-3 sm:grid-cols-2">
                      <div>
                        <label className="block text-xs font-medium text-slate-400 mb-1">
                          Status
                        </label>
                        <select
                          value={editStatus}
                          onChange={(e) =>
                            setEditStatus(e.target.value as IncidentStatus)
                          }
                          className="w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-xs text-white focus:border-emerald-500 focus:outline-none"
                        >
                          <option value="open">open</option>
                          <option value="contained">contained</option>
                          <option value="recovering">recovering</option>
                          <option value="resolved">resolved</option>
                        </select>
                      </div>

                      <div>
                        <label className="block text-xs font-medium text-slate-400 mb-1">
                          Severity
                        </label>
                        <select
                          value={editSeverity}
                          onChange={(e) =>
                            setEditSeverity(e.target.value as PriorityLevel)
                          }
                          className="w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-xs text-white focus:border-emerald-500 focus:outline-none"
                        >
                          <option value="low">low</option>
                          <option value="medium">medium</option>
                          <option value="high">high</option>
                          <option value="critical">critical</option>
                        </select>
                      </div>
                    </div>

                    <div>
                      <label className="block text-xs font-medium text-slate-400 mb-1">
                        Description &amp; Notes
                      </label>
                      <textarea
                        rows={4}
                        required
                        minLength={5}
                        value={editDescription}
                        onChange={(e) => setEditDescription(e.target.value)}
                        className="w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-sm text-white focus:border-emerald-500 focus:outline-none"
                      />
                    </div>

                    <div className="flex items-center justify-between pt-2 border-t border-slate-800 text-xs text-slate-400">
                      <span>
                        {selectedIncident.resolved_at
                          ? `Resolved: ${new Date(
                              selectedIncident.resolved_at
                            ).toLocaleString()}`
                          : "Not resolved yet"}
                      </span>
                      <button
                        type="submit"
                        disabled={saving}
                        className="inline-flex items-center gap-1.5 rounded-lg bg-emerald-600 px-4 py-2 text-xs font-medium text-white hover:bg-emerald-500 disabled:opacity-50 transition-colors"
                      >
                        <Save className="h-3.5 w-3.5" />
                        {saving ? "Saving..." : "Update Incident"}
                      </button>
                    </div>
                  </form>
                ) : (
                  <div className="space-y-3 text-sm text-slate-300">
                    <p className="whitespace-pre-wrap">
                      {selectedIncident.description}
                    </p>
                    <p className="text-xs text-slate-400 pt-2 border-t border-slate-800">
                      Status:{" "}
                      <strong className="text-white">
                        {selectedIncident.status}
                      </strong>{" "}
                      — Updates are handled by your organisation&apos;s admin or
                      security officer.
                    </p>
                  </div>
                )}
              </div>
            ) : null}
          </div>
        </div>
      )}
    </div>
  );
}
