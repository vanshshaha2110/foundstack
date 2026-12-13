"use client";

import React, { useEffect, useState } from "react";
import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import {
  LayoutDashboard,
  Users,
  MessageSquareCode,
  MessagesSquare,
  CheckCircle2,
  BookOpen,
  BrainCircuit,
  ListTodo,
  ShieldAlert,
  BarChart3,
  Settings,
  Rocket,
  LogOut,
  Menu,
  X,
  Sparkles,
  PlusCircle,
} from "lucide-react";
import {
  apiFetch,
  clearStoredSession,
  getStoredStartupId,
  getStoredToken,
  getStoredUser,
  launchAdityaDemoSession,
  setStoredStartupId,
} from "@/lib/api";

const NAV_ITEMS = [
  { href: "/dashboard", label: "Founder Dashboard", icon: LayoutDashboard },
  { href: "/workspace", label: "Workspace & Requests", icon: MessageSquareCode },
  { href: "/meetings", label: "Executive Meeting Room", icon: MessagesSquare },
  { href: "/decisions", label: "Decision Center", icon: CheckCircle2 },
  { href: "/tasks", label: "Tasks & Execution", icon: ListTodo },
  { href: "/team", label: "AI Executive Team", icon: Users },
  { href: "/knowledge", label: "Knowledge Base (RAG)", icon: BookOpen },
  { href: "/memory", label: "Organizational Memory", icon: BrainCircuit },
  { href: "/audit", label: "Audit Logs & History", icon: ShieldAlert },
  { href: "/evaluation", label: "Evaluation Benchmark", icon: BarChart3 },
  { href: "/onboarding", label: "Onboarding Wizard", icon: PlusCircle },
  { href: "/settings", label: "Settings & Config", icon: Settings },
];

