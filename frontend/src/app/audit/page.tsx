"use client";

import React, { useEffect, useState } from "react";
import AppShell from "@/components/AppShell";
import { apiFetch, getStoredStartupId } from "@/lib/api";
import { ShieldAlert, Filter } from "lucide-react";

export default function AuditPage() {
  const [logs, setLogs] = useState<any[]>([]);
  const [actorFilter, setActorFilter] = useState("");
  const [eventFilter, setEventFilter] = useState("");
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    loadLogs();
    const onStartupChanged = () => loadLogs();
    window.addEventListener("foundstack:startup-changed", onStartupChanged);
    return () => window.removeEventListener("foundstack:startup-changed", onStartupChanged);
  }, [actorFilter]);

  async function loadLogs() {
    setError(null);
    try {
      const startupId = getStoredStartupId();
      const params = new URLSearchParams();
      if (startupId) params.set("startup_id", startupId);
      if (actorFilter) params.set("actor_type", actorFilter);
      if (eventFilter.trim()) params.set("event_type", eventFilter.trim());
      const list = await apiFetch(`/audit?${params.toString()}`);
      setLogs(list || []);
    } catch (err: any) {
      setError(err.message || "Failed to load audit logs.");
    }
  }

  return (
    <AppShell>
      <div className="space-y-6">
        <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
          <div>
            <h1 className="text-2xl font-bold text-white flex items-center gap-2.5">
              <ShieldAlert className="w-6 h-6 text-indigo-400" />
              Audit Logs & Traceable Activity History
            </h1>
            <p className="text-sm text-gray-400 mt-1">
              Immutable timeline of user actions, orchestrator routing, agent runs, tool
              executions, detected conflicts, meeting rounds, and approval gates with trace IDs and
              model versions.
            </p>
          </div>
          <div className="flex flex-wrap items-center gap-2">
            <input
              type="text"
              value={eventFilter}
              onChange={(e) => setEventFilter(e.target.value)}
              onKeyDown={(e) => e.key === "Enter" && loadLogs()}
              placeholder="Filter event (e.g. decision)"
              className="bg-[#0B0F19] border border-gray-800 rounded-xl px-3 py-2 text-xs text-white"
            />
            <select
              value={actorFilter}
              onChange={(e) => setActorFilter(e.target.value)}
              className="bg-[#0B0F19] border border-gray-800 rounded-xl px-3 py-2 text-xs text-white"
            >
              <option value="">All Actors</option>
              <option value="user">Founder (User)</option>
              <option value="orchestrator">Orchestrator</option>
              <option value="agent">Executive Agent</option>
              <option value="system">System</option>
            </select>
            <button
              onClick={loadLogs}
              className="inline-flex items-center gap-1.5 px-3.5 py-2 rounded-xl bg-indigo-600 hover:bg-indigo-500 text-white text-xs font-semibold"
            >
              <Filter className="w-3.5 h-3.5" />
              Apply
            </button>
          </div>
        </div>

        {error && (
          <div className="p-4 rounded-xl bg-red-950/70 border border-red-800 text-xs text-red-200">
            {error}
          </div>
        )}

        <div className="p-6 rounded-2xl bg-[#0B0F19] border border-gray-800 space-y-3">
          {logs.length === 0 ? (
            <div className="text-center text-xs text-gray-400 py-8">
              No matching audit events recorded yet.
            </div>
          ) : (
            logs.map((log) => (
              <div
                key={log.id}
                className="p-4 rounded-xl bg-[#111827] border border-gray-800 space-y-1.5 text-xs"
              >
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <div className="flex flex-wrap items-center gap-2">
                    <span className="px-2 py-0.5 rounded bg-indigo-950 text-indigo-300 border border-indigo-800 font-mono text-[10px]">
                      {log.event_type}
                    </span>
                    <span className="text-gray-400 uppercase font-semibold text-[10px]">
                      Actor: {log.actor_type}
                      {log.actor_role ? ` (${log.actor_role})` : ""}
                    </span>
                    <span className="text-gray-500 font-mono text-[10px]">
                      Trace: {log.trace_id}
                    </span>
                  </div>
                  <span className="text-[11px] text-gray-400">
                    {new Date(log.created_at).toLocaleString()}
                  </span>
                </div>
                <div className="text-gray-100 font-medium">{log.summary}</div>
                {(log.model_version || log.duration_ms) && (
                  <div className="text-[11px] text-gray-400 font-mono">
                    {log.model_version ? `Model: ${log.model_version} ` : ""}
                    {log.prompt_version ? `· Prompt: ${log.prompt_version} ` : ""}
                    {log.duration_ms ? `· Duration: ${log.duration_ms}ms` : ""}
                  </div>
                )}
              </div>
            ))
          )}
        </div>
      </div>
    </AppShell>
  );
}
