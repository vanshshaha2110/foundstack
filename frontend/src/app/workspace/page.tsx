"use client";

import React, { useEffect, useState } from "react";
import Link from "next/link";
import AppShell from "@/components/AppShell";
import { apiFetch, getStoredStartupId } from "@/lib/api";
import {
  MessageSquareCode,
  Send,
  AlertTriangle,
  MessagesSquare,
  CheckCircle2,
  Calculator,
  CalendarClock,
  Sparkles,
} from "lucide-react";

export default function WorkspacePage() {
  const [activeTab, setActiveTab] = useState<"orchestrator" | "budget" | "timeline">(
    "orchestrator"
  );
  const [prompt, setPrompt] = useState("Can we launch the MVP in 90 days?");
  const [forceMeeting, setForceMeeting] = useState(false);
  const [running, setRunning] = useState(false);
  const [latestResult, setLatestResult] = useState<any>(null);
  const [history, setHistory] = useState<any[]>([]);
  const [error, setError] = useState<string | null>(null);

  // Deterministic Budget Calculator state
  const [totalBudget, setTotalBudget] = useState("500000");
  const [currency, setCurrency] = useState("INR");
  const [engSpend, setEngSpend] = useState("225000");
  const [infraMonthly, setInfraMonthly] = useState("20000");
  const [mktSpend, setMktSpend] = useState("210000");
  const [opsSpend, setOpsSpend] = useState("75000");
  const [budgetResult, setBudgetResult] = useState<any>(null);

  // Deterministic Timeline Estimator state
  const [deadlineDays, setDeadlineDays] = useState("90");
  const [teamSize, setTeamSize] = useState("2");
  const [timelineResult, setTimelineResult] = useState<any>(null);

  useEffect(() => {
    loadRequestHistory();
    const onStartupChanged = () => loadRequestHistory();
    window.addEventListener("foundstack:startup-changed", onStartupChanged);
    return () => window.removeEventListener("foundstack:startup-changed", onStartupChanged);
  }, []);

  async function loadRequestHistory() {
    const startupId = getStoredStartupId();
    if (!startupId) return;
    try {
      const [list, startup] = await Promise.all([
        apiFetch(`/startups/${startupId}/requests`),
        apiFetch(`/startups/${startupId}`).catch(() => null),
      ]);
      setHistory(list || []);
      if (startup) {
        setTotalBudget(String(startup.budget));
        setCurrency(startup.currency);
        setDeadlineDays(String(startup.launch_deadline_days));
        setTeamSize(String(startup.team_size));
        setEngSpend(String(Math.round(startup.budget * 0.45)));
        setInfraMonthly(String(Math.round((startup.budget * 0.12) / 3)));
        setMktSpend(String(Math.round(startup.budget * 0.42)));
        setOpsSpend(String(Math.round(startup.budget * 0.15)));
      }
    } catch {
      // ignore
    }
  }

  async function handleRunOrchestrator(e: React.FormEvent) {
    e.preventDefault();
    const startupId = getStoredStartupId();
    if (!startupId) {
      setError("Please select or create a startup first.");
      return;
    }
    setRunning(true);
    setError(null);
    try {
      const res = await apiFetch(`/startups/${startupId}/requests`, {
        method: "POST",
        body: JSON.stringify({
          prompt,
          force_meeting: forceMeeting,
        }),
      });
      setLatestResult(res);
      await loadRequestHistory();
    } catch (err: any) {
      setError(err.message || "Failed to execute request.");
    } finally {
      setRunning(false);
    }
  }

  async function handleRunBudgetTool(e: React.FormEvent) {
    e.preventDefault();
    setError(null);
    try {
      const res = await apiFetch("/tools/budget", {
        method: "POST",
        body: JSON.stringify({
          total_budget: parseFloat(totalBudget),
          currency,
          expense_items: [
            {
              name: "Core Engineering & Development",
              category: "engineering",
              amount: parseFloat(engSpend),
              is_recurring_monthly: false,
              months: 1,
            },
            {
              name: "Cloud Hosting, Managed Postgres & APIs",
              category: "infrastructure",
              amount: parseFloat(infraMonthly),
              is_recurring_monthly: true,
              months: 3,
            },
            {
              name: "Pre-Launch Marketing & Paid Acquisition",
              category: "marketing",
              amount: parseFloat(mktSpend),
              is_recurring_monthly: false,
              months: 1,
            },
            {
              name: "Legal, Compliance & Operations",
              category: "legal_ops",
              amount: parseFloat(opsSpend),
              is_recurring_monthly: false,
              months: 1,
            },
          ],
        }),
      });
      setBudgetResult(res);
    } catch (err: any) {
      setError(err.message || "Budget calculation failed.");
    }
  }

  async function handleRunTimelineTool(e: React.FormEvent) {
    e.preventDefault();
    setError(null);
    try {
      const res = await apiFetch("/tools/timeline", {
        method: "POST",
        body: JSON.stringify({
          deadline_days: parseInt(deadlineDays, 10),
          team_size: parseInt(teamSize, 10),
          productive_days_per_week: 5,
          focus_factor: 0.8,
          tasks: [
            {
              id: "t1",
              title: "Foundation, Multi-Tenant Auth & PostgreSQL Schema",
              owner_role: "cto",
              estimated_person_days: 16,
              dependencies: [],
              is_mvp_critical: true,
            },
            {
              id: "t2",
              title: "Core Invoice & UPI Reconciliation Engine",
              owner_role: "cto",
              estimated_person_days: 28,
              dependencies: ["t1"],
              is_mvp_critical: true,
            },
            {
              id: "t3",
              title: "Merchant Dashboard & Onboarding UI",
              owner_role: "cto",
              estimated_person_days: 22,
              dependencies: ["t1"],
              is_mvp_critical: true,
            },
            {
              id: "t4",
              title: "Security Audit, QA & Production Release",
              owner_role: "cto",
              estimated_person_days: 14,
              dependencies: ["t2", "t3"],
              is_mvp_critical: true,
            },
            {
              id: "t5",
              title: "Deferred P2: Multi-Warehouse ERP & Native Mobile App",
              owner_role: "cto",
              estimated_person_days: 34,
              dependencies: ["t2"],
              is_mvp_critical: false,
            },
          ],
        }),
      });
      setTimelineResult(res);
    } catch (err: any) {
      setError(err.message || "Timeline estimation failed.");
    }
  }

  return (
    <AppShell>
      <div className="space-y-6">
        <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
          <div>
            <h1 className="text-2xl font-bold text-white flex items-center gap-2.5">
              <MessageSquareCode className="w-6 h-6 text-indigo-400" />
              Founder Workspace & Deterministic Tools
            </h1>
            <p className="text-sm text-gray-400 mt-1">
              Submit strategic or domain requests to the Central Orchestrator, or verify constraints
              directly with the deterministic Budget Calculator and Timeline Estimator.
            </p>
          </div>

          <div className="flex items-center gap-2 bg-[#0B0F19] p-1 rounded-xl border border-gray-800">
            <button
              onClick={() => setActiveTab("orchestrator")}
              className={`px-3.5 py-2 rounded-lg text-xs font-semibold transition ${
                activeTab === "orchestrator"
                  ? "bg-indigo-600 text-white"
                  : "text-gray-400 hover:text-white"
              }`}
            >
              AI Orchestrator
            </button>
            <button
              onClick={() => setActiveTab("budget")}
              className={`px-3.5 py-2 rounded-lg text-xs font-semibold flex items-center gap-1.5 transition ${
                activeTab === "budget"
                  ? "bg-indigo-600 text-white"
                  : "text-gray-400 hover:text-white"
              }`}
            >
              <Calculator className="w-3.5 h-3.5" />
              Budget Tool
            </button>
            <button
              onClick={() => setActiveTab("timeline")}
              className={`px-3.5 py-2 rounded-lg text-xs font-semibold flex items-center gap-1.5 transition ${
                activeTab === "timeline"
                  ? "bg-indigo-600 text-white"
                  : "text-gray-400 hover:text-white"
              }`}
            >
              <CalendarClock className="w-3.5 h-3.5" />
              Timeline Tool
            </button>
          </div>
        </div>

        {error && (
          <div className="p-4 rounded-xl bg-red-950/70 border border-red-800 text-xs text-red-200">
            {error}
          </div>
        )}

        {/* TAB 1: CENTRAL ORCHESTRATOR */}
        {activeTab === "orchestrator" && (
          <div className="space-y-6">
            <form
              onSubmit={handleRunOrchestrator}
              className="p-6 rounded-2xl bg-[#0B0F19] border border-gray-800 space-y-4"
            >
              <div className="flex flex-wrap items-center justify-between gap-2">
                <label className="text-xs font-semibold uppercase tracking-wider text-indigo-400">
                  Ask Your AI Executive Team
                </label>
                <div className="flex flex-wrap gap-2">
                  <button
                    type="button"
                    onClick={() => setPrompt("Can we launch the MVP in 90 days?")}
                    className="px-2.5 py-1 rounded-lg bg-indigo-950/80 border border-indigo-800 text-indigo-300 text-xs hover:bg-indigo-900"
                  >
                    Preset 1: &ldquo;Can we launch the MVP in 90 days?&rdquo; (Multi-Agent + Meeting)
                  </button>
                  <button
                    type="button"
                    onClick={() =>
                      setPrompt(
                        "What PostgreSQL schema and security architecture should we use?"
                      )
                    }
                    className="px-2.5 py-1 rounded-lg bg-gray-800 text-gray-300 text-xs hover:bg-gray-700"
                  >
                    Preset 2: Technical Query (Single-Agent CTO)
                  </button>
                </div>
              </div>

              <textarea
                rows={3}
                required
                value={prompt}
                onChange={(e) => setPrompt(e.target.value)}
                placeholder="Ask a strategic, cross-functional, or department-specific question..."
                className="w-full bg-[#111827] border border-gray-700 rounded-xl p-3.5 text-sm text-white focus:outline-none focus:border-indigo-500"
              />

              <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3">
                <label className="inline-flex items-center gap-2 text-xs text-gray-300 cursor-pointer">
                  <input
                    type="checkbox"
                    checked={forceMeeting}
                    onChange={(e) => setForceMeeting(e.target.checked)}
                    className="rounded border-gray-600 bg-gray-800 text-indigo-600"
                  />
                  <span>Force Executive Meeting even if single-department</span>
                </label>

                <button
                  type="submit"
                  disabled={running}
                  className="inline-flex items-center justify-center gap-2 px-6 py-2.5 rounded-xl bg-indigo-600 hover:bg-indigo-500 text-white font-semibold text-xs shadow-lg shadow-indigo-600/25 transition disabled:opacity-50"
                >
                  <Send className="w-4 h-4" />
                  {running
                    ? "Orchestrating Agents & Conflict Checks..."
                    : "Execute Orchestrator Workflow"}
                </button>
              </div>
            </form>

            {/* Latest Orchestration Outcome */}
            {latestResult && (
              <div className="space-y-6">
                {/* Summary Banner */}
                <div className="p-6 rounded-2xl bg-[#0B0F19] border border-indigo-500/40 space-y-4">
                  <div className="flex flex-wrap items-center justify-between gap-2">
                    <div className="flex items-center gap-2">
                      <span className="px-2.5 py-1 rounded-full text-xs font-semibold bg-indigo-500/20 text-indigo-300 border border-indigo-500/30">
                        Complexity: {latestResult.complexity}
                      </span>
                      <span className="px-2.5 py-1 rounded-full text-xs font-semibold bg-emerald-500/15 text-emerald-300 border border-emerald-500/30 uppercase">
                        Routed To: {latestResult.selected_agents.join(", ")}
                      </span>
                    </div>
                    <span className="text-xs font-mono text-gray-400">
                      Trace ID: {latestResult.trace_id}
                    </span>
                  </div>

                  <div>
                    <div className="text-xs font-semibold uppercase tracking-wider text-gray-400">
                      Synthesized Recommendation
                    </div>
                    <p className="text-sm text-white font-medium mt-1 leading-relaxed">
                      {latestResult.synthesized_summary}
                    </p>
                  </div>

                  <div className="flex flex-wrap gap-3 pt-2">
                    {latestResult.meeting_id && (
                      <Link
                        href={`/meetings?id=${latestResult.meeting_id}`}
                        className="inline-flex items-center gap-2 px-4 py-2 rounded-xl bg-violet-600 hover:bg-violet-500 text-white text-xs font-semibold"
                      >
                        <MessagesSquare className="w-4 h-4" />
                        Inspect Executive Meeting Transcript & Dissent
                      </Link>
                    )}
                    {latestResult.decision_id && (
                      <Link
                        href={`/decisions?id=${latestResult.decision_id}`}
                        className="inline-flex items-center gap-2 px-4 py-2 rounded-xl bg-emerald-600 hover:bg-emerald-500 text-white text-xs font-semibold"
                      >
                        <CheckCircle2 className="w-4 h-4" />
                        Approve or Reject in Decision Center
                      </Link>
                    )}
                  </div>
                </div>

                {/* Detected Conflicts */}
                {latestResult.conflicts && latestResult.conflicts.length > 0 && (
                  <div className="p-6 rounded-2xl bg-[#0B0F19] border border-amber-500/40 space-y-4">
                    <h2 className="text-base font-bold text-white flex items-center gap-2">
                      <AlertTriangle className="w-5 h-5 text-amber-400" />
                      Detected Cross-Functional Conflicts ({latestResult.conflicts.length})
                    </h2>
                    <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
                      {latestResult.conflicts.map((c: any) => (
                        <div
                          key={c.id}
                          className="p-4 rounded-xl bg-[#111827] border border-gray-800 space-y-2"
                        >
                          <div className="flex items-center justify-between">
                            <span className="text-xs font-bold text-amber-300 uppercase">
                              {c.conflict_type.replace("_", " ")}
                            </span>
                            <span className="px-2 py-0.5 rounded text-[10px] font-semibold bg-red-500/20 text-red-300 uppercase">
                              {c.severity}
                            </span>
                          </div>
                          <p className="text-xs text-gray-300 leading-relaxed">
                            {c.explanation}
                          </p>
                          <div className="pt-2 border-t border-gray-800 text-[11px] text-emerald-300">
                            <strong>Resolution:</strong> {c.proposed_resolution}
                          </div>
                        </div>
                      ))}
                    </div>
                  </div>
                )}

                {/* Individual Agent Structured Outputs */}
                <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                  {latestResult.agent_runs.map((run: any) => (
                    <div
                      key={run.id}
                      className="p-5 rounded-2xl bg-[#0B0F19] border border-gray-800 space-y-3"
                    >
                      <div className="flex items-center justify-between border-b border-gray-800 pb-3">
                        <div>
                          <div className="font-bold text-white text-sm">
                            {run.display_name}
                          </div>
                          <div className="text-[11px] text-indigo-400">
                            Verdict: {run.normalized_output?.verdict}
                          </div>
                        </div>
                        <span className="text-[11px] font-mono text-gray-400">
                          {run.latency_ms}ms
                        </span>
                      </div>
                      <p className="text-xs text-gray-200 leading-relaxed">
                        {run.normalized_output?.summary}
                      </p>
                      {run.tool_executions?.length > 0 && (
                        <div className="pt-2 border-t border-gray-800 space-y-1">
                          <div className="text-[10px] uppercase text-emerald-400 font-semibold">
                            Deterministic Tool Calculations
                          </div>
                          {run.tool_executions.map((tool: any, tIdx: number) => (
                            <div key={tIdx} className="text-[11px] text-gray-300 font-mono">
                              • {tool.tool_name}:{" "}
                              {tool.tool_name === "budget_calculator"
                                ? `${tool.outputs?.formatted_proposed_spend} vs ${tool.outputs?.formatted_total_budget} (${
                                    tool.outputs?.is_within_budget
                                      ? "Within Budget"
                                      : `Overrun ${tool.outputs?.formatted_overrun_amount}`
                                  })`
                                : `${tool.outputs?.estimated_calendar_days_untrimmed}d untrimmed / ${tool.outputs?.estimated_calendar_days_mvp_trimmed}d trimmed (${tool.outputs?.total_person_days} dev-days)`}
                            </div>
                          ))}
                        </div>
                      )}
                      {run.risks?.length > 0 && (
                        <div className="pt-2 border-t border-gray-800">
                          <div className="text-[10px] uppercase text-amber-400 mb-1">
                            Key Risks ({run.risks.length})
                          </div>
                          {run.risks.slice(0, 2).map((rk: string, rIdx: number) => (
                            <div key={rIdx} className="text-[11px] text-gray-300">
                              • {rk}
                            </div>
                          ))}
                        </div>
                      )}
                      {run.citations?.length > 0 && (
                        <div className="pt-2 border-t border-gray-800">
                          <div className="text-[10px] uppercase text-gray-400 mb-1">
                            Retrieved Knowledge Citations ({run.citations.length})
                          </div>
                          {run.citations.map((cit: any, idx: number) => (
                            <div
                              key={idx}
                              className="text-[11px] text-indigo-300 truncate"
                            >
                              • {cit.filename} (Page {cit.page_number}, Score:{" "}
                              {cit.relevance_score})
                            </div>
                          ))}
                        </div>
                      )}
                    </div>
                  ))}
                </div>
              </div>
            )}

            {/* Past Requests History */}
            <div className="p-6 rounded-2xl bg-[#0B0F19] border border-gray-800">
              <h2 className="text-base font-bold text-white mb-4">
                Persisted Request History ({history.length})
              </h2>
              <div className="space-y-3">
                {history.map((h) => (
                  <div
                    key={h.id}
                    className="p-4 rounded-xl bg-[#111827] border border-gray-800 flex flex-col sm:flex-row sm:items-center justify-between gap-3"
                  >
                    <div>
                      <div className="text-sm font-semibold text-white">{h.prompt}</div>
                      <div className="text-xs text-gray-400 mt-1">
                        Agents: {(h.selected_agents || []).join(", ").toUpperCase()} · State:{" "}
                        {h.workflow_state}
                      </div>
                      {h.synthesized_summary && (
                        <p className="text-xs text-gray-300 mt-1.5">
                          {h.synthesized_summary}
                        </p>
                      )}
                    </div>
                    <div className="flex items-center gap-2 shrink-0">
                      {h.meeting_id && (
                        <Link
                          href={`/meetings?id=${h.meeting_id}`}
                          className="px-3 py-1.5 rounded-lg bg-violet-600/20 border border-violet-500/40 text-violet-300 text-xs font-medium"
                        >
                          Meeting Room
                        </Link>
                      )}
                      {h.decision_id && (
                        <Link
                          href={`/decisions?id=${h.decision_id}`}
                          className="px-3 py-1.5 rounded-lg bg-indigo-600/20 border border-indigo-500/40 text-indigo-300 text-xs font-medium"
                        >
                          Decision Record
                        </Link>
                      )}
                    </div>
                  </div>
                ))}
              </div>
            </div>
          </div>
        )}

        {/* TAB 2: DETERMINISTIC BUDGET CALCULATOR */}
        {activeTab === "budget" && (
          <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
            <form
              onSubmit={handleRunBudgetTool}
              className="p-6 rounded-2xl bg-[#0B0F19] border border-gray-800 space-y-4"
            >
              <h2 className="text-base font-bold text-white">
                Deterministic Budget Calculator
              </h2>
              <div className="grid grid-cols-2 gap-4">
                <div>
                  <label className="block text-xs text-gray-400 mb-1">
                    Total Available Budget
                  </label>
                  <input
                    type="number"
                    value={totalBudget}
                    onChange={(e) => setTotalBudget(e.target.value)}
                    className="w-full bg-[#111827] border border-gray-700 rounded-xl px-3 py-2 text-sm text-white"
                  />
                </div>
                <div>
                  <label className="block text-xs text-gray-400 mb-1">Currency</label>
                  <select
                    value={currency}
                    onChange={(e) => setCurrency(e.target.value)}
                    className="w-full bg-[#111827] border border-gray-700 rounded-xl px-3 py-2 text-sm text-white"
                  >
                    <option value="INR">INR (₹)</option>
                    <option value="USD">USD ($)</option>
                  </select>
                </div>
              </div>

              <div className="grid grid-cols-2 gap-4">
                <div>
                  <label className="block text-xs text-gray-400 mb-1">
                    Engineering Allocation
                  </label>
                  <input
                    type="number"
                    value={engSpend}
                    onChange={(e) => setEngSpend(e.target.value)}
                    className="w-full bg-[#111827] border border-gray-700 rounded-xl px-3 py-2 text-sm text-white"
                  />
                </div>
                <div>
                  <label className="block text-xs text-gray-400 mb-1">
                    Monthly Cloud/Infra (x3 mo)
                  </label>
                  <input
                    type="number"
                    value={infraMonthly}
                    onChange={(e) => setInfraMonthly(e.target.value)}
                    className="w-full bg-[#111827] border border-gray-700 rounded-xl px-3 py-2 text-sm text-white"
                  />
                </div>
                <div>
                  <label className="block text-xs text-gray-400 mb-1">
                    Proposed Marketing Spend
                  </label>
                  <input
                    type="number"
                    value={mktSpend}
                    onChange={(e) => setMktSpend(e.target.value)}
                    className="w-full bg-[#111827] border border-gray-700 rounded-xl px-3 py-2 text-sm text-white"
                  />
                </div>
                <div>
                  <label className="block text-xs text-gray-400 mb-1">
                    Legal, Compliance & Ops
                  </label>
                  <input
                    type="number"
                    value={opsSpend}
                    onChange={(e) => setOpsSpend(e.target.value)}
                    className="w-full bg-[#111827] border border-gray-700 rounded-xl px-3 py-2 text-sm text-white"
                  />
                </div>
              </div>

              <button
                type="submit"
                className="w-full py-2.5 rounded-xl bg-indigo-600 hover:bg-indigo-500 text-white text-xs font-semibold"
              >
                Calculate Budget & Overrun Scenarios
              </button>
            </form>

            {budgetResult && (
              <div className="p-6 rounded-2xl bg-[#0B0F19] border border-gray-800 space-y-4">
                <div className="flex items-center justify-between">
                  <h3 className="text-base font-bold text-white">Calculation Output</h3>
                  <span
                    className={`px-2.5 py-1 rounded-full text-xs font-semibold ${
                      budgetResult.is_within_budget
                        ? "bg-emerald-500/20 text-emerald-300"
                        : "bg-red-500/20 text-red-300"
                    }`}
                  >
                    {budgetResult.is_within_budget
                      ? "Within Budget"
                      : `Overrun: ${budgetResult.formatted_overrun_amount}`}
                  </span>
                </div>
                <div className="grid grid-cols-2 gap-3 text-xs">
                  <div className="p-3 rounded-xl bg-[#111827]">
                    <div className="text-gray-400">Available Budget</div>
                    <div className="text-lg font-bold text-white">
                      {budgetResult.formatted_total_budget}
                    </div>
                  </div>
                  <div className="p-3 rounded-xl bg-[#111827]">
                    <div className="text-gray-400">Proposed Spend</div>
                    <div className="text-lg font-bold text-white">
                      {budgetResult.formatted_proposed_spend}
                    </div>
                  </div>
                </div>
                <div className="space-y-2">
                  {budgetResult.scenarios.map((sc: any, i: number) => (
                    <div
                      key={i}
                      className="p-3 rounded-xl bg-[#111827] border border-gray-800 text-xs"
                    >
                      <div className="font-bold text-white">
                        {sc.scenario_name}: {sc.formatted_total_cost}
                      </div>
                      <div className="text-gray-400 mt-0.5">{sc.summary}</div>
                    </div>
                  ))}
                </div>
              </div>
            )}
          </div>
        )}

        {/* TAB 3: DETERMINISTIC TIMELINE ESTIMATOR */}
        {activeTab === "timeline" && (
          <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
            <form
              onSubmit={handleRunTimelineTool}
              className="p-6 rounded-2xl bg-[#0B0F19] border border-gray-800 space-y-4"
            >
              <h2 className="text-base font-bold text-white">
                Deterministic Timeline & Critical-Path Estimator
              </h2>
              <div className="grid grid-cols-2 gap-4">
                <div>
                  <label className="block text-xs text-gray-400 mb-1">
                    Target Launch Deadline (Days)
                  </label>
                  <input
                    type="number"
                    value={deadlineDays}
                    onChange={(e) => setDeadlineDays(e.target.value)}
                    className="w-full bg-[#111827] border border-gray-700 rounded-xl px-3 py-2 text-sm text-white"
                  />
                </div>
                <div>
                  <label className="block text-xs text-gray-400 mb-1">
                    Available Developers
                  </label>
                  <input
                    type="number"
                    value={teamSize}
                    onChange={(e) => setTeamSize(e.target.value)}
                    className="w-full bg-[#111827] border border-gray-700 rounded-xl px-3 py-2 text-sm text-white"
                  />
                </div>
              </div>
              <button
                type="submit"
                className="w-full py-2.5 rounded-xl bg-indigo-600 hover:bg-indigo-500 text-white text-xs font-semibold"
              >
                Compute Critical Path & Deadline Feasibility
              </button>
            </form>

            {timelineResult && (
              <div className="p-6 rounded-2xl bg-[#0B0F19] border border-gray-800 space-y-4">
                <h3 className="text-base font-bold text-white">
                  Schedule Feasibility Output
                </h3>
                <div className="grid grid-cols-2 gap-3 text-xs">
                  <div className="p-3 rounded-xl bg-[#111827]">
                    <div className="text-gray-400">Untrimmed Full Scope</div>
                    <div className="text-lg font-bold text-amber-300">
                      {timelineResult.estimated_calendar_days_untrimmed} Days
                    </div>
                  </div>
                  <div className="p-3 rounded-xl bg-[#111827]">
                    <div className="text-gray-400">P0 Trimmed MVP Scope</div>
                    <div className="text-lg font-bold text-emerald-400">
                      {timelineResult.estimated_calendar_days_mvp_trimmed} Days
                    </div>
                  </div>
                </div>
                <div className="space-y-2 text-xs text-gray-300">
                  {timelineResult.schedule_conflicts.map((c: string, i: number) => (
                    <div
                      key={i}
                      className="p-3 rounded-xl bg-[#111827] border border-gray-800"
                    >
                      {c}
                    </div>
                  ))}
                </div>
              </div>
            )}
          </div>
        )}
      </div>
    </AppShell>
  );
}
