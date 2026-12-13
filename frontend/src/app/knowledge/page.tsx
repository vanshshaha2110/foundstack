"use client";

import React, { useEffect, useState } from "react";
import AppShell from "@/components/AppShell";
import { apiFetch, getStoredStartupId } from "@/lib/api";
import {
  BookOpen,
  Upload,
  Search,
  Trash2,
  RefreshCw,
  ShieldAlert,
  FileText,
} from "lucide-react";

export default function KnowledgePage() {
  const [docs, setDocs] = useState<any[]>([]);
  const [selectedDoc, setSelectedDoc] = useState<any>(null);
  const [scope, setScope] = useState("startup");
  const [allowedRoles, setAllowedRoles] = useState("");
  const [file, setFile] = useState<File | null>(null);
  const [uploading, setUploading] = useState(false);

  // Retrieval tester state
  const [query, setQuery] = useState("90-day MVP engineering velocity and ₹50,000 contingency");
  const [testRole, setTestRole] = useState("cto");
  const [retrievalResult, setRetrievalResult] = useState<any>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    loadDocs();
    const onStartupChanged = () => loadDocs();
    window.addEventListener("foundstack:startup-changed", onStartupChanged);
    return () => window.removeEventListener("foundstack:startup-changed", onStartupChanged);
  }, []);

  async function loadDocs() {
    const startupId = getStoredStartupId();
    if (!startupId) return;
    setError(null);
    try {
      const list = await apiFetch(`/knowledge/documents?startup_id=${startupId}`);
      setDocs(list || []);
      if (list && list.length > 0) {
        loadDocDetail(list[0].id);
      } else {
        setSelectedDoc(null);
      }
    } catch (err: any) {
      setError(err.message || "Failed to load knowledge documents.");
    }
  }

  async function loadDocDetail(id: string) {
    try {
      const detail = await apiFetch(`/knowledge/documents/${id}`);
      setSelectedDoc(detail);
    } catch (err: any) {
      setError(err.message || "Failed to load document chunks.");
    }
  }

  async function handleUpload(e: React.FormEvent) {
    e.preventDefault();
    const startupId = getStoredStartupId();
    if (!startupId || !file) return;
    setUploading(true);
    setError(null);
    try {
      const formData = new FormData();
      formData.append("startup_id", startupId);
      formData.append("knowledge_scope", scope);
      formData.append("allowed_roles", allowedRoles);
      formData.append("file", file);
      const created = await apiFetch("/knowledge/documents", {
        method: "POST",
        body: formData,
      });
      setFile(null);
      await loadDocs();
      await loadDocDetail(created.id);
    } catch (err: any) {
      setError(err.message || "Document upload failed.");
    } finally {
      setUploading(false);
    }
  }

  async function handleDelete(id: string) {
    setError(null);
    try {
      await apiFetch(`/knowledge/documents/${id}`, { method: "DELETE" });
      setSelectedDoc(null);
      await loadDocs();
    } catch (err: any) {
      setError(err.message || "Failed to delete document.");
    }
  }

  async function handleReprocess(id: string) {
    setError(null);
    try {
      await apiFetch(`/knowledge/documents/${id}/reprocess`, { method: "POST" });
      await loadDocDetail(id);
    } catch (err: any) {
      setError(err.message || "Failed to reprocess document.");
    }
  }

  async function handleTestRetrieval(e: React.FormEvent) {
    e.preventDefault();
    const startupId = getStoredStartupId();
    if (!startupId) return;
    setError(null);
    try {
      const res = await apiFetch("/knowledge/retrieve-test", {
        method: "POST",
        body: JSON.stringify({
          startup_id: startupId,
          query,
          agent_role: testRole || undefined,
          top_k: 4,
        }),
      });
      setRetrievalResult(res);
    } catch (err: any) {
      setError(err.message || "Retrieval test failed.");
    }
  }

  return (
    <AppShell>
      <div className="space-y-6">
        <div>
          <h1 className="text-2xl font-bold text-white flex items-center gap-2.5">
            <BookOpen className="w-6 h-6 text-indigo-400" />
            Knowledge Base & Role-Scoped RAG Pipeline
          </h1>
          <p className="text-sm text-gray-400 mt-1">
            Upload startup specifications, financial charters, or market research. Documents are
            validated, sanitized against prompt injection, chunked, embedded, and retrieved with
            strict tenant and role scope isolation.
          </p>
        </div>

        {error && (
          <div className="p-4 rounded-xl bg-red-950/70 border border-red-800 text-xs text-red-200">
            {error}
          </div>
        )}

        {/* Top Row: Upload Form + Retrieval Tester */}
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
          <form
            onSubmit={handleUpload}
            className="p-6 rounded-2xl bg-[#0B0F19] border border-gray-800 space-y-4"
          >
            <h2 className="text-base font-bold text-white flex items-center gap-2">
              <Upload className="w-4 h-4 text-indigo-400" />
              Ingest New Knowledge Document (.md, .txt, .pdf, .csv, .json)
            </h2>
            <div className="grid grid-cols-2 gap-3">
              <div>
                <label className="block text-xs text-gray-400 mb-1">Knowledge Scope</label>
                <select
                  value={scope}
                  onChange={(e) => setScope(e.target.value)}
                  className="w-full bg-[#111827] border border-gray-700 rounded-xl px-3 py-2 text-xs text-white"
                >
                  <option value="startup">Startup-Specific Knowledge</option>
                  <option value="role">Role-Specific Knowledge</option>
                  <option value="general">General Startup Knowledge</option>
                </select>
              </div>
              <div>
                <label className="block text-xs text-gray-400 mb-1">
                  Allowed Roles (Optional comma-sep)
                </label>
                <input
                  type="text"
                  value={allowedRoles}
                  onChange={(e) => setAllowedRoles(e.target.value)}
                  placeholder="e.g. cto, cfo (blank = all)"
                  className="w-full bg-[#111827] border border-gray-700 rounded-xl px-3 py-2 text-xs text-white"
                />
              </div>
            </div>
            <input
              type="file"
              accept=".txt,.md,.pdf,.csv,.json,.yaml,.yml"
              onChange={(e) => setFile(e.target.files?.[0] || null)}
              className="block w-full text-xs text-gray-300 file:mr-3 file:py-2 file:px-4 file:rounded-xl file:border-0 file:text-xs file:font-semibold file:bg-indigo-600/20 file:text-indigo-300"
            />
            <button
              type="submit"
              disabled={!file || uploading}
              className="w-full py-2.5 rounded-xl bg-indigo-600 hover:bg-indigo-500 text-white text-xs font-semibold disabled:opacity-50"
            >
              {uploading ? "Extracting, Chunking & Embedding..." : "Upload & Index Document"}
            </button>
          </form>

          {/* Interactive Retrieval Tester */}
          <form
            onSubmit={handleTestRetrieval}
            className="p-6 rounded-2xl bg-[#0B0F19] border border-gray-800 space-y-4"
          >
            <h2 className="text-base font-bold text-white flex items-center gap-2">
              <Search className="w-4 h-4 text-emerald-400" />
              Role-Aware Vector Retrieval Inspector
            </h2>
            <div className="grid grid-cols-3 gap-3">
              <div className="col-span-2">
                <label className="block text-xs text-gray-400 mb-1">Semantic Query</label>
                <input
                  type="text"
                  value={query}
                  onChange={(e) => setQuery(e.target.value)}
                  className="w-full bg-[#111827] border border-gray-700 rounded-xl px-3 py-2 text-xs text-white"
                />
              </div>
              <div>
                <label className="block text-xs text-gray-400 mb-1">Agent Role</label>
                <select
                  value={testRole}
                  onChange={(e) => setTestRole(e.target.value)}
                  className="w-full bg-[#111827] border border-gray-700 rounded-xl px-3 py-2 text-xs text-white"
                >
                  <option value="cto">CTO</option>
                  <option value="cfo">CFO</option>
                  <option value="pm">Product Manager</option>
                  <option value="cmo">CMO</option>
                  <option value="ceo">CEO</option>
                  <option value="sales">Sales</option>
                  <option value="hr">HR / Talent</option>
                </select>
              </div>
            </div>
            <button
              type="submit"
              className="w-full py-2.5 rounded-xl bg-emerald-600 hover:bg-emerald-500 text-white text-xs font-semibold"
            >
              Test Scoped Vector Retrieval
            </button>

            {retrievalResult && (
              <div className="space-y-2 pt-2">
                <div className="text-[11px] text-amber-300 flex items-center gap-1.5">
                  <ShieldAlert className="w-3.5 h-3.5" />
                  <span>{retrievalResult.evidence_notice}</span>
                </div>
                {(retrievalResult.citations || []).map((c: any, i: number) => (
                  <div
                    key={i}
                    className="p-3 rounded-xl bg-[#111827] border border-gray-800 text-xs"
                  >
                    <div className="flex justify-between font-semibold text-indigo-300">
                      <span>
                        {c.filename} (Chunk #{c.chunk_index}, Page {c.page_number})
                      </span>
                      <span>Score: {c.relevance_score}</span>
                    </div>
                    <p className="text-gray-300 mt-1 line-clamp-2">{c.excerpt}</p>
                  </div>
                ))}
              </div>
            )}
          </form>
        </div>

        {/* Bottom: Indexed Documents & Chunks */}
        <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
          <div className="space-y-3">
            <h3 className="text-sm font-bold text-white">
              Indexed Documents ({docs.length})
            </h3>
            {docs.map((d) => (
              <div
                key={d.id}
                onClick={() => loadDocDetail(d.id)}
                className={`p-4 rounded-2xl border cursor-pointer transition ${
                  selectedDoc?.id === d.id
                    ? "bg-indigo-600/15 border-indigo-500/50"
                    : "bg-[#0B0F19] border-gray-800 hover:border-gray-700"
                }`}
              >
                <div className="flex items-center justify-between">
                  <span className="text-xs font-bold text-white flex items-center gap-1.5">
                    <FileText className="w-3.5 h-3.5 text-indigo-400" />
                    {d.filename}
                  </span>
                  <span className="px-2 py-0.5 rounded bg-emerald-500/20 text-emerald-300 text-[10px] uppercase">
                    {d.status}
                  </span>
                </div>
                <div className="text-[11px] text-gray-400 mt-1.5">
                  Scope: {d.knowledge_scope} · {d.chunk_count} Chunks
                </div>
              </div>
            ))}
          </div>

          {selectedDoc && (
            <div className="lg:col-span-2 p-6 rounded-2xl bg-[#0B0F19] border border-gray-800 space-y-4">
              <div className="flex items-center justify-between border-b border-gray-800 pb-3">
                <div>
                  <h3 className="text-base font-bold text-white">
                    {selectedDoc.filename}
                  </h3>
                  <div className="text-xs text-gray-400">
                    Scope: {selectedDoc.knowledge_scope} · {selectedDoc.chunk_count} Chunks
                  </div>
                </div>
                <div className="flex items-center gap-2">
                  <button
                    onClick={() => handleReprocess(selectedDoc.id)}
                    className="p-2 rounded-lg bg-gray-800 hover:bg-gray-700 text-gray-200 text-xs flex items-center gap-1"
                  >
                    <RefreshCw className="w-3.5 h-3.5" /> Reprocess
                  </button>
                  <button
                    onClick={() => handleDelete(selectedDoc.id)}
                    className="p-2 rounded-lg bg-red-950/60 hover:bg-red-900/60 text-red-300 text-xs flex items-center gap-1"
                  >
                    <Trash2 className="w-3.5 h-3.5" /> Delete
                  </button>
                </div>
              </div>

              <div className="space-y-3">
                {(selectedDoc.chunks || []).map((ch: any) => (
                  <div
                    key={ch.id}
                    className="p-3.5 rounded-xl bg-[#111827] border border-gray-800 text-xs space-y-1"
                  >
                    <div className="flex items-center justify-between text-[11px] font-mono text-indigo-400">
                      <span>
                        Chunk #{ch.chunk_index} · Page {ch.page_number}
                      </span>
                      {ch.chunk_metadata?.injection_sanitized && (
                        <span className="px-2 py-0.5 rounded bg-amber-500/20 text-amber-300 text-[10px]">
                          Prompt Injection Sanitized
                        </span>
                      )}
                    </div>
                    <p className="text-gray-200 whitespace-pre-wrap leading-relaxed">
                      {ch.content}
                    </p>
                  </div>
                ))}
              </div>
            </div>
          )}
        </div>
      </div>
    </AppShell>
  );
}
