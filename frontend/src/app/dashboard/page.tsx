"use client";

import React, { useEffect, useState } from "react";
import Link from "next/link";
import AppShell from "@/components/AppShell";
import { apiFetch, formatCurrency, getStoredStartupId } from "@/lib/api";
import {
  LayoutDashboard,
  MessageSquareCode,
  MessagesSquare,
  CheckCircle2,
  ListTodo,
  AlertTriangle,
  ShieldAlert,
  Users,
  BookOpen,
  BrainCircuit,
  BarChart3,
  BellRing,
  Sparkles,
  RefreshCw,
} from "lucide-react";

export default function DashboardPage() {
  const [dashboard, setDashboard] = useState<any>(null);
  const [alertsData, setAlertsData] = useState<any>(null);
  const [loading, setLoading] = useState(true);
  const [checkingAlerts, setCheckingAlerts] = useState(false);
  const [conveningAlertId, setConveningAlertId] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    loadDashboard();
    const onStartupChanged = () => loadDashboard();
    window.addEventListener("foundstack:startup-changed", onStartupChanged);
    return () => window.removeEventListener("foundstack:startup-changed", onStartupChanged);
  }, []);

  async function loadDashboard() {
    const startupId = getStoredStartupId();
    if (!startupId) {
      setLoading(false);
      return;
    }
    setLoading(true);
    setError(null);
    try {
      const [dash, alerts] = await Promise.all([
        apiFetch(`/startups/${startupId}/dashboard`),
        apiFetch(`/startups/${startupId}/proactive-alerts`).catch(() => null),
      ]);
      setDashboard(dash);
      setAlertsData(alerts);
    } catch (err: any) {
      setError(err.message || "Failed to load founder dashboard.");
    } finally {
      setLoading(false);
    }
  }

  async function handleRunProactiveCheck() {
    const startupId = getStoredStartupId();
    if (!startupId) return;
    setCheckingAlerts(true);
    setError(null);
    try {
      const res = await apiFetch(`/startups/${startupId}/proactive-check`, {
        method: "POST",
      });
      setAlertsData(res);
    } catch (err: any) {
      setError(err.message || "Proactive check failed.");
    } finally {
      setCheckingAlerts(false);
    }
  }

  async function handleConveneAlertMeeting(alert: any) {
    const startupId = getStoredStartupId();
    if (!startupId || !alert.suggested_meeting) return;
    setConveningAlertId(alert.alert_id);
    setError(null);
    try {
      const m = await apiFetch("/meetings", {
        method: "POST",
        body: JSON.stringify({
          startup_id: startupId,
          ...alert.suggested_meeting,
        }),
      });
      window.location.href = `/meetings?id=${m.id}`;
    } catch (err: any) {
      setError(err.message || "Could not convene meeting from proactive alert.");
    } finally {
      setConveningAlertId(null);
    }
  }

  const startup = dashboard?.startup;
  const counts = dashboard?.counts || {};

  return (
    <AppShell>
      <div className="space-y-6">
        {/* Header */}
        <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
          <div>
            <h1 className="text-2xl font-bold text-white flex items-center gap-2.5">
              <LayoutDashboard className="w-6 h-6 text-indigo-400" />
              Founder Executive Dashboard
            </h1>
            <p className="text-sm text-gray-400 mt-1">
              Unified startup context, executive team status, proactive risk alerts, pending
              approvals, and persisted execution progress.
            </p>
          </div>
          <div className="flex flex-wrap gap-2">
            <Link
              href="/workspace"
              className="inline-flex items-center gap-2 px-4 py-2.5 rounded-xl bg-indigo-600 hover:bg-indigo-500 text-white text-xs font-semibold shadow-lg shadow-indigo-600/25 transition"
            >
              <MessageSquareCode className="w-4 h-4" />
              Ask AI Executive Team
            </Link>
            <Link
              href="/evaluation"
              className="inline-flex items-center gap-2 px-4 py-2.5 rounded-xl bg-[#0B0F19] hover:bg-gray-800 border border-gray-700 text-gray-200 text-xs font-semibold transition"
            >
              <BarChart3 className="w-4 h-4 text-amber-400" />
              Research Benchmark
            </Link>
          </div>
        </div>

        {error && (
          <div className="p-4 rounded-xl bg-red-950/70 border border-red-800 text-xs text-red-200">
            {error}
          </div>
        )}

        {loading ? (
          <div className="p-12 text-center text-gray-400 text-sm">
            Loading startup dashboard...
          </div>
        ) : !startup ? (
          <div className="p-12 rounded-2xl bg-[#0B0F19] border border-gray-800 text-center space-y-4">
            <div className="text-lg font-bold text-white">No Active Startup Workspace</div>
            <p className="text-xs text-gray-400 max-w-md mx-auto">
              Create your startup profile in the Onboarding Wizard or click &ldquo;Load Aditya
              Demo&rdquo; in the sidebar to inspect the complete 90-day launch workflow.
            </p>
            <Link
              href="/onboarding"
              className="inline-flex items-center gap-2 px-5 py-2.5 rounded-xl bg-indigo-600 hover:bg-indigo-500 text-white text-xs font-semibold"
            >
              Start Startup Onboarding Wizard
            </Link>
          </div>
        ) : (
          <>
            {/* Startup Constraints Banner */}
            <div className="p-6 rounded-2xl bg-[#0B0F19] border border-indigo-500/30 space-y-4">
              <div className="flex flex-col md:flex-row md:items-center justify-between gap-3">
                <div>
                  <div className="flex items-center gap-2">
                    <h2 className="text-xl font-bold text-white">{startup.name}</h2>
                    {startup.is_demo && (
                      <span className="px-2 py-0.5 rounded-full text-[10px] font-semibold bg-amber-500/20 text-amber-300 border border-amber-500/30">
                        Aditya Demo
                      </span>
                    )}
                    <span className="px-2 py-0.5 rounded-full text-[10px] font-semibold uppercase bg-indigo-500/20 text-indigo-300 border border-indigo-500/30">
                      {startup.current_stage.replace("_", " ")}
                    </span>
                  </div>
                  <p className="text-xs text-gray-400 mt-1">
                    {startup.tagline || startup.business_idea}
                  </p>
                </div>
                <Link
                  href="/settings"
                  className="text-xs text-indigo-400 hover:underline shrink-0"
                >
                  Edit Constraints →
                </Link>
              </div>

              <div className="grid grid-cols-2 sm:grid-cols-4 gap-3 pt-2">
                <div className="p-3.5 rounded-xl bg-[#111827] border border-gray-800">
                  <div className="text-[11px] text-gray-400 uppercase">Total Budget</div>
                  <div className="text-lg font-bold text-white mt-0.5">
                    {dashboard.formatted_budget}
                  </div>
                  <div className="text-[11px] text-emerald-400">
                    Remaining: {dashboard.formatted_remaining_budget}
                  </div>
                </div>
                <div className="p-3.5 rounded-xl bg-[#111827] border border-gray-800">
                  <div className="text-[11px] text-gray-400 uppercase">Launch Horizon</div>
                  <div className="text-lg font-bold text-white mt-0.5">
                    {startup.launch_deadline_days} Days
                  </div>
                  <div className="text-[11px] text-gray-400">
                    Target: {startup.launch_deadline_date || "Configured"}
                  </div>
                </div>
                <div className="p-3.5 rounded-xl bg-[#111827] border border-gray-800">
                  <div className="text-[11px] text-gray-400 uppercase">Team Capacity</div>
                  <div className="text-lg font-bold text-white mt-0.5">
                    {startup.team_size} Developer(s)
                  </div>
                  <div className="text-[11px] text-gray-400">
                    {(startup.available_skills || []).slice(0, 2).join(" · ") || "Full-Stack"}
                  </div>
                </div>
                <div className="p-3.5 rounded-xl bg-[#111827] border border-gray-800">
                  <div className="text-[11px] text-gray-400 uppercase">Shared Brain</div>
                  <div className="text-lg font-bold text-white mt-0.5">
                    {counts.active_memories || 0} Memories
                  </div>
                  <div className="text-[11px] text-indigo-300">
                    {counts.documents_indexed || 0} RAG Document(s) Indexed
                  </div>
                </div>
              </div>
            </div>

            {/* KPI Summary Row */}
            <div className="grid grid-cols-2 sm:grid-cols-4 gap-4">
              <Link
                href="/decisions"
                className="p-4 rounded-2xl bg-[#0B0F19] border border-gray-800 hover:border-indigo-500/40 transition"
              >
                <div className="flex items-center justify-between text-xs text-gray-400">
                  <span>Pending Approvals</span>
                  <CheckCircle2 className="w-4 h-4 text-amber-400" />
                </div>
                <div className="text-2xl font-bold text-white mt-1">
                  {counts.pending_decisions ?? 0}
                </div>
                <div className="text-[11px] text-gray-400 mt-0.5">
                  {counts.approved_decisions ?? 0} approved
                </div>
              </Link>

              <Link
                href="/meetings"
                className="p-4 rounded-2xl bg-[#0B0F19] border border-gray-800 hover:border-violet-500/40 transition"
              >
                <div className="flex items-center justify-between text-xs text-gray-400">
                  <span>Executive Meetings</span>
                  <MessagesSquare className="w-4 h-4 text-violet-400" />
                </div>
                <div className="text-2xl font-bold text-white mt-1">
                  {counts.total_meetings ?? 0}
                </div>
                <div className="text-[11px] text-violet-300 mt-0.5">
                  {counts.active_meetings ?? 0} awaiting action
                </div>
              </Link>

              <Link
                href="/tasks"
                className="p-4 rounded-2xl bg-[#0B0F19] border border-gray-800 hover:border-emerald-500/40 transition"
              >
                <div className="flex items-center justify-between text-xs text-gray-400">
                  <span>Execution Tasks</span>
                  <ListTodo className="w-4 h-4 text-emerald-400" />
                </div>
                <div className="text-2xl font-bold text-white mt-1">
                  {counts.open_tasks ?? 0} Open
                </div>
                <div className="text-[11px] text-gray-400 mt-0.5">
                  {counts.completed_tasks ?? 0} completed ·{" "}
                  <span className={counts.overdue_tasks > 0 ? "text-red-400 font-semibold" : ""}>
                    {counts.overdue_tasks ?? 0} overdue
                  </span>
                </div>
              </Link>

              <Link
                href="/knowledge"
                className="p-4 rounded-2xl bg-[#0B0F19] border border-gray-800 hover:border-indigo-500/40 transition"
              >
                <div className="flex items-center justify-between text-xs text-gray-400">
                  <span>RAG & Memory</span>
                  <BookOpen className="w-4 h-4 text-indigo-400" />
                </div>
                <div className="text-2xl font-bold text-white mt-1">
                  {counts.documents_indexed ?? 0} Docs
                </div>
                <div className="text-[11px] text-gray-400 mt-0.5">
                  {counts.active_memories ?? 0} active memories
                </div>
              </Link>
            </div>

            {/* Proactive Workflow Alerts (Milestone 9) */}
            <div className="p-6 rounded-2xl bg-[#0B0F19] border border-amber-500/30 space-y-4">
              <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3">
                <div>
                  <h2 className="text-base font-bold text-white flex items-center gap-2">
                    <BellRing className="w-5 h-5 text-amber-400" />
                    Proactive Risk & Constraint Monitor ({alertsData?.alerts_count ?? 0} Alert
                    {alertsData?.alerts_count === 1 ? "" : "s"})
                  </h2>
                  <p className="text-xs text-gray-400 mt-0.5">
                    Continuously checks startup constraints, overdue tasks, unmitigated conflicts,
                    and budget buffers to raise justified alerts before problems compound.
                  </p>
                </div>
                <button
                  onClick={handleRunProactiveCheck}
                  disabled={checkingAlerts}
                  className="inline-flex items-center gap-1.5 px-3.5 py-2 rounded-xl bg-amber-600/20 hover:bg-amber-600/30 border border-amber-500/40 text-amber-300 text-xs font-semibold transition shrink-0"
                >
                  <RefreshCw className={`w-3.5 h-3.5 ${checkingAlerts ? "animate-spin" : ""}`} />
                  {checkingAlerts ? "Scanning Constraints..." : "Run Proactive Check"}
                </button>
              </div>

              {!alertsData || (alertsData.alerts || []).length === 0 ? (
                <div className="p-4 rounded-xl bg-emerald-950/20 border border-emerald-800/40 text-xs text-emerald-300 flex items-center gap-2">
                  <CheckCircle2 className="w-4 h-4 shrink-0" />
                  <span>
                    All monitored startup health conditions (budget reserve, task schedule, and
                    approval backlog) are currently within healthy thresholds.
                  </span>
                </div>
              ) : (
                <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
                  {alertsData.alerts.map((al: any) => (
                    <div
                      key={al.alert_id}
                      className="p-4 rounded-xl bg-[#111827] border border-amber-500/30 space-y-2 text-xs"
                    >
                      <div className="flex items-center justify-between gap-2">
                        <span className="font-bold text-white">{al.title}</span>
                        <span
                          className={`px-2 py-0.5 rounded uppercase text-[10px] font-semibold ${
                            al.severity === "critical"
                              ? "bg-red-500/20 text-red-300"
                              : "bg-amber-500/20 text-amber-300"
                          }`}
                        >
                          {al.agent_role.toUpperCase()} · {al.severity}
                        </span>
                      </div>
                      <p className="text-gray-300 leading-relaxed">{al.explanation}</p>
                      <div className="text-[11px] text-emerald-300">
                        <strong>Recommended Action:</strong> {al.recommended_action}
                      </div>
                      {al.suggested_meeting && (
                        <button
                          onClick={() => handleConveneAlertMeeting(al)}
                          disabled={conveningAlertId === al.alert_id}
                          className="mt-1 inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg bg-violet-600/25 hover:bg-violet-600/40 border border-violet-500/40 text-violet-200 text-[11px] font-semibold"
                        >
                          <Sparkles className="w-3 h-3" />
                          {conveningAlertId === al.alert_id
                            ? "Convening Meeting..."
                            : "Convene Suggested Executive Meeting"}
                        </button>
                      )}
                    </div>
                  ))}
                </div>
              )}
            </div>

            {/* Pending Decisions & Active Meetings */}
            <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
              <div className="p-6 rounded-2xl bg-[#0B0F19] border border-gray-800 space-y-4">
                <div className="flex items-center justify-between">
                  <h2 className="text-base font-bold text-white flex items-center gap-2">
                    <CheckCircle2 className="w-4 h-4 text-emerald-400" />
                    Pending Founder Approval Gates
                  </h2>
                  <Link href="/decisions" className="text-xs text-indigo-400 hover:underline">
                    View All →
                  </Link>
                </div>
                {(dashboard.pending_decisions || []).length === 0 ? (
                  <div className="p-4 rounded-xl bg-[#111827] text-xs text-gray-400">
                    No decisions currently awaiting approval. Submit a request in Workspace.
                  </div>
                ) : (
                  <div className="space-y-3">
                    {dashboard.pending_decisions.map((d: any) => (
                      <Link
                        key={d.id}
                        href={`/decisions?id=${d.id}`}
                        className="block p-4 rounded-xl bg-[#111827] border border-gray-800 hover:border-indigo-500/50 transition space-y-1.5"
                      >
                        <div className="flex items-center justify-between">
                          <span className="text-xs font-bold text-white">{d.title}</span>
                          <span className="px-2 py-0.5 rounded bg-amber-500/20 text-amber-300 text-[10px] uppercase font-semibold">
                            Awaiting Approval
                          </span>
                        </div>
                        <p className="text-xs text-gray-400 line-clamp-2">
                          {d.recommended_option}
                        </p>
                        <div className="text-[11px] text-indigo-300">
                          Est. Spend: {formatCurrency(d.estimated_budget_impact, startup.currency)}{" "}
                          · Timeline: {d.estimated_timeline_days}d
                        </div>
                      </Link>
                    ))}
                  </div>
                )}
              </div>

              <div className="p-6 rounded-2xl bg-[#0B0F19] border border-gray-800 space-y-4">
                <div className="flex items-center justify-between">
                  <h2 className="text-base font-bold text-white flex items-center gap-2">
                    <MessagesSquare className="w-4 h-4 text-violet-400" />
                    Active Executive Meetings
                  </h2>
                  <Link href="/meetings" className="text-xs text-indigo-400 hover:underline">
                    Open Room →
                  </Link>
                </div>
                {(dashboard.active_meetings || []).length === 0 ? (
                  <div className="p-4 rounded-xl bg-[#111827] text-xs text-gray-400">
                    No active meetings awaiting decision. View completed meetings in the Meeting
                    Room.
                  </div>
                ) : (
                  <div className="space-y-3">
                    {dashboard.active_meetings.map((m: any) => (
                      <Link
                        key={m.id}
                        href={`/meetings?id=${m.id}`}
                        className="block p-4 rounded-xl bg-[#111827] border border-gray-800 hover:border-violet-500/50 transition space-y-1"
                      >
                        <div className="flex items-center justify-between">
                          <span className="text-xs font-bold text-white">{m.title}</span>
                          <span className="px-2 py-0.5 rounded bg-violet-500/20 text-violet-300 text-[10px] uppercase">
                            {m.rounds_completed} Rounds
                          </span>
                        </div>
                        <div className="text-[11px] text-gray-400">
                          Trigger: {m.trigger_type.replace(/_/g, " ")} · Status:{" "}
                          {m.status.replace(/_/g, " ")}
                        </div>
                      </Link>
                    ))}
                  </div>
                )}
              </div>
            </div>

            {/* AI Executive Team & Upcoming Tasks */}
            <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
              <div className="p-6 rounded-2xl bg-[#0B0F19] border border-gray-800 space-y-4">
                <div className="flex items-center justify-between">
                  <h2 className="text-base font-bold text-white flex items-center gap-2">
                    <Users className="w-4 h-4 text-indigo-400" />
                    AI Executive Team Status
                  </h2>
                  <Link href="/team" className="text-xs text-indigo-400 hover:underline">
                    Configure Agents →
                  </Link>
                </div>
                <div className="space-y-2">
                  {(dashboard.ai_team_status || []).map((ag: any) => (
                    <div
                      key={ag.role_slug}
                      className="p-3 rounded-xl bg-[#111827] border border-gray-800 flex items-center justify-between text-xs"
                    >
                      <div>
                        <div className="font-semibold text-white flex items-center gap-2">
                          <span>{ag.display_name}</span>
                          <span
                            className={`px-1.5 py-0.5 rounded text-[10px] ${
                              ag.is_mvp_core
                                ? "bg-indigo-500/20 text-indigo-300"
                                : "bg-gray-800 text-gray-400"
                            }`}
                          >
                            {ag.is_mvp_core ? "MVP" : "Extended"}
                          </span>
                        </div>
                        <div className="text-[11px] text-gray-400">{ag.department}</div>
                      </div>
                      <span
                        className={`px-2 py-0.5 rounded text-[10px] uppercase font-mono ${
                          ag.last_run_status === "completed"
                            ? "bg-emerald-500/20 text-emerald-300"
                            : "bg-gray-800 text-gray-400"
                        }`}
                      >
                        {ag.last_run_status}
                      </span>
                    </div>
                  ))}
                </div>
              </div>

              <div className="p-6 rounded-2xl bg-[#0B0F19] border border-gray-800 space-y-4">
                <div className="flex items-center justify-between">
                  <h2 className="text-base font-bold text-white flex items-center gap-2">
                    <ListTodo className="w-4 h-4 text-emerald-400" />
                    Upcoming Approved Execution Tasks
                  </h2>
                  <Link href="/tasks" className="text-xs text-indigo-400 hover:underline">
                    Tasks Board →
                  </Link>
                </div>
                {(dashboard.upcoming_tasks || []).length === 0 ? (
                  <div className="p-4 rounded-xl bg-[#111827] text-xs text-gray-400">
                    No open tasks yet. Approve a pending decision in Decision Center to generate
                    tasks.
                  </div>
                ) : (
                  <div className="space-y-2">
                    {dashboard.upcoming_tasks.map((t: any) => (
                      <div
                        key={t.id}
                        className="p-3 rounded-xl bg-[#111827] border border-gray-800 flex items-center justify-between text-xs gap-2"
                      >
                        <div className="min-w-0">
                          <div className="font-semibold text-white truncate">{t.title}</div>
                          <div className="text-[11px] text-gray-400">
                            {t.owner_role.toUpperCase()} · Due: {t.due_date}
                          </div>
                        </div>
                        <span
                          className={`px-2 py-0.5 rounded text-[10px] uppercase shrink-0 ${
                            t.is_overdue
                              ? "bg-red-500/20 text-red-300 font-bold"
                              : "bg-gray-800 text-gray-300"
                          }`}
                        >
                          {t.is_overdue ? "OVERDUE" : t.status}
                        </span>
                      </div>
                    ))}
                  </div>
                )}
              </div>
            </div>

            {/* Risks & Recent Audit Activity */}
            <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
              <div className="p-6 rounded-2xl bg-[#0B0F19] border border-gray-800 space-y-3">
                <h2 className="text-base font-bold text-white flex items-center gap-2">
                  <AlertTriangle className="w-4 h-4 text-amber-400" />
                  Tracked Constraints & Cross-Functional Risks
                </h2>
                <div className="space-y-2 text-xs">
                  {(dashboard.important_risks || []).map((r: string, i: number) => (
                    <div
                      key={i}
                      className="p-3 rounded-xl bg-[#111827] border border-gray-800 text-gray-300"
                    >
                      • {r}
                    </div>
                  ))}
                </div>
              </div>

              <div className="p-6 rounded-2xl bg-[#0B0F19] border border-gray-800 space-y-3">
                <div className="flex items-center justify-between">
                  <h2 className="text-base font-bold text-white flex items-center gap-2">
                    <ShieldAlert className="w-4 h-4 text-indigo-400" />
                    Recent Traceable Activity
                  </h2>
                  <Link href="/audit" className="text-xs text-indigo-400 hover:underline">
                    Full Audit Log →
                  </Link>
                </div>
                <div className="space-y-2 text-xs">
                  {(dashboard.recent_activity || []).slice(0, 6).map((a: any) => (
                    <div
                      key={a.id}
                      className="p-3 rounded-xl bg-[#111827] border border-gray-800 space-y-0.5"
                    >
                      <div className="flex items-center justify-between text-[10px] text-indigo-300 font-mono">
                        <span>{a.event_type}</span>
                        <span className="text-gray-500">
                          {new Date(a.created_at).toLocaleTimeString()}
                        </span>
                      </div>
                      <div className="text-gray-200">{a.summary}</div>
                    </div>
                  ))}
                </div>
              </div>
            </div>
          </>
        )}
      </div>
    </AppShell>
  );
}
