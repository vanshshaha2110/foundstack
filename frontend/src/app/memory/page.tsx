"use client";

import React, { useEffect, useState } from "react";
import AppShell from "@/components/AppShell";
import { apiFetch, getStoredStartupId } from "@/lib/api";
import { BrainCircuit, PlusCircle, CheckCircle2, History } from "lucide-react";

export default function MemoryPage() {
  const [memories, setMemories] = useState<any[]>([]);
  const [filterType, setFilterType] = useState("");
  const [title, setTitle] = useState("");
  const [content, setContent] = useState("");
  const [memType, setMemType] = useState("startup_fact");
  const [supersedesId, setSupersedesId] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    loadMemories();
    const onStartupChanged = () => loadMemories();
    window.addEventListener("foundstack:startup-changed", onStartupChanged);
    return () => window.removeEventListener("foundstack:startup-changed", onStartupChanged);
  }, [filterType]);

  async function loadMemories() {
    const startupId = getStoredStartupId();
    if (!startupId) return;
    setError(null);
    try {
      const q = filterType ? `&memory_type=${filterType}` : "";
      const list = await apiFetch(
        `/memory?startup_id=${startupId}&include_superseded=true${q}`
      );
      setMemories(list || []);
    } catch (err: any) {
      setError(err.message || "Failed to load organizational memory.");
    }
  }

  async function handleSaveFact(e: React.FormEvent) {
    e.preventDefault();
    const startupId = getStoredStartupId();
    if (!startupId) return;
    setError(null);
    try {
      await apiFetch("/memory", {
        method: "POST",
        body: JSON.stringify({
          startup_id: startupId,
          memory_type: memType,
          title,
          content,
          verification_status: "founder_provided",
          supersedes_id: supersedesId || undefined,
        }),
      });
      setTitle("");
      setContent("");
      setSupersedesId(null);
      await loadMemories();
    } catch (err: any) {
      setError(err.message || "Failed to save memory record.");
    }
  }

  return (
    <AppShell>
      <div className="space-y-6">
        <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
          <div>
            <h1 className="text-2xl font-bold text-white flex items-center gap-2.5">
              <BrainCircuit className="w-6 h-6 text-indigo-400" />
              Organizational Memory & Decision Ledger
            </h1>
            <p className="text-sm text-gray-400 mt-1">
              Persistent, startup-scoped memory. Only founder-approved decisions enter
              authoritative decision memory. Founders can inspect, correct, and supersede outdated
              facts.
            </p>
          </div>
          <select
            value={filterType}
            onChange={(e) => setFilterType(e.target.value)}
            className="bg-[#0B0F19] border border-gray-800 rounded-xl px-3.5 py-2 text-xs text-white"
          >
            <option value="">All Memory Categories</option>
            <option value="approved_decision">Approved Decisions (Authoritative)</option>
            <option value="startup_fact">Startup Facts</option>
            <option value="meeting_outcome">Meeting Outcomes</option>
            <option value="founder_preference">Founder Preferences</option>
          </select>
        </div>

        {error && (
          <div className="p-4 rounded-xl bg-red-950/70 border border-red-800 text-xs text-red-200">
            {error}
          </div>
        )}

        <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
          {/* Add or Supersede Fact Form */}
          <form
            onSubmit={handleSaveFact}
            className="p-6 rounded-2xl bg-[#0B0F19] border border-gray-800 space-y-4 h-fit"
          >
            <h2 className="text-base font-bold text-white flex items-center gap-2">
              <PlusCircle className="w-4 h-4 text-indigo-400" />
              {supersedesId ? "Supersede Outdated Fact" : "Record Startup Fact / Preference"}
            </h2>
            {supersedesId && (
              <div className="p-2.5 rounded-lg bg-amber-950/40 border border-amber-700/50 text-[11px] text-amber-300 flex items-center justify-between">
                <span>Superseding record: {supersedesId.slice(0, 8)}...</span>
                <button
                  type="button"
                  onClick={() => setSupersedesId(null)}
                  className="underline"
                >
                  Cancel
                </button>
              </div>
            )}
            <div>
              <label className="block text-xs text-gray-400 mb-1">Memory Category</label>
              <select
                value={memType}
                onChange={(e) => setMemType(e.target.value)}
                className="w-full bg-[#111827] border border-gray-700 rounded-xl px-3 py-2 text-xs text-white"
              >
                <option value="startup_fact">Startup Fact</option>
                <option value="founder_preference">Founder Preference</option>
              </select>
            </div>
            <div>
              <label className="block text-xs text-gray-400 mb-1">Fact Title *</label>
              <input
                type="text"
                required
                value={title}
                onChange={(e) => setTitle(e.target.value)}
                placeholder="e.g., Target Beta Customer Segment"
                className="w-full bg-[#111827] border border-gray-700 rounded-xl px-3 py-2 text-xs text-white"
              />
            </div>
            <div>
              <label className="block text-xs text-gray-400 mb-1">Fact Content *</label>
              <textarea
                rows={3}
                required
                value={content}
                onChange={(e) => setContent(e.target.value)}
                placeholder="Enter verified fact or preference..."
                className="w-full bg-[#111827] border border-gray-700 rounded-xl px-3 py-2 text-xs text-white"
              />
            </div>
            <button
              type="submit"
              className="w-full py-2.5 rounded-xl bg-indigo-600 hover:bg-indigo-500 text-white text-xs font-semibold"
            >
              {supersedesId ? "Save & Supersede Previous Fact" : "Save to Organizational Memory"}
            </button>
          </form>

          {/* Memories List */}
          <div className="lg:col-span-2 space-y-3">
            {memories.map((m) => {
              const isSuperseded = m.approval_status === "superseded";
              return (
                <div
                  key={m.id}
                  className={`p-5 rounded-2xl border space-y-2 ${
                    isSuperseded
                      ? "bg-[#0B0F19]/50 border-gray-800/60 opacity-60"
                      : "bg-[#0B0F19] border-gray-800"
                  }`}
                >
                  <div className="flex flex-wrap items-center justify-between gap-2">
                    <div className="flex items-center gap-2">
                      <span className="px-2.5 py-0.5 rounded-full text-[10px] font-semibold uppercase bg-indigo-500/20 text-indigo-300 border border-indigo-500/30">
                        {m.memory_type.replace("_", " ")}
                      </span>
                      <span className="px-2.5 py-0.5 rounded-full text-[10px] font-semibold uppercase bg-emerald-500/15 text-emerald-300">
                        {m.verification_status.replace("_", " ")}
                      </span>
                      {isSuperseded && (
                        <span className="px-2 py-0.5 rounded bg-amber-500/20 text-amber-300 text-[10px] uppercase">
                          Superseded
                        </span>
                      )}
                    </div>
                    {!isSuperseded && m.memory_type !== "approved_decision" && (
                      <button
                        onClick={() => {
                          setSupersedesId(m.id);
                          setTitle(m.title);
                          setContent(m.content);
                        }}
                        className="text-xs text-indigo-400 hover:underline flex items-center gap-1"
                      >
                        <History className="w-3.5 h-3.5" /> Correct / Supersede
                      </button>
                    )}
                  </div>
                  <h3 className="text-sm font-bold text-white">{m.title}</h3>
                  <p className="text-xs text-gray-300 whitespace-pre-wrap leading-relaxed">
                    {m.content}
                  </p>
                </div>
              );
            })}
          </div>
        </div>
      </div>
    </AppShell>
  );
}
