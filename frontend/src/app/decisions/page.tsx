"use client";

import React, { Suspense, useEffect, useState } from "react";
import Link from "next/link";
import { useSearchParams } from "next/navigation";
import AppShell from "@/components/AppShell";
import { apiFetch, formatCurrency, getStoredStartupId } from "@/lib/api";
import {
  CheckCircle2,
  XCircle,
  RotateCcw,
  ShieldCheck,
  ListTodo,
  AlertTriangle,
  BookOpen,
  Sparkles,
} from "lucide-react";

function DecisionsContent() {
  const searchParams = useSearchParams();
  const requestedId = searchParams.get("id");

  const [decisions, setDecisions] = useState<any[]>([]);
  const [selected, setSelected] = useState<any>(null);
  const [startupCurrency, setStartupCurrency] = useState("INR");
  const [reason, setReason] = useState("");
  const [acting, setActing] = useState(false);
  const [loading, setLoading] = useState(true);
  const [banner, setBanner] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    loadDecisions();
    const onStartupChanged = () => loadDecisions();
    window.addEventListener("foundstack:startup-changed", onStartupChanged);
    return () => window.removeEventListener("foundstack:startup-changed", onStartupChanged);
  }, [requestedId]);

  async function loadDecisions(preferredId?: string) {
    const startupId = getStoredStartupId();
    if (!startupId) {
      setLoading(false);
      return;
    }
    setLoading(true);
    setError(null);
    try {
      const [list, startup] = await Promise.all([
        apiFetch(`/decisions?startup_id=${startupId}`),
        apiFetch(`/startups/${startupId}`).catch(() => null),
      ]);
      if (startup?.currency) {
        setStartupCurrency(startup.currency);
      }
      setDecisions(list || []);
      if (list && list.length > 0) {
        const targetId = preferredId || requestedId;
        const matched = targetId ? list.find((d: any) => d.id === targetId) : null;
        const active = matched || list[0];
        setSelected(active);
        if (!reason) {
          setReason(
            startup?.is_demo
              ? "Approved Option B: Lock P0 scope, staging UI freeze, cap pre-launch marketing, and preserve 10% contingency reserve."
              : "Approved executive recommendation with tracked milestones and contingency reserve."
          );
        }
      } else {
        setSelected(null);
      }
    } catch (err: any) {
      setError(err.message || "Failed to load decisions.");
    } finally {
      setLoading(false);
    }
  }

  async function handleAction(action: "approve" | "reject" | "request-revision") {
    if (!selected) return;
    if (!reason.trim() || reason.trim().length < 3) {
      setError("Please enter a decision rationale or revision note (minimum 3 characters).");
      return;
    }
    setActing(true);
    setError(null);
    setBanner(null);
    try {
      const updated = await apiFetch(`/decisions/${selected.id}/${action}`, {
        method: "POST",
        headers: {
          "Idempotency-Key": `ui-${selected.id}-${action}`,
        },
        body: JSON.stringify({ reason: reason.trim() }),
      });
      setSelected(updated);
      await loadDecisions(updated.id);
      if (action === "approve") {
        setBanner(
          `Decision Approved! ${
            updated.resulting_tasks?.length || 0
          } persisted execution tasks created and recorded in Organizational Memory.`
        );
      } else if (action === "reject") {
        setBanner("Decision Rejected. No execution tasks were created.");
      } else {
        setBanner("Revision requested and logged to Audit Trail. You can re-run the executive team with your feedback below.");
      }
    } catch (err: any) {
      setError(err.message || "Action failed.");
    } finally {
      setActing(false);
    }
  }

  async function handleReviseAndRerun() {
    if (!selected) return;
    if (!reason.trim() || reason.trim().length < 3) {
      setError("Please enter your revision feedback first.");
      return;
    }
    setActing(true);
    setError(null);
    setBanner(null);
    try {
      const workflow = await apiFetch(`/decisions/${selected.id}/revise-and-rerun`, {
        method: "POST",
        body: JSON.stringify({ reason: reason.trim() }),
      });
      await loadDecisions(workflow.decision_id);
      setBanner(
        "Executive team re-convened with your revision feedback and produced an updated recommendation awaiting your approval."
      );
    } catch (err: any) {
      setError(err.message || "Failed to re-run executive revision.");
    } finally {
      setActing(false);
    }
  }

  return (
    <AppShell>
      <div className="space-y-6">
        <div>
          <h1 className="text-2xl font-bold text-white flex items-center gap-2.5">
            <ShieldCheck className="w-6 h-6 text-emerald-400" />
            Decision Center & Founder Approval Gates
          </h1>
          <p className="text-sm text-gray-400 mt-1">
            Review options, evidence, assumptions, risks, and unresolved objections. Server-side
            approval gates ensure only founder-approved decisions create execution tasks and enter
            authoritative Organizational Memory.
          </p>
        </div>

        {banner && (
          <div className="p-4 rounded-xl bg-emerald-950/70 border border-emerald-700 text-xs text-emerald-200 flex items-center justify-between gap-2">
            <span>{banner}</span>
            <Link href="/tasks" className="underline font-semibold shrink-0">
              View Persisted Tasks →
            </Link>
          </div>
        )}

        {error && (
          <div className="p-4 rounded-xl bg-red-950/70 border border-red-800 text-xs text-red-200">
            {error}
          </div>
        )}

        {loading ? (
          <div className="p-12 text-center text-gray-400 text-sm">Loading decision records...</div>
        ) : decisions.length === 0 ? (
          <div className="p-12 rounded-2xl bg-[#0B0F19] border border-gray-800 text-center text-sm text-gray-400">
            No decision records yet. Submit a founder request in{" "}
            <Link href="/workspace" className="text-indigo-400 underline">
              Workspace
            </Link>{" "}
            first.
          </div>
        ) : (
          <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
            {/* Decisions List */}
            <div className="space-y-3">
              {decisions.map((d) => (
                <button
                  key={d.id}
                  onClick={() => setSelected(d)}
                  className={`w-full text-left p-4 rounded-2xl border transition ${
                    selected?.id === d.id
                      ? "bg-indigo-600/15 border-indigo-500/50"
                      : "bg-[#0B0F19] border-gray-800 hover:border-gray-700"
                  }`}
                >
                  <div className="flex items-center justify-between mb-1.5">
                    <span
                      className={`px-2 py-0.5 rounded-full text-[10px] font-semibold uppercase ${
                        d.status === "approved"
                          ? "bg-emerald-500/20 text-emerald-300"
                          : d.status === "rejected"
                          ? "bg-red-500/20 text-red-300"
                          : "bg-amber-500/20 text-amber-300"
                      }`}
                    >
                      {d.status.replace(/_/g, " ")}
                    </span>
                    <span className="text-[11px] text-gray-400">
                      {d.resulting_tasks?.length || 0} Tasks
                    </span>
                  </div>
                  <div className="text-xs font-bold text-white">{d.title}</div>
                </button>
              ))}
            </div>

            {/* Selected Decision Detail */}
            {selected && (
              <div className="lg:col-span-2 space-y-6">
                <div className="p-6 rounded-2xl bg-[#0B0F19] border border-gray-800 space-y-5">
                  <div className="flex flex-wrap items-center justify-between gap-2 border-b border-gray-800 pb-4">
                    <div>
                      <h2 className="text-lg font-bold text-white">{selected.title}</h2>
                      <div className="text-xs text-gray-400 mt-0.5">
                        Problem Statement: {selected.problem_statement}
                      </div>
                    </div>
                    <span className="px-3 py-1 rounded-full text-xs font-bold uppercase bg-indigo-500/20 text-indigo-300 border border-indigo-500/30">
                      {selected.status.replace(/_/g, " ")}
                    </span>
                  </div>

                  {/* Recommended Option */}
                  <div className="p-4 rounded-xl bg-indigo-950/30 border border-indigo-700/50">
                    <div className="text-xs font-bold uppercase text-indigo-300 mb-1">
                      Recommended Executive Option
                    </div>
                    <p className="text-sm text-white font-medium leading-relaxed">
                      {selected.recommended_option}
                    </p>
                  </div>

                  {/* Options Considered */}
                  <div>
                    <h3 className="text-xs font-semibold uppercase tracking-wider text-gray-400 mb-2.5">
                      Options Evaluated
                    </h3>
                    <div className="grid grid-cols-1 md:grid-cols-3 gap-3">
                      {(selected.options_considered || []).map((opt: any) => (
                        <div
                          key={opt.option_id}
                          className={`p-3.5 rounded-xl border text-xs space-y-2 ${
                            opt.recommended
                              ? "bg-emerald-950/20 border-emerald-600/50"
                              : "bg-[#111827] border-gray-800"
                          }`}
                        >
                          <div className="font-bold text-white">{opt.title}</div>
                          <div className="text-[11px] text-indigo-300">
                            Est. Days: {opt.estimated_days}d · Spend:{" "}
                            {formatCurrency(opt.estimated_cost || 0, startupCurrency)}
                          </div>
                          {opt.pros?.length > 0 && (
                            <div className="text-[11px] text-emerald-300">
                              {opt.pros.map((p: string, idx: number) => (
                                <div key={idx}>+ {p}</div>
                              ))}
                            </div>
                          )}
                          {opt.cons?.length > 0 && (
                            <div className="text-[11px] text-amber-300">
                              {opt.cons.map((c: string, idx: number) => (
                                <div key={idx}>− {c}</div>
                              ))}
                            </div>
                          )}
                        </div>
                      ))}
                    </div>
                  </div>

                  {/* Assumptions, Risks & Evidence Sources */}
                  <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                    {selected.assumptions?.length > 0 && (
                      <div className="p-4 rounded-xl bg-[#111827] border border-gray-800 space-y-1.5 text-xs">
                        <div className="font-bold text-indigo-300 uppercase text-[11px]">
                          Key Assumptions
                        </div>
                        <ul className="space-y-1 text-gray-300">
                          {selected.assumptions.map((a: string, i: number) => (
                            <li key={i}>• {a}</li>
                          ))}
                        </ul>
                      </div>
                    )}
                    {selected.risks?.length > 0 && (
                      <div className="p-4 rounded-xl bg-[#111827] border border-gray-800 space-y-1.5 text-xs">
                        <div className="font-bold text-amber-300 uppercase text-[11px]">
                          Identified Risks
                        </div>
                        <ul className="space-y-1 text-gray-300">
                          {selected.risks.map((r: string, i: number) => (
                            <li key={i}>• {r}</li>
                          ))}
                        </ul>
                      </div>
                    )}
                  </div>

                  {selected.evidence_and_sources?.length > 0 && (
                    <div className="p-4 rounded-xl bg-[#111827] border border-gray-800 space-y-2 text-xs">
                      <div className="font-bold text-indigo-300 flex items-center gap-1.5 text-[11px] uppercase">
                        <BookOpen className="w-3.5 h-3.5" />
                        Cited RAG Knowledge Sources ({selected.evidence_and_sources.length})
                      </div>
                      <div className="space-y-1.5">
                        {selected.evidence_and_sources.map((cit: any, idx: number) => (
                          <div key={idx} className="text-[11px] text-gray-300">
                            <span className="text-indigo-300 font-semibold">
                              [{cit.filename} · Page {cit.page_number} · Scope {cit.scope}]
                            </span>{" "}
                            {cit.excerpt}
                          </div>
                        ))}
                      </div>
                    </div>
                  )}

                  {/* Unresolved Objections & Risks */}
                  {selected.unresolved_objections?.length > 0 && (
                    <div className="p-4 rounded-xl bg-amber-950/20 border border-amber-800/50 space-y-2">
                      <div className="text-xs font-bold text-amber-300 flex items-center gap-1.5">
                        <AlertTriangle className="w-4 h-4" />
                        Recorded Executive Objections & Tradeoffs
                      </div>
                      {selected.unresolved_objections.map((obj: any, i: number) => (
                        <div key={i} className="text-xs text-gray-200">
                          <strong className="uppercase">{obj.agent_role}:</strong>{" "}
                          {obj.dissent_statement}
                        </div>
                      ))}
                    </div>
                  )}

                  {/* Founder Approval Gate Controls */}
                  <div className="pt-4 border-t border-gray-800 space-y-3">
                    <label className="block text-xs font-semibold text-gray-300">
                      Founder Decision Rationale / Revision Note *
                    </label>
                    <textarea
                      rows={2}
                      value={reason}
                      onChange={(e) => setReason(e.target.value)}
                      placeholder="Enter your approval rationale, rejection reason, or revision feedback..."
                      className="w-full bg-[#111827] border border-gray-700 rounded-xl p-3 text-xs text-white"
                    />
                    <div className="flex flex-wrap gap-3">
                      <button
                        onClick={() => handleAction("approve")}
                        disabled={acting}
                        className="inline-flex items-center gap-2 px-5 py-2.5 rounded-xl bg-emerald-600 hover:bg-emerald-500 text-white text-xs font-semibold shadow-lg shadow-emerald-600/25 transition disabled:opacity-50"
                      >
                        <CheckCircle2 className="w-4 h-4" />
                        {selected.status === "approved"
                          ? "Re-Verify Idempotent Approval"
                          : "Approve & Generate Execution Tasks"}
                      </button>

                      {selected.status !== "approved" && (
                        <>
                          <button
                            onClick={() => handleAction("request-revision")}
                            disabled={acting}
                            className="inline-flex items-center gap-2 px-4 py-2.5 rounded-xl bg-amber-600/20 hover:bg-amber-600/30 border border-amber-500/40 text-amber-300 text-xs font-semibold transition"
                          >
                            <RotateCcw className="w-4 h-4" />
                            Request Revision
                          </button>
                          <button
                            onClick={handleReviseAndRerun}
                            disabled={acting}
                            className="inline-flex items-center gap-2 px-4 py-2.5 rounded-xl bg-violet-600/20 hover:bg-violet-600/30 border border-violet-500/40 text-violet-300 text-xs font-semibold transition"
                          >
                            <Sparkles className="w-4 h-4" />
                            {acting ? "Re-Convening Team..." : "Revise & Re-Run Meeting"}
                          </button>
                          <button
                            onClick={() => handleAction("reject")}
                            disabled={acting}
                            className="inline-flex items-center gap-2 px-4 py-2.5 rounded-xl bg-red-600/20 hover:bg-red-600/30 border border-red-500/40 text-red-300 text-xs font-semibold transition"
                          >
                            <XCircle className="w-4 h-4" />
                            Reject Decision
                          </button>
                        </>
                      )}
                    </div>
                  </div>
                </div>

                {/* Resulting Persisted Tasks */}
                {selected.resulting_tasks?.length > 0 && (
                  <div className="p-6 rounded-2xl bg-[#0B0F19] border border-gray-800 space-y-3">
                    <div className="flex items-center justify-between">
                      <h3 className="text-sm font-bold text-white flex items-center gap-2">
                        <ListTodo className="w-4 h-4 text-emerald-400" />
                        Persisted Database Tasks Created ({selected.resulting_tasks.length})
                      </h3>
                      <Link href="/tasks" className="text-xs text-indigo-400 hover:underline">
                        Manage in Tasks Board →
                      </Link>
                    </div>
                    <div className="space-y-2">
                      {selected.resulting_tasks.map((t: any) => (
                        <div
                          key={t.id}
                          className="p-3 rounded-xl bg-[#111827] border border-gray-800 flex items-center justify-between text-xs"
                        >
                          <div>
                            <div className="font-semibold text-white">{t.title}</div>
                            <div className="text-gray-400 text-[11px]">
                              Owner: {t.owner_role.toUpperCase()} · Due: {t.due_date}
                            </div>
                          </div>
                          <span className="px-2.5 py-0.5 rounded bg-gray-800 text-gray-300 uppercase text-[10px]">
                            {t.status}
                          </span>
                        </div>
                      ))}
                    </div>
                  </div>
                )}
              </div>
            )}
          </div>
        )}
      </div>
    </AppShell>
  );
}

export default function DecisionsPage() {
  return (
    <Suspense
      fallback={
        <AppShell>
          <div className="p-12 text-center text-gray-400 text-sm">Loading Decision Center...</div>
        </AppShell>
      }
    >
      <DecisionsContent />
    </Suspense>
  );
}
