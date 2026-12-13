"use client";

import React, { useEffect, useState } from "react";
import AppShell from "@/components/AppShell";
import { apiFetch, getStoredStartupId } from "@/lib/api";
import { Users, Wrench, Database, CheckCircle2, Edit3 } from "lucide-react";

export default function TeamPage() {
  const [agents, setAgents] = useState<any[]>([]);
  const [selectedAgent, setSelectedAgent] = useState<any>(null);
  const [editingPrompt, setEditingPrompt] = useState("");
  const [editingTemp, setEditingTemp] = useState("0.2");
  const [editingEnabled, setEditingEnabled] = useState(true);
  const [saving, setSaving] = useState(false);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [banner, setBanner] = useState<string | null>(null);

  useEffect(() => {
    loadAgents();
    const onStartupChanged = () => loadAgents();
    window.addEventListener("foundstack:startup-changed", onStartupChanged);
    return () => window.removeEventListener("foundstack:startup-changed", onStartupChanged);
  }, []);

  async function loadAgents() {
    setLoading(true);
    setError(null);
    try {
      const startupId = getStoredStartupId();
      if (!startupId) return;
      const list = await apiFetch(`/startups/${startupId}/agents`);
      setAgents(list || []);
      if (list && list.length > 0) {
        const active = selectedAgent
          ? list.find((a: any) => a.role_slug === selectedAgent.role_slug) || list[0]
          : list[0];
        selectAgentForView(active);
      }
    } catch (err: any) {
      setError(err.message || "Failed to load executive team.");
    } finally {
      setLoading(false);
    }
  }

  function selectAgentForView(ag: any) {
    setSelectedAgent(ag);
    setEditingPrompt(ag.system_prompt || "");
    setEditingTemp(String(ag.temperature ?? 0.2));
    setEditingEnabled(Boolean(ag.is_enabled));
  }

  async function handleSaveConfig(e: React.FormEvent) {
    e.preventDefault();
    if (!selectedAgent) return;
    setSaving(true);
    setError(null);
    setBanner(null);
    try {
      const startupId = getStoredStartupId();
      await apiFetch(`/startups/${startupId}/agents/${selectedAgent.role_slug}`, {
        method: "PATCH",
        body: JSON.stringify({
          system_prompt: editingPrompt,
          temperature: parseFloat(editingTemp),
          is_enabled: editingEnabled,
        }),
      });
      await loadAgents();
      setBanner(`Saved configuration for ${selectedAgent.display_name}.`);
    } catch (err: any) {
      setError(err.message || "Failed to update agent configuration.");
    } finally {
      setSaving(false);
    }
  }

  return (
    <AppShell>
      <div className="space-y-6">
        <div>
          <h1 className="text-2xl font-bold text-white flex items-center gap-2.5">
            <Users className="w-6 h-6 text-indigo-400" />
            AI Executive Team & Role Configurations
          </h1>
          <p className="text-sm text-gray-400 mt-1">
            Inspect each executive agent&apos;s distinct responsibilities, system prompt, allowed
            deterministic tools, retrieval scopes, and recent persisted runs.
          </p>
        </div>

        {banner && (
          <div className="p-4 rounded-xl bg-emerald-950/70 border border-emerald-700 text-xs text-emerald-200">
            {banner}
          </div>
        )}
        {error && (
          <div className="p-4 rounded-xl bg-red-950/70 border border-red-800 text-xs text-red-200">
            {error}
          </div>
        )}

        {loading ? (
          <div className="p-12 text-center text-gray-400 text-sm">
            Loading AI Executive Team...
          </div>
        ) : (
          <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
            {/* Agent Roster */}
            <div className="space-y-3">
              {agents.map((ag) => {
                const isSelected = selectedAgent?.role_slug === ag.role_slug;
                return (
                  <button
                    key={ag.role_slug}
                    onClick={() => selectAgentForView(ag)}
                    className={`w-full text-left p-4 rounded-2xl border transition ${
                      isSelected
                        ? "bg-indigo-600/15 border-indigo-500/50"
                        : "bg-[#0B0F19] border-gray-800 hover:border-gray-700"
                    }`}
                  >
                    <div className="flex items-center justify-between">
                      <span className="font-bold text-white text-sm">
                        {ag.display_name}
                      </span>
                      <span
                        className={`px-2 py-0.5 rounded-full text-[10px] font-semibold ${
                          ag.is_mvp_core
                            ? "bg-indigo-500/20 text-indigo-300 border border-indigo-500/30"
                            : "bg-gray-800 text-gray-400"
                        }`}
                      >
                        {ag.is_mvp_core ? "MVP Core" : "Extended"}
                      </span>
                    </div>
                    <div className="text-xs text-gray-400 mt-1">{ag.department}</div>
                    <div className="mt-3 flex flex-wrap gap-1.5">
                      {(ag.allowed_tools || []).map((t: string) => (
                        <span
                          key={t}
                          className="px-2 py-0.5 rounded bg-[#111827] border border-gray-700 text-[10px] text-gray-300 font-mono"
                        >
                          {t}
                        </span>
                      ))}
                    </div>
                  </button>
                );
              })}
            </div>

            {/* Selected Agent Detail & Recent Runs */}
            {selectedAgent && (
              <div className="lg:col-span-2 space-y-6">
                <div className="p-6 rounded-2xl bg-[#0B0F19] border border-gray-800 space-y-5">
                  <div className="flex flex-wrap items-center justify-between gap-2 border-b border-gray-800 pb-4">
                    <div>
                      <h2 className="text-lg font-bold text-white">
                        {selectedAgent.display_name}
                      </h2>
                      <div className="text-xs text-indigo-400">
                        Role Slug: <span className="font-mono">{selectedAgent.role_slug}</span> ·
                        Prompt Version: {selectedAgent.prompt_version}
                      </div>
                    </div>
                    <div className="flex items-center gap-2 text-xs text-emerald-400">
                      <CheckCircle2 className="w-4 h-4" />
                      <span>Active in Orchestrator</span>
                    </div>
                  </div>

                  {/* Responsibilities */}
                  <div>
                    <h3 className="text-xs font-semibold uppercase tracking-wider text-gray-400 mb-2">
                      Core Domain Responsibilities
                    </h3>
                    <div className="grid grid-cols-1 sm:grid-cols-2 gap-2">
                      {(selectedAgent.responsibilities || []).map((r: string, i: number) => (
                        <div
                          key={i}
                          className="p-2.5 rounded-xl bg-[#111827] border border-gray-800 text-xs text-gray-200"
                        >
                          • {r}
                        </div>
                      ))}
                    </div>
                  </div>

                  {/* Tools & Scopes */}
                  <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
                    <div className="p-3.5 rounded-xl bg-[#111827] border border-gray-800">
                      <div className="text-xs font-semibold text-gray-300 flex items-center gap-1.5 mb-2">
                        <Wrench className="w-3.5 h-3.5 text-indigo-400" />
                        Permitted Tool Allowlist
                      </div>
                      <div className="flex flex-wrap gap-1.5">
                        {(selectedAgent.allowed_tools || []).map((t: string) => (
                          <span
                            key={t}
                            className="px-2.5 py-1 rounded-lg bg-indigo-950/80 border border-indigo-800 text-indigo-300 text-xs font-mono"
                          >
                            {t}
                          </span>
                        ))}
                      </div>
                    </div>

                    <div className="p-3.5 rounded-xl bg-[#111827] border border-gray-800">
                      <div className="text-xs font-semibold text-gray-300 flex items-center gap-1.5 mb-2">
                        <Database className="w-3.5 h-3.5 text-emerald-400" />
                        Authorized RAG Scopes
                      </div>
                      <div className="flex flex-wrap gap-1.5">
                        {(selectedAgent.retrieval_scopes || []).map((sc: string) => (
                          <span
                            key={sc}
                            className="px-2.5 py-1 rounded-lg bg-emerald-950/60 border border-emerald-800 text-emerald-300 text-xs font-mono"
                          >
                            {sc}
                          </span>
                        ))}
                      </div>
                    </div>
                  </div>

                  {/* Editable System Prompt & Temperature */}
                  <form onSubmit={handleSaveConfig} className="space-y-3 pt-2 border-t border-gray-800">
                    <div className="flex items-center justify-between">
                      <label className="text-xs font-semibold text-gray-300 flex items-center gap-1.5">
                        <Edit3 className="w-3.5 h-3.5 text-indigo-400" />
                        Role System Prompt
                      </label>
                      <div className="flex items-center gap-4">
                        <label className="inline-flex items-center gap-1.5 text-xs text-gray-300 cursor-pointer">
                          <input
                            type="checkbox"
                            checked={editingEnabled}
                            onChange={(e) => setEditingEnabled(e.target.checked)}
                            className="rounded border-gray-600 bg-gray-800 text-indigo-600"
                          />
                          <span>Enabled</span>
                        </label>
                        <div className="flex items-center gap-2">
                          <span className="text-xs text-gray-400">Temperature:</span>
                          <input
                            type="number"
                            step="0.05"
                            min="0"
                            max="1.2"
                            value={editingTemp}
                            onChange={(e) => setEditingTemp(e.target.value)}
                            className="w-20 bg-[#111827] border border-gray-700 rounded-lg px-2 py-1 text-xs text-white"
                          />
                        </div>
                      </div>
                    </div>
                    <textarea
                      rows={3}
                      value={editingPrompt}
                      onChange={(e) => setEditingPrompt(e.target.value)}
                      className="w-full bg-[#111827] border border-gray-700 rounded-xl p-3 text-xs text-gray-200 font-mono"
                    />
                    <div className="flex justify-end">
                      <button
                        type="submit"
                        disabled={saving}
                        className="px-4 py-2 rounded-xl bg-indigo-600 hover:bg-indigo-500 text-white text-xs font-semibold transition"
                      >
                        {saving ? "Saving..." : "Update Agent Configuration"}
                      </button>
                    </div>
                  </form>
                </div>

                {/* Recent Runs for this Agent */}
                <div className="p-6 rounded-2xl bg-[#0B0F19] border border-gray-800">
                  <h3 className="text-sm font-bold text-white mb-4">
                    Recent Persisted Runs ({selectedAgent.recent_runs?.length || 0})
                  </h3>
                  {!selectedAgent.recent_runs || selectedAgent.recent_runs.length === 0 ? (
                    <div className="text-xs text-gray-400 py-6 text-center bg-[#111827]/50 rounded-xl">
                      No runs recorded for this agent yet. Submit a founder request in Workspace.
                    </div>
                  ) : (
                    <div className="space-y-3">
                      {selectedAgent.recent_runs.map((run: any) => (
                        <div
                          key={run.id}
                          className="p-4 rounded-xl bg-[#111827] border border-gray-800 space-y-2"
                        >
                          <div className="flex items-center justify-between text-xs">
                            <span className="font-semibold text-indigo-300">
                              Subtask: {run.subtask_prompt}
                            </span>
                            <span className="text-gray-400 font-mono">
                              {run.latency_ms}ms · {run.model_version}
                            </span>
                          </div>
                          <p className="text-xs text-gray-300 leading-relaxed">
                            {run.normalized_output?.summary ||
                              run.structured_output?.executive_summary}
                          </p>
                        </div>
                      ))}
                    </div>
                  )}
                </div>
              </div>
            )}
          </div>
        )}
      </div>
    </AppShell>
  );
}
