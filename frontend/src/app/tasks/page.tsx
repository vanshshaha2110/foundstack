"use client";

import React, { useEffect, useState } from "react";
import Link from "next/link";
import AppShell from "@/components/AppShell";
import { apiFetch, getStoredStartupId } from "@/lib/api";
import { ListTodo, Search, CheckCircle2, Clock } from "lucide-react";

export default function TasksPage() {
  const [tasks, setTasks] = useState<any[]>([]);
  const [statusFilter, setStatusFilter] = useState("");
  const [ownerFilter, setOwnerFilter] = useState("");
  const [search, setSearch] = useState("");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    loadTasks();
    const onStartupChanged = () => loadTasks();
    window.addEventListener("foundstack:startup-changed", onStartupChanged);
    return () => window.removeEventListener("foundstack:startup-changed", onStartupChanged);
  }, [statusFilter, ownerFilter]);

  async function loadTasks() {
    setLoading(true);
    setError(null);
    try {
      const startupId = getStoredStartupId();
      if (!startupId) return;
      const params = new URLSearchParams({ startup_id: startupId });
      if (statusFilter) params.set("status_filter", statusFilter);
      if (ownerFilter) params.set("owner_role", ownerFilter);
      if (search.trim()) params.set("search", search.trim());
      const list = await apiFetch(`/tasks?${params.toString()}`);
      setTasks(list || []);
    } catch (err: any) {
      setError(err.message || "Failed to load tasks.");
    } finally {
      setLoading(false);
    }
  }

  async function handleUpdateTask(taskId: string, updates: any) {
    setError(null);
    try {
      await apiFetch(`/tasks/${taskId}`, {
        method: "PATCH",
        body: JSON.stringify(updates),
      });
      await loadTasks();
    } catch (err: any) {
      setError(err.message || "Failed to update task.");
    }
  }

  return (
    <AppShell>
      <div className="space-y-6">
        <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
          <div>
            <h1 className="text-2xl font-bold text-white flex items-center gap-2.5">
              <ListTodo className="w-6 h-6 text-emerald-400" />
              Tasks & Execution Board
            </h1>
            <p className="text-sm text-gray-400 mt-1">
              Persisted execution tasks generated exclusively from founder-approved decisions.
              Update statuses, edit due dates, and trace every task to its source decision.
            </p>
          </div>
          <Link
            href="/decisions"
            className="px-4 py-2 rounded-xl bg-indigo-600/20 border border-indigo-500/40 text-indigo-300 text-xs font-semibold shrink-0"
          >
            Go to Decision Center →
          </Link>
        </div>

        {/* Filter Bar */}
        <div className="p-4 rounded-2xl bg-[#0B0F19] border border-gray-800 flex flex-wrap items-center gap-3">
          <div className="relative flex-1 min-w-[200px]">
            <Search className="w-4 h-4 text-gray-400 absolute left-3 top-2.5" />
            <input
              type="text"
              value={search}
              onChange={(e) => setSearch(e.target.value)}
              onKeyDown={(e) => e.key === "Enter" && loadTasks()}
              placeholder="Search tasks by title or description..."
              className="w-full bg-[#111827] border border-gray-700 rounded-xl pl-9 pr-3 py-2 text-xs text-white"
            />
          </div>
          <select
            value={statusFilter}
            onChange={(e) => setStatusFilter(e.target.value)}
            className="bg-[#111827] border border-gray-700 rounded-xl px-3 py-2 text-xs text-white"
          >
            <option value="">All Statuses</option>
            <option value="todo">To Do</option>
            <option value="in_progress">In Progress</option>
            <option value="blocked">Blocked</option>
            <option value="completed">Completed</option>
          </select>
          <select
            value={ownerFilter}
            onChange={(e) => setOwnerFilter(e.target.value)}
            className="bg-[#111827] border border-gray-700 rounded-xl px-3 py-2 text-xs text-white"
          >
            <option value="">All Executive Owners</option>
            <option value="cto">CTO</option>
            <option value="cfo">CFO</option>
            <option value="pm">Product Manager</option>
            <option value="cmo">CMO</option>
            <option value="ceo">CEO</option>
            <option value="sales">Sales</option>
            <option value="hr">HR / Talent</option>
          </select>
          <button
            onClick={loadTasks}
            className="px-4 py-2 rounded-xl bg-indigo-600 text-white text-xs font-semibold"
          >
            Filter
          </button>
        </div>

        {error && (
          <div className="p-4 rounded-xl bg-red-950/70 border border-red-800 text-xs text-red-200">
            {error}
          </div>
        )}

        {loading ? (
          <div className="p-12 text-center text-gray-400 text-sm">Loading tasks...</div>
        ) : tasks.length === 0 ? (
          <div className="p-12 rounded-2xl bg-[#0B0F19] border border-gray-800 text-center space-y-3">
            <div className="text-base font-bold text-white">No Persisted Tasks Found</div>
            <p className="text-xs text-gray-400 max-w-md mx-auto">
              Only founder-approved decisions may create execution tasks. Approve a pending
              recommendation in the Decision Center first.
            </p>
          </div>
        ) : (
          <div className="space-y-3">
            {tasks.map((t) => (
              <div
                key={t.id}
                className="p-5 rounded-2xl bg-[#0B0F19] border border-gray-800 flex flex-col lg:flex-row lg:items-center justify-between gap-4"
              >
                <div className="space-y-1.5">
                  <div className="flex flex-wrap items-center gap-2">
                    <span className="px-2 py-0.5 rounded bg-indigo-950 text-indigo-300 font-mono text-[10px] uppercase">
                      Owner: {t.owner_role}
                    </span>
                    <span className="px-2 py-0.5 rounded bg-gray-800 text-gray-300 text-[10px] uppercase">
                      Priority: {t.priority}
                    </span>
                    {t.is_overdue && (
                      <span className="px-2 py-0.5 rounded bg-red-500/20 text-red-300 text-[10px] font-bold">
                        OVERDUE
                      </span>
                    )}
                  </div>
                  <h3 className="text-sm font-bold text-white">{t.title}</h3>
                  <p className="text-xs text-gray-400">{t.description}</p>
                  {t.decision_title && (
                    <div className="text-[11px] text-indigo-400">
                      Source Approved Decision: {t.decision_title}
                    </div>
                  )}
                </div>

                <div className="flex flex-wrap items-center gap-3 shrink-0">
                  <div>
                    <label className="block text-[10px] text-gray-400 mb-0.5">
                      Due Date
                    </label>
                    <input
                      type="date"
                      value={t.due_date}
                      onChange={(e) =>
                        handleUpdateTask(t.id, { due_date: e.target.value })
                      }
                      className="bg-[#111827] border border-gray-700 rounded-lg px-2.5 py-1.5 text-xs text-white"
                    />
                  </div>
                  <div>
                    <label className="block text-[10px] text-gray-400 mb-0.5">
                      Execution Status
                    </label>
                    <select
                      value={t.status}
                      onChange={(e) =>
                        handleUpdateTask(t.id, { status: e.target.value })
                      }
                      className="bg-[#111827] border border-gray-700 rounded-lg px-3 py-1.5 text-xs text-white font-semibold"
                    >
                      <option value="todo">To Do</option>
                      <option value="in_progress">In Progress</option>
                      <option value="blocked">Blocked</option>
                      <option value="completed">Completed</option>
                    </select>
                  </div>
                </div>
              </div>
            ))}
          </div>
        )}
      </div>
    </AppShell>
  );
}
