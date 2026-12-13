"use client";

import React, { useEffect, useState } from "react";
import AppShell from "@/components/AppShell";
import { apiFetch, getStoredStartupId } from "@/lib/api";
import { BarChart3, Play, CheckCircle2, Info, Clock, DollarSign } from "lucide-react";

export default function EvaluationPage() {
  const [runs, setRuns] = useState<any[]>([]);
  const [selectedRun, setSelectedRun] = useState<any>(null);
  const [scenarioLimit, setScenarioLimit] = useState("60");
  const [showAllScenarios, setShowAllScenarios] = useState(false);
  const [running, setRunning] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    loadEvalRuns();
    const onStartupChanged = () => loadEvalRuns();
    window.addEventListener("foundstack:startup-changed", onStartupChanged);
    return () => window.removeEventListener("foundstack:startup-changed", onStartupChanged);
  }, []);

  async function loadEvalRuns() {
    setError(null);
    try {
      const list = await apiFetch("/evaluation/runs");
      setRuns(list || []);
      if (list && list.length > 0) {
        setSelectedRun(list[0]);
      }
    } catch (err: any) {
      setError(err.message || "Failed to load evaluation runs.");
    }
  }

  async function handleRunBenchmark() {
    setRunning(true);
    setError(null);
    try {
      const startupId = getStoredStartupId();
      const created = await apiFetch("/evaluation/run", {
        method: "POST",
        body: JSON.stringify({
          startup_id: startupId || undefined,
          scenario_limit: parseInt(scenarioLimit, 10) || 60,
        }),
      });
      await loadEvalRuns();
      setSelectedRun(created);
    } catch (err: any) {
      setError(err.message || "Failed to execute benchmark.");
    } finally {
      setRunning(false);
    }
  }

  const metricsList = [
    { key: "constraint_adherence", label: "Constraint Adherence (%)" },
    { key: "conflict_detection_rate", label: "Conflict Detection Recall (%)" },
    { key: "evidence_quality", label: "Evidence & Tool Grounding (%)" },
    { key: "decision_completeness", label: "Decision Completeness (%)" },
    { key: "task_validity", label: "Actionable Task Validity (%)" },
    { key: "tool_reliability", label: "Deterministic Tool Reliability (%)" },
    { key: "workflow_completion", label: "Workflow Completion (%)" },
  ];

  const displayedScenarios = showAllScenarios
    ? selectedRun?.scenario_outcomes || []
    : (selectedRun?.scenario_outcomes || []).slice(0, 15);

  return (
    <AppShell>
      <div className="space-y-6">
        <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
          <div>
            <h1 className="text-2xl font-bold text-white flex items-center gap-2.5">
              <BarChart3 className="w-6 h-6 text-indigo-400" />
              Final-Year Research Evaluation & Benchmark Dashboard
            </h1>
            <p className="text-sm text-gray-400 mt-1">
              Research Question: &ldquo;Does structured multi-agent collaboration improve
              cross-functional startup decision quality compared with a single general-purpose
              LLM?&rdquo;
            </p>
          </div>
          <div className="flex items-center gap-2 shrink-0">
            <select
              value={scenarioLimit}
              onChange={(e) => setScenarioLimit(e.target.value)}
              className="bg-[#0B0F19] border border-gray-800 rounded-xl px-3 py-2.5 text-xs text-white"
            >
              <option value="50">50 Scenarios</option>
              <option value="60">60 Scenarios</option>
              <option value="80">80 Scenarios</option>
              <option value="100">100 Scenarios</option>
            </select>
            <button
              onClick={handleRunBenchmark}
              disabled={running}
              className="inline-flex items-center gap-2 px-5 py-2.5 rounded-xl bg-indigo-600 hover:bg-indigo-500 text-white text-xs font-semibold shadow-lg shadow-indigo-600/25 transition"
            >
              <Play className="w-4 h-4" />
              {running ? "Running Benchmark..." : "Execute Comparative Benchmark"}
            </button>
          </div>
        </div>

        {error && (
          <div className="p-4 rounded-xl bg-red-950/70 border border-red-800 text-xs text-red-200">
            {error}
          </div>
        )}

        {!selectedRun ? (
          <div className="p-12 rounded-2xl bg-[#0B0F19] border border-gray-800 text-center space-y-3">
            <div className="text-base font-bold text-white">No Evaluation Benchmark Runs Yet</div>
            <p className="text-xs text-gray-400 max-w-md mx-auto">
              Click &ldquo;Execute Comparative Benchmark&rdquo; above to measure Config A (Single
              LLM), Config B (Independent Agents), and Config C (FoundStack) across 50–100 startup
              scenarios.
            </p>
          </div>
        ) : (
          <div className="space-y-6">
            {/* Key Research Finding Banner */}
            <div className="p-6 rounded-2xl bg-[#0B0F19] border border-indigo-500/40 space-y-2">
              <div className="text-xs font-bold uppercase tracking-wider text-indigo-400">
                Measured Comparative Finding ({selectedRun.scenario_count} Reproducible Scenarios)
              </div>
              <p className="text-sm text-white leading-relaxed">
                {selectedRun.comparative_summary?.key_finding}
              </p>
            </div>

            {/* Latency & Cost Metrics (Slide 14 Operational Metrics) */}
            <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
              <div className="p-5 rounded-2xl bg-[#0B0F19] border border-gray-800 space-y-2">
                <div className="text-xs font-bold text-gray-300 flex items-center gap-2">
                  <Clock className="w-4 h-4 text-indigo-400" />
                  Average Per-Scenario Latency (ms)
                </div>
                <div className="grid grid-cols-3 gap-2 text-xs">
                  <div className="p-3 rounded-xl bg-[#111827]">
                    <div className="text-[10px] text-gray-400">Config A (Single LLM)</div>
                    <div className="text-base font-bold text-white mt-0.5">
                      {selectedRun.config_a_metrics?.latency_ms ?? 0} ms
                    </div>
                  </div>
                  <div className="p-3 rounded-xl bg-[#111827]">
                    <div className="text-[10px] text-indigo-300">Config B (Independent)</div>
                    <div className="text-base font-bold text-white mt-0.5">
                      {selectedRun.config_b_metrics?.latency_ms ?? 0} ms
                    </div>
                  </div>
                  <div className="p-3 rounded-xl bg-[#111827]">
                    <div className="text-[10px] text-emerald-300">Config C (FoundStack)</div>
                    <div className="text-base font-bold text-emerald-400 mt-0.5">
                      {selectedRun.config_c_metrics?.latency_ms ?? 0} ms
                    </div>
                  </div>
                </div>
              </div>

              <div className="p-5 rounded-2xl bg-[#0B0F19] border border-gray-800 space-y-2">
                <div className="text-xs font-bold text-gray-300 flex items-center gap-2">
                  <DollarSign className="w-4 h-4 text-emerald-400" />
                  Estimated API Cost per Run (USD)
                </div>
                <div className="grid grid-cols-3 gap-2 text-xs">
                  <div className="p-3 rounded-xl bg-[#111827]">
                    <div className="text-[10px] text-gray-400">Config A (Single LLM)</div>
                    <div className="text-base font-bold text-white mt-0.5">
                      ${selectedRun.config_a_metrics?.estimated_cost_usd ?? 0}
                    </div>
                  </div>
                  <div className="p-3 rounded-xl bg-[#111827]">
                    <div className="text-[10px] text-indigo-300">Config B (Independent)</div>
                    <div className="text-base font-bold text-white mt-0.5">
                      ${selectedRun.config_b_metrics?.estimated_cost_usd ?? 0}
                    </div>
                  </div>
                  <div className="p-3 rounded-xl bg-[#111827]">
                    <div className="text-[10px] text-emerald-300">Config C (FoundStack)</div>
                    <div className="text-base font-bold text-emerald-400 mt-0.5">
                      ${selectedRun.config_c_metrics?.estimated_cost_usd ?? 0}
                    </div>
                  </div>
                </div>
              </div>
            </div>

            {/* 3-Configuration Comparison Table & Visual Bars */}
            <div className="p-6 rounded-2xl bg-[#0B0F19] border border-gray-800 space-y-5">
              <h2 className="text-base font-bold text-white">
                Configuration A vs. Configuration B vs. Configuration C (Measured Quality Metrics)
              </h2>

              <div className="space-y-4">
                {metricsList.map((m) => {
                  const valA = selectedRun.config_a_metrics?.[m.key] || 0;
                  const valB = selectedRun.config_b_metrics?.[m.key] || 0;
                  const valC = selectedRun.config_c_metrics?.[m.key] || 0;
                  return (
                    <div key={m.key} className="space-y-1.5">
                      <div className="flex justify-between text-xs font-semibold text-gray-200">
                        <span>{m.label}</span>
                        <span className="font-mono text-gray-400">
                          A: {valA}% | B: {valB}% |{" "}
                          <strong className="text-emerald-400">C (FoundStack): {valC}%</strong>
                        </span>
                      </div>
                      <div className="grid grid-cols-3 gap-2">
                        <div className="bg-[#111827] rounded-lg p-2">
                          <div className="text-[10px] text-gray-400 mb-1">
                            Config A: Single LLM ({valA}%)
                          </div>
                          <div className="h-2 bg-gray-800 rounded-full overflow-hidden">
                            <div
                              className="h-full bg-gray-500"
                              style={{ width: `${Math.min(100, valA)}%` }}
                            />
                          </div>
                        </div>
                        <div className="bg-[#111827] rounded-lg p-2">
                          <div className="text-[10px] text-indigo-300 mb-1">
                            Config B: Independent Agents ({valB}%)
                          </div>
                          <div className="h-2 bg-gray-800 rounded-full overflow-hidden">
                            <div
                              className="h-full bg-indigo-500"
                              style={{ width: `${Math.min(100, valB)}%` }}
                            />
                          </div>
                        </div>
                        <div className="bg-[#111827] rounded-lg p-2">
                          <div className="text-[10px] text-emerald-300 mb-1">
                            Config C: FoundStack + Meetings ({valC}%)
                          </div>
                          <div className="h-2 bg-gray-800 rounded-full overflow-hidden">
                            <div
                              className="h-full bg-emerald-500"
                              style={{ width: `${Math.min(100, valC)}%` }}
                            />
                          </div>
                        </div>
                      </div>
                    </div>
                  );
                })}
              </div>
            </div>

            {/* Methodology & Limitations */}
            <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
              <div className="p-6 rounded-2xl bg-[#0B0F19] border border-gray-800 space-y-2">
                <h3 className="text-sm font-bold text-white flex items-center gap-2">
                  <CheckCircle2 className="w-4 h-4 text-emerald-400" />
                  Evaluation Methodology
                </h3>
                <p className="text-xs text-gray-300 leading-relaxed">
                  {selectedRun.methodology_notes}
                </p>
              </div>
              <div className="p-6 rounded-2xl bg-[#0B0F19] border border-gray-800 space-y-2">
                <h3 className="text-sm font-bold text-white flex items-center gap-2">
                  <Info className="w-4 h-4 text-amber-400" />
                  Honest Research Limitations
                </h3>
                <p className="text-xs text-gray-300 leading-relaxed">
                  {selectedRun.limitations_notes}
                </p>
              </div>
            </div>

            {/* Scenario Outcomes Table */}
            <div className="p-6 rounded-2xl bg-[#0B0F19] border border-gray-800 space-y-4">
              <div className="flex items-center justify-between">
                <h3 className="text-sm font-bold text-white">
                  Measured Scenario Outcomes ({displayedScenarios.length} of{" "}
                  {selectedRun.scenario_count})
                </h3>
                {(selectedRun.scenario_outcomes || []).length > 15 && (
                  <button
                    onClick={() => setShowAllScenarios(!showAllScenarios)}
                    className="text-xs text-indigo-400 hover:underline font-semibold"
                  >
                    {showAllScenarios
                      ? "Show First 15"
                      : `Show All ${selectedRun.scenario_outcomes.length} Scenarios`}
                  </button>
                )}
              </div>
              <div className="overflow-x-auto">
                <table className="w-full text-left text-xs text-gray-300">
                  <thead className="text-[11px] uppercase text-gray-400 border-b border-gray-800">
                    <tr>
                      <th className="py-2 pr-3">ID</th>
                      <th className="py-2 pr-3">Startup Scenario</th>
                      <th className="py-2 pr-3">Constraints</th>
                      <th className="py-2 pr-3">Config A Adherence</th>
                      <th className="py-2 pr-3">Config B Adherence</th>
                      <th className="py-2">Config C (FoundStack)</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-gray-800/70">
                    {displayedScenarios.map((sc: any) => (
                      <tr key={sc.scenario_id}>
                        <td className="py-2.5 pr-3 font-mono text-indigo-300">
                          {sc.scenario_id}
                        </td>
                        <td className="py-2.5 pr-3 font-medium text-white">
                          {sc.startup_name}
                        </td>
                        <td className="py-2.5 pr-3 text-gray-400">
                          {sc.budget} · {sc.deadline_days}d · {sc.team_size} dev
                        </td>
                        <td className="py-2.5 pr-3">
                          {Math.round(sc.config_a.constraint_adherence * 100)}%
                        </td>
                        <td className="py-2.5 pr-3">
                          {Math.round(sc.config_b.constraint_adherence * 100)}%
                        </td>
                        <td className="py-2.5 font-bold text-emerald-400">
                          {Math.round(sc.config_c.constraint_adherence * 100)}%
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>
          </div>
        )}
      </div>
    </AppShell>
  );
}