export default function AppShell({ children }: { children: React.ReactNode }) {
  const pathname = usePathname();
  const router = useRouter();
  const [user, setUser] = useState<any>(null);
  const [startups, setStartups] = useState<any[]>([]);
  const [activeStartupId, setActiveStartupId] = useState<string | null>(null);
  const [sysConfig, setSysConfig] = useState<any>(null);
  const [mobileMenuOpen, setMobileMenuOpen] = useState(false);
  const [seedingDemo, setSeedingDemo] = useState(false);

  useEffect(() => {
    const token = getStoredToken();
    if (!token) {
      router.push("/login");
      return;
    }
    setUser(getStoredUser());
    loadStartupsAndConfig();
  }, [pathname]);

  async function loadStartupsAndConfig() {
    try {
      const [list, cfg] = await Promise.all([
        apiFetch("/startups"),
        apiFetch("/system/config"),
      ]);
      setStartups(list || []);
      setSysConfig(cfg);
      const savedId = getStoredStartupId();
      if (savedId && list.some((s: any) => s.id === savedId)) {
        setActiveStartupId(savedId);
      } else if (list.length > 0) {
        setStoredStartupId(list[0].id);
        setActiveStartupId(list[0].id);
        window.dispatchEvent(new CustomEvent("foundstack:startup-changed", { detail: list[0].id }));
      }
    } catch (err: any) {
      if (err?.status === 401) {
        clearStoredSession();
        router.push("/login");
      }
    }
  }

  function handleStartupChange(newId: string) {
    setStoredStartupId(newId);
    setActiveStartupId(newId);
    window.dispatchEvent(new CustomEvent("foundstack:startup-changed", { detail: newId }));
    window.location.reload();
  }

  async function handleQuickAdityaDemo() {
    setSeedingDemo(true);
    try {
      await launchAdityaDemoSession();
      window.location.href = "/dashboard";
    } finally {
      setSeedingDemo(false);
    }
  }

  async function handleLogout() {
    try {
      await apiFetch("/auth/logout", { method: "POST" });
    } catch {
      // Proceed with local logout even if token already expired
    }
    clearStoredSession();
    router.push("/login");
  }

  const activeStartup = startups.find((s) => s.id === activeStartupId);

  return (
    <div className="min-h-screen bg-[#070A12] text-gray-100 flex flex-col lg:flex-row">
      {/* Mobile Header */}
      <div className="lg:hidden flex items-center justify-between px-4 py-3 bg-[#0B0F19] border-b border-gray-800">
        <Link href="/dashboard" className="flex items-center gap-2 font-bold text-white">
          <div className="w-8 h-8 rounded-lg bg-indigo-600 flex items-center justify-center text-white font-bold">
            FS
          </div>
          <span>FoundStack</span>
        </Link>
        <button
          onClick={() => setMobileMenuOpen(!mobileMenuOpen)}
          className="p-2 rounded-lg text-gray-300 hover:bg-gray-800"
          aria-label="Toggle Menu"
        >
          {mobileMenuOpen ? <X className="w-5 h-5" /> : <Menu className="w-5 h-5" />}
        </button>
      </div>

      {/* Sidebar */}
      <aside
        className={`${
          mobileMenuOpen ? "block" : "hidden"
        } lg:flex lg:flex-col lg:w-64 bg-[#0B0F19] border-r border-gray-800/80 shrink-0`}
      >
        <div className="p-5 border-b border-gray-800/80">
          <Link href="/" className="flex items-center gap-3">
            <div className="w-9 h-9 rounded-xl bg-indigo-600 flex items-center justify-center text-white font-bold shadow-lg shadow-indigo-600/25">
              <Rocket className="w-5 h-5" />
            </div>
            <div>
              <div className="font-bold text-white tracking-tight text-base">
                FoundStack
              </div>
              <div className="text-[11px] text-indigo-400 font-medium">
                AI Executive Platform
              </div>
            </div>
          </Link>

          {/* Startup Selector */}
          <div className="mt-4">
            <label className="block text-[11px] uppercase tracking-wider text-gray-400 mb-1">
              Active Startup Workspace
            </label>
            {startups.length > 0 ? (
              <select
                value={activeStartupId || ""}
                onChange={(e) => handleStartupChange(e.target.value)}
                className="w-full bg-[#111827] border border-gray-700 rounded-lg px-2.5 py-2 text-xs text-gray-100 focus:outline-none focus:border-indigo-500"
              >
                {startups.map((s) => (
                  <option key={s.id} value={s.id}>
                    {s.name} ({s.currency} {(s.budget / 1000).toFixed(0)}k)
                  </option>
                ))}
              </select>
            ) : (
              <Link
                href="/onboarding"
                className="block text-center text-xs bg-indigo-600/20 border border-indigo-500/40 text-indigo-300 rounded-lg py-2 px-3 hover:bg-indigo-600/30"
              >
                + Create First Startup
              </Link>
            )}
            {activeStartup?.is_demo && (
              <div className="mt-1.5 inline-flex items-center gap-1 px-2 py-0.5 rounded text-[10px] font-medium bg-amber-500/15 text-amber-300 border border-amber-500/30">
                <Sparkles className="w-3 h-3" /> Demo Scenario (Aditya)
              </div>
            )}
          </div>
        </div>

        {/* Navigation Links */}
        <nav className="flex-1 px-3 py-4 space-y-1 overflow-y-auto">
          {NAV_ITEMS.map((item) => {
            const Icon = item.icon;
            const active = pathname === item.href;
            return (
              <Link
                key={item.href}
                href={item.href}
                onClick={() => setMobileMenuOpen(false)}
                className={`flex items-center gap-3 px-3 py-2.5 rounded-lg text-sm font-medium transition-colors ${
                  active
                    ? "bg-indigo-600/20 text-indigo-300 border border-indigo-500/30"
                    : "text-gray-400 hover:text-gray-100 hover:bg-gray-800/60"
                }`}
              >
                <Icon className={`w-4 h-4 ${active ? "text-indigo-400" : "text-gray-400"}`} />
                <span>{item.label}</span>
              </Link>
            );
          })}
        </nav>

        {/* System Status & Footer */}
        <div className="p-4 border-t border-gray-800/80 space-y-3 bg-[#080B14]">
          {sysConfig && (
            <div className="p-2.5 rounded-lg bg-[#111827] border border-gray-800 text-[11px] space-y-1">
              <div className="flex items-center justify-between">
                <span className="text-gray-400">AI Engine:</span>
                <span className="text-indigo-300 font-medium truncate max-w-[120px]">
                  {sysConfig.is_external_llm_configured
                    ? sysConfig.active_provider.toUpperCase()
                    : "Analytical Engine"}
                </span>
              </div>
              <div className="flex items-center justify-between">
                <span className="text-gray-400">DB Dialect:</span>
                <span className="text-emerald-400 font-medium">
                  {sysConfig.database_dialect === "postgresql" ? "PostgreSQL" : "SQLite Local"}
                </span>
              </div>
            </div>
          )}

          <button
            onClick={handleQuickAdityaDemo}
            disabled={seedingDemo}
            className="w-full flex items-center justify-center gap-1.5 px-3 py-2 rounded-lg text-xs font-medium bg-violet-600/20 text-violet-300 border border-violet-500/30 hover:bg-violet-600/30 transition"
          >
            <Sparkles className="w-3.5 h-3.5" />
            {seedingDemo ? "Loading Aditya Demo..." : "Load Aditya Demo"}
          </button>

          <div className="flex items-center justify-between pt-1">
            <div className="truncate pr-2">
              <div className="text-xs font-medium text-gray-200 truncate">
                {user?.full_name || "Founder"}
              </div>
              <div className="text-[11px] text-gray-400 truncate">
                {user?.email || ""}
              </div>
            </div>
            <button
              onClick={handleLogout}
              className="p-2 rounded-lg text-gray-400 hover:text-red-400 hover:bg-gray-800"
              title="Log out"
            >
              <LogOut className="w-4 h-4" />
            </button>
          </div>
        </div>
      </aside>

      {/* Main Content Area */}
      <main className="flex-1 min-w-0 overflow-y-auto">
        <div className="max-w-7xl mx-auto p-6 lg:p-8">{children}</div>
      </main>
    </div>
  );
}
