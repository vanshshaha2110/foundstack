"use client";

import React, { Suspense, useEffect, useState } from "react";
import Link from "next/link";
import { useSearchParams } from "next/navigation";
import AppShell from "@/components/AppShell";
import { API_BASE_URL, apiFetch, getStoredStartupId, getStoredToken } from "@/lib/api";
import {
  MessagesSquare,
  AlertTriangle,
  CheckCircle2,
  Users,
  Sparkles,
  Radio,
  PlusCircle,
} from "lucide-react";

const ALL_ROLES = ["cto", "cfo", "pm", "cmo", "ceo", "sales", "hr"];

function MeetingsContent() {
  const searchParams = useSearchParams();
  const requestedId = searchParams.get("id");

  const [meetings, setMeetings] = useState<any[]>([]);
  const [selected, setSelected] = useState<any>(null);
  const [loading, setLoading] = useState(true);
  const [creating, setCreating] = useState(false);
  const [showCustomForm, setShowCustomForm] = useState(false);
  const [customTitle, setCustomTitle] = useState(
    "Executive Alignment: Scope, Budget & Freeze Handoff"
  );
  const [customObjective, setCustomObjective] = useState(
    "Can we launch the MVP within our budget, deadline, and developer capacity?"
  );
  const [customDecision, setCustomDecision] = useState(
    "Arbitrate CTO timeline, CFO budget cap, PM P0 scope cut, and CMO staging UI freeze."
  );
  const [selectedRoles, setSelectedRoles] = useState<string[]>(["cto", "cfo", "pm", "cmo"]);
  const [maxRounds, setMaxRounds] = useState("3");

  // Live SSE streaming state
  const [streaming, setStreaming] = useState(false);
  const [streamedEvents, setStreamedEvents] = useState<any[] | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    loadMeetings();
    const onStartupChanged = () => loadMeetings();
    window.addEventListener("foundstack:startup-changed", onStartupChanged);
    return () => window.removeEventListener("foundstack:startup-changed", onStartupChanged);
  }, [requestedId]);

  async function loadMeetings(preferredId?: string) {
    setLoading(true);
    setError(null);
    try {
      const startupId = getStoredStartupId();
      if (!startupId) return;
      const list = await apiFetch(`/meetings?startup_id=${startupId}`);
      setMeetings(list || []);
      if (list && list.length > 0) {
        const targetId = preferredId || requestedId;
        const matched = targetId ? list.find((m: any) => m.id === targetId) : null;
        setSelected(matched || list[0]);
        setStreamedEvents(null);
      } else {
        setSelected(null);
      }
    } catch (err: any) {
      setError(err.message || "Failed to load executive meetings.");
    } finally {
      setLoading(false);
    }
  }

  function toggleRole(role: string) {
    setSelectedRoles((prev) =>
      prev.includes(role) ? prev.filter((r) => r !== role) : [...prev, role]
    );
  }

  async function handleConveneManualMeeting(e: React.FormEvent) {
    e.preventDefault();
    const startupId = getStoredStartupId();
    if (!startupId) return;
    if (selectedRoles.length < 2) {
      setError("Select at least 2 executive participants for a cross-functional meeting.");
      return;
    }
    setCreating(true);
    setError(null);
    try {
      const m = await apiFetch("/meetings", {
        method: "POST",
        body: JSON.stringify({
          startup_id: startupId,
          title: customTitle.trim(),
          objective: customObjective.trim(),
          decision_to_make: customDecision.trim(),
          participant_roles: selectedRoles,
          max_rounds: parseInt(maxRounds, 10) || 3,
        }),
      });
      setShowCustomForm(false);
      await loadMeetings(m.id);
    } catch (err: any) {
      setError(err.message || "Failed to convene executive meeting.");
    } finally {
      setCreating(false);
    }
  }

  async function handleStreamSSE(meetingId: string) {
    setStreaming(true);
    setStreamedEvents([]);
    setError(null);
    try {
      const token = getStoredToken();
      const res = await fetch(`${API_BASE_URL}/meetings/${meetingId}/stream`, {
        headers: token ? { Authorization: `Bearer ${token}` } : {},
      });
      if (!res.ok || !res.body) {
        throw new Error(`SSE stream failed (HTTP ${res.status})`);
      }
      const reader = res.body.getReader();
      const decoder = new TextDecoder();
      let buffer = "";
      while (true) {
        const { done, value } = await reader.read();
        if (done) break;
        buffer += decoder.decode(value, { stream: true });
        const blocks = buffer.split("\n\n");
        buffer = blocks.pop() || "";
        for (const blk of blocks) {
          const eventLine = blk.split("\n").find((l) => l.startsWith("event:"));
          const dataLine = blk.split("\n").find((l) => l.startsWith("data:"));
          if (eventLine?.includes("meeting_event") && dataLine) {
            const payload = JSON.parse(dataLine.replace(/^data:\s*/, ""));
            setStreamedEvents((prev) => [...(prev || []), payload]);
            await new Promise((r) => setTimeout(r, 120));
          }
        }
      }
    } catch (err: any) {
      setError(err.message || "SSE streaming error.");
      setStreamedEvents(null);
    } finally {
      setStreaming(false);
    }
  }

  const displayedEvents = streamedEvents !== null ? streamedEvents : selected?.events || [];

  return (
    <AppShell>
      <div className="space-y-6">
        <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
          <div>
            <h1 className="text-2xl font-bold text-white flex items-center gap-2.5">
              <MessagesSquare className="w-6 h-6 text-violet-400" />
              Live Executive Meeting Room
            </h1>
            <p className="text-sm text-gray-400 mt-1">
              Persistent multi-round executive debates with structured initial positions,
              cross-functional objections, bounded revisions, consensus, and unresolved dissent.
            </p>
          </div>
          <button
            onClick={() => setShowCustomForm(!showCustomForm)}
            className="inline-flex items-center gap-2 px-4 py-2.5 rounded-xl bg-violet-600 hover:bg-violet-500 text-white text-xs font-semibold shadow-lg shadow-violet-600/25 transition shrink-0"
          >
            <PlusCircle className="w-4 h-4" />
            {showCustomForm ? "Close Meeting Form" : "Convene New Executive Meeting"}
          </button>
        </div>

        {error && (
          <div className="p-4 rounded-xl bg-red-950/70 border border-red-800 text-xs text-red-200">
            {error}
          </div>
        )}

        {showCustomForm && (
          <form
            onSubmit={handleConveneManualMeeting}
            className="p-6 rounded-2xl bg-[#0B0F19] border border-violet-500/40 space-y-4"
          >
            <div className="text-sm font-bold text-white flex items-center gap-2">
              <Sparkles className="w-4 h-4 text-violet-400" />
              Configure Executive Meeting
            </div>
            <div className="grid grid-cols-1 md:grid-cols-2 gap-4 text-xs">
              <div>
                <label className="block text-gray-400 mb-1">Meeting Title</label>
                <input
                  type="text"
                  required
                  value={customTitle}
                  onChange={(e) => setCustomTitle(e.target.value)}
                  className="w-full bg-[#111827] border border-gray-700 rounded-xl px-3 py-2 text-white"
                />
              </div>
              <div>
                <label className="block text-gray-400 mb-1">Max Bounded Rounds (1–3)</label>
                <input
                  type="number"
                  min={1}
                  max={3}
                  value={maxRounds}
                  onChange={(e) => setMaxRounds(e.target.value)}
                  className="w-full bg-[#111827] border border-gray-700 rounded-xl px-3 py-2 text-white"
                />
              </div>
              <div>
                <label className="block text-gray-400 mb-1">Objective / Question</label>
                <textarea
                  rows={2}
                  required
                  value={customObjective}
                  onChange={(e) => setCustomObjective(e.target.value)}
                  className="w-full bg-[#111827] border border-gray-700 rounded-xl px-3 py-2 text-white"
                />
              </div>
              <div>
                <label className="block text-gray-400 mb-1">Decision to Make</label>
                <textarea
                  rows={2}
                  required
                  value={customDecision}
                  onChange={(e) => setCustomDecision(e.target.value)}
                  className="w-full bg-[#111827] border border-gray-700 rounded-xl px-3 py-2 text-white"
                />
              </div>
            </div>
            <div>
              <label className="block text-xs text-gray-400 mb-2">
                Select Participants (max 6)
              </label>
              <div className="flex flex-wrap gap-2">
                {ALL_ROLES.map((r) => (
                  <button
                    key={r}
                    type="button"
                    onClick={() => toggleRole(r)}
                    className={`px-3 py-1.5 rounded-lg text-xs font-semibold uppercase transition ${
                      selectedRoles.includes(r)
                        ? "bg-violet-600 text-white"
                        : "bg-[#111827] border border-gray-700 text-gray-400"
                    }`}
                  >
                    {r}
                  </button>
                ))}
              </div>
            </div>
            <button
              type="submit"
              disabled={creating}
              className="px-5 py-2.5 rounded-xl bg-violet-600 hover:bg-violet-500 text-white text-xs font-semibold disabled:opacity-50"
            >
              {creating ? "Running Bounded Executive Rounds..." : "Start Executive Meeting"}
            </button>
          </form>
        )}

        {loading ? (
          <div className="p-12 text-center text-gray-400 text-sm">
            Loading persisted executive meetings...
          </div>
        ) : meetings.length === 0 ? (
          <div className="p-12 rounded-2xl bg-[#0B0F19] border border-gray-800 text-center space-y-4">
            <div className="text-base font-bold text-white">No Executive Meetings Yet</div>
            <p className="text-xs text-gray-400 max-w-md mx-auto">
              Convene an executive meeting above or ask &ldquo;Can we launch the MVP in 90
              days?&rdquo; in the{" "}
              <Link href="/workspace" className="text-indigo-400 underline">
                Workspace
              </Link>
              .
            </p>
          </div>
        ) : (
          <div className="grid grid-cols-1 lg:grid-cols-4 gap-6">
            {/* Left Sidebar: Meetings List */}
            <div className="space-y-3">
              {meetings.map((m) => (
                <button
                  key={m.id}
                  onClick={() => {
                    setSelected(m);
                    setStreamedEvents(null);
                  }}
                  className={`w-full text-left p-4 rounded-2xl border transition ${
                    selected?.id === m.id
                      ? "bg-violet-600/15 border-violet-500/50"
                      : "bg-[#0B0F19] border-gray-800 hover:border-gray-700"
                  }`}
                >
                  <div className="text-xs font-bold text-white line-clamp-2">{m.title}</div>
                  <div className="mt-2 flex items-center justify-between text-[11px] text-gray-400">
                    <span className="uppercase text-violet-300">
                      {m.status.replace(/_/g, " ")}
                    </span>
                    <span>{m.rounds_completed} Rounds</span>
                  </div>
                </button>
              ))}
            </div>

            {/* Main Meeting Room View */}
            {selected && (
              <div className="lg:col-span-3 space-y-6">
                {/* Objective & Trigger Header */}
                <div className="p-6 rounded-2xl bg-[#0B0F19] border border-gray-800 space-y-4">
                  <div className="flex flex-wrap items-center justify-between gap-2">
                    <div>
                      <div className="flex flex-wrap items-center gap-2">
                        <span className="px-2.5 py-0.5 rounded-full text-[11px] font-semibold bg-violet-500/20 text-violet-300 border border-violet-500/30 uppercase">
                          Trigger: {selected.trigger_type.replace(/_/g, " ")}
                        </span>
                        <span className="px-2.5 py-0.5 rounded-full text-[11px] font-mono bg-gray-800 text-gray-300">
                          Confidence: {Math.round((selected.confidence_score || 0.85) * 100)}% ·{" "}
                          {selected.model_version}
                        </span>
                      </div>
                      <h2 className="text-xl font-bold text-white mt-2">{selected.title}</h2>
                    </div>
                    <div className="flex flex-wrap items-center gap-2">
                      <button
                        onClick={() => handleStreamSSE(selected.id)}
                        disabled={streaming}
                        className="inline-flex items-center gap-1.5 px-3.5 py-2 rounded-xl bg-indigo-600/20 hover:bg-indigo-600/30 border border-indigo-500/40 text-indigo-300 text-xs font-semibold transition"
                      >
                        <Radio className={`w-3.5 h-3.5 ${streaming ? "animate-pulse" : ""}`} />
                        {streaming ? "Streaming SSE..." : "Stream SSE Transcript"}
                      </button>
                      {selected.decision_id && (
                        <Link
                          href={`/decisions?id=${selected.decision_id}`}
                          className="px-4 py-2 rounded-xl bg-emerald-600 hover:bg-emerald-500 text-white text-xs font-semibold"
                        >
                          Go to Approval Gate →
                        </Link>
                      )}
                    </div>
                  </div>

                  <p className="text-xs text-gray-300 leading-relaxed">
                    <strong>Why This Meeting Was Convened:</strong>{" "}
                    {selected.trigger_explanation}
                  </p>

                  {/* Agenda */}
                  <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-3 pt-2">
                    {(selected.agenda || []).map((item: any) => (
                      <div
                        key={item.item_number}
                        className="p-3 rounded-xl bg-[#111827] border border-gray-800 text-xs"
                      >
                        <div className="font-bold text-indigo-300">
                          Agenda #{item.item_number}: {item.topic}
                        </div>
                        <div className="text-gray-400 text-[11px] mt-1">{item.description}</div>
                      </div>
                    ))}
                  </div>
                </div>

                {/* Participants & Initial vs Revised Positions */}
                <div className="p-6 rounded-2xl bg-[#0B0F19] border border-gray-800 space-y-4">
                  <h3 className="text-sm font-bold text-white flex items-center gap-2">
                    <Users className="w-4 h-4 text-indigo-400" />
                    Executive Participants: Initial vs. Revised Positions
                  </h3>
                  <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                    {(selected.participants || []).map((p: any) => (
                      <div
                        key={p.id}
                        className="p-4 rounded-xl bg-[#111827] border border-gray-800 space-y-2 text-xs"
                      >
                        <div className="flex items-center justify-between">
                          <span className="font-bold text-white">{p.display_name}</span>
                          <span className="px-2 py-0.5 rounded bg-indigo-950 text-indigo-300 text-[10px] uppercase">
                            {p.agent_role}
                          </span>
                        </div>
                        <div className="text-[11px] text-gray-400">{p.selection_reason}</div>
                        <div className="p-2.5 rounded-lg bg-[#0B0F19] border border-gray-800">
                          <div className="text-[10px] uppercase text-gray-400 font-semibold">
                            Round 1 Initial Position:
                          </div>
                          <div className="text-gray-300 mt-0.5">
                            {p.initial_position?.summary}
                          </div>
                        </div>
                        {p.revised_position?.summary && (
                          <div className="p-2.5 rounded-lg bg-emerald-950/30 border border-emerald-800/50">
                            <div className="text-[10px] uppercase text-emerald-400 font-semibold">
                              Round 3 Revised Position:
                            </div>
                            <div className="text-gray-200 mt-0.5">
                              {p.revised_position.summary}
                            </div>
                          </div>
                        )}
                      </div>
                    ))}
                  </div>
                </div>

                {/* Persisted Chronological Event Timeline (Positions, Objections, Revisions) */}
                <div className="p-6 rounded-2xl bg-[#0B0F19] border border-gray-800 space-y-4">
                  <div className="flex items-center justify-between">
                    <h3 className="text-sm font-bold text-white">
                      Persisted Meeting Transcript & Event Timeline ({displayedEvents.length} Events)
                    </h3>
                    {streamedEvents !== null && (
                      <span className="text-[11px] text-indigo-300 font-mono">
                        {streaming ? "SSE Streaming..." : "SSE Stream Replay Complete"}
                      </span>
                    )}
                  </div>
                  <div className="space-y-3">
                    {displayedEvents.map((ev: any) => {
                      const isObjection = ev.event_type === "objection_raised";
                      const isRevision = ev.event_type === "proposal_revision";
                      const isSynth = ev.event_type === "synthesis_recommendation";
                      return (
                        <div
                          key={ev.id}
                          className={`p-4 rounded-xl border text-xs ${
                            isObjection
                              ? "bg-amber-950/20 border-amber-700/50"
                              : isRevision
                              ? "bg-indigo-950/25 border-indigo-700/50"
                              : isSynth
                              ? "bg-emerald-950/25 border-emerald-700/50"
                              : "bg-[#111827] border-gray-800"
                          }`}
                        >
                          <div className="flex items-center justify-between mb-1.5">
                            <div className="flex items-center gap-2">
                              <span className="px-2 py-0.5 rounded bg-gray-800 text-gray-200 font-mono text-[10px] uppercase">
                                Round {ev.round_number} · #{ev.sequence_number}
                              </span>
                              <span className="font-bold text-white uppercase">
                                {ev.speaker_role}
                                {ev.target_role ? ` → ${ev.target_role}` : ""}
                              </span>
                              <span className="text-[11px] text-indigo-300">
                                ({ev.event_type.replace(/_/g, " ")})
                              </span>
                            </div>
                          </div>
                          <p className="text-gray-200 leading-relaxed">{ev.summary}</p>
                          {ev.citations?.length > 0 && (
                            <div className="mt-2 pt-2 border-t border-gray-800/80 text-[11px] text-indigo-300">
                              Sources:{" "}
                              {ev.citations
                                .map((c: any) => `${c.filename} (p.${c.page_number})`)
                                .join(", ")}
                            </div>
                          )}
                        </div>
                      );
                    })}
                  </div>
                </div>

                {/* Consensus, Unresolved Dissent & Final Recommendation */}
                <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
                  <div className="p-6 rounded-2xl bg-[#0B0F19] border border-emerald-500/30 space-y-3">
                    <h3 className="text-sm font-bold text-emerald-400 flex items-center gap-2">
                      <CheckCircle2 className="w-4 h-4" />
                      Executive Consensus Reached
                    </h3>
                    <ul className="space-y-2 text-xs text-gray-200">
                      {(selected.consensus_summary || []).map((c: string, i: number) => (
                        <li key={i} className="p-2.5 rounded-lg bg-[#111827]">
                          • {c}
                        </li>
                      ))}
                    </ul>
                  </div>

                  <div className="p-6 rounded-2xl bg-[#0B0F19] border border-amber-500/30 space-y-3">
                    <h3 className="text-sm font-bold text-amber-400 flex items-center gap-2">
                      <AlertTriangle className="w-4 h-4" />
                      Recorded Unresolved Dissent (No Forced Consensus)
                    </h3>
                    <div className="space-y-2 text-xs text-gray-200">
                      {(selected.unresolved_dissent || []).map((d: any, i: number) => (
                        <div key={i} className="p-2.5 rounded-lg bg-[#111827]">
                          <strong className="uppercase text-amber-300">{d.agent_role}:</strong>{" "}
                          {d.dissent_statement}
                        </div>
                      ))}
                    </div>
                  </div>
                </div>
              </div>
            )}
          </div>
        )}
      </div>
    </AppShell>
  );
}

export default function MeetingsPage() {
  return (
    <Suspense
      fallback={
        <AppShell>
          <div className="p-12 text-center text-gray-400 text-sm">Loading Meeting Room...</div>
        </AppShell>
      }
    >
      <MeetingsContent />
    </Suspense>
  );
}
