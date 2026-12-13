"use client";

import React, { useEffect, useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import {
  Rocket,
  Sparkles,
  ArrowRight,
  Cpu,
  Wallet,
  Layers,
  Megaphone,
  MessagesSquare,
  ShieldCheck,
  ListTodo,
  BookOpen,
  BrainCircuit,
  BarChart3,
  CheckCircle2,
  AlertTriangle,
  Users,
} from "lucide-react";
import { getStoredToken, launchAdityaDemoSession } from "@/lib/api";

export default function LandingPage() {
  const router = useRouter();
  const [hasSession, setHasSession] = useState(false);
  const [launchingDemo, setLaunchingDemo] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    setHasSession(Boolean(getStoredToken()));
  }, []);

  async function handleLaunchAdityaDemo() {
    setLaunchingDemo(true);
    setError(null);
    try {
      await launchAdityaDemoSession(false);
      router.push("/dashboard");
    } catch (err: any) {
      setError(
        err.message ||
          "Could not connect to FoundStack API. Ensure backend server is running on port 8000."
      );
    } finally {
      setLaunchingDemo(false);
    }
  }

  const mvpAgents = [
    {
      role: "CTO / Technology",
      tag: "MVP Core",
      icon: Cpu,
      color: "text-indigo-400",
      desc: "Architecture, tech stack, engineering capacity & critical-path delivery plans using Timeline Estimator.",
    },
    {
      role: "CFO / Finance",
      tag: "MVP Core",
      icon: Wallet,
      color: "text-emerald-400",
      desc: "Deterministic budget allocation, burn rate, runway, and 10% contingency reserve protection.",
    },
    {
      role: "Product Manager",
      tag: "MVP Core",
      icon: Layers,
      color: "text-violet-400",
      desc: "Customer problem validation, MoSCoW MVP scope trimming, and testable user stories.",
    },
    {
      role: "CMO / Growth",
      tag: "MVP Core",
      icon: Megaphone,
      color: "text-amber-400",
      desc: "Positioning, organic vs. paid channels, pre-launch freeze lead times, and beta partner cohorts.",
    },
  ];

  const extendedAgents = [
    {
      role: "CEO / Strategy",
      desc: "Goals, strategic priorities, competitive moat, and milestone trade-offs.",
    },
    {
      role: "Sales / Partnerships",
      desc: "Customer outreach playbooks, pilot pipeline, and early design partner conversion.",
    },
    {
      role: "HR / Talent",
      desc: "Skill-gap analysis, contractor vs. hiring trade-offs, and sprint sustainability.",
    },
  ];

  const workflowSteps = [
    {
      num: "01",
      title: "Capture & Understand",
      desc: "Founder asks; orchestrator loads startup constraints and approved organizational memory.",
    },
    {
      num: "02",
      title: "Decompose & Analyze",
      desc: "Routes simple queries to 1 specialist or splits cross-functional requests across CTO, CFO, PM & CMO with RAG and tools.",
    },
    {
      num: "03",
      title: "Compare & Detect Conflicts",
      desc: "Normalizes outputs and flags budget overruns, timeline capacity breaches, and dependency clashes.",
    },
    {
      num: "04",
      title: "Executive Meeting Engine",
      desc: "Runs bounded 3-round debate (initial positions, objections, revisions) while preserving honest dissent.",
    },
    {
      num: "05",
      title: "Decide & Founder Approval",
      desc: "Presents options, evidence, assumptions, and risks. The founder explicitly approves or rejects.",
    },
    {
      num: "06",
      title: "Execute & Remember",
      desc: "Only approved decisions create persisted tasks and enter authoritative startup memory.",
    },
  ];

  return (
    <div className="min-h-screen bg-[#070A12] text-gray-100 flex flex-col">
      {/* Header */}
      <header className="border-b border-gray-800/80 bg-[#0B0F19]/90 backdrop-blur sticky top-0 z-40">
        <div className="max-w-7xl mx-auto px-6 h-16 flex items-center justify-between">
          <div className="flex items-center gap-3">
            <div className="w-9 h-9 rounded-xl bg-indigo-600 flex items-center justify-center text-white shadow-lg shadow-indigo-600/25">
              <Rocket className="w-5 h-5" />
            </div>
            <div>
              <div className="font-bold text-white text-base tracking-tight">FoundStack</div>
              <div className="text-[11px] text-indigo-400">
                Build a Company Before You Build a Team
              </div>
            </div>
          </div>

          <div className="flex items-center gap-3">
            {hasSession ? (
              <Link
                href="/dashboard"
                className="px-4 py-2 rounded-xl bg-indigo-600 hover:bg-indigo-500 text-white text-xs font-semibold transition inline-flex items-center gap-1.5"
              >
                Open Dashboard <ArrowRight className="w-3.5 h-3.5" />
              </Link>
            ) : (
              <Link
                href="/login"
                className="px-4 py-2 rounded-xl bg-[#111827] hover:bg-gray-800 border border-gray-700 text-gray-200 text-xs font-semibold transition"
              >
                Founder Sign In
              </Link>
            )}
            <button
              onClick={handleLaunchAdityaDemo}
              disabled={launchingDemo}
              className="px-4 py-2 rounded-xl bg-violet-600 hover:bg-violet-500 text-white text-xs font-semibold shadow-lg shadow-violet-600/25 transition inline-flex items-center gap-1.5 disabled:opacity-50"
            >
              <Sparkles className="w-3.5 h-3.5" />
              {launchingDemo ? "Loading Demo..." : "Launch Aditya Demo"}
            </button>
          </div>
        </div>
      </header>

      <main className="flex-1 max-w-7xl w-full mx-auto px-6 py-12 space-y-16">
        {/* Hero */}
        <section className="grid grid-cols-1 lg:grid-cols-12 gap-8 items-center">
          <div className="lg:col-span-7 space-y-6">
            <div className="inline-flex items-center gap-2 px-3 py-1 rounded-full bg-indigo-500/15 border border-indigo-500/30 text-indigo-300 text-xs font-semibold">
              <Sparkles className="w-3.5 h-3.5" />
              Multi-Agent AI Executive Team for Solo Founders
            </div>

            <h1 className="text-4xl sm:text-5xl font-extrabold text-white tracking-tight leading-tight">
              Build a Company Before You Build a Team.
            </h1>

            <p className="text-base text-gray-300 leading-relaxed max-w-2xl">
              Separate AI chatbots do not share context, catch contradictions across budget and
              engineering timelines, or turn advice into tracked execution. FoundStack gives one
              founder a coordinated AI executive team backed by one shared startup brain,
              deterministic tools, an Executive Meeting Engine, and human approval gates.
            </p>

            {error && (
              <div className="p-3.5 rounded-xl bg-red-950/70 border border-red-800 text-xs text-red-200">
                {error}
              </div>
            )}

            <div className="flex flex-wrap gap-3">
              <button
                onClick={handleLaunchAdityaDemo}
                disabled={launchingDemo}
                className="px-6 py-3.5 rounded-xl bg-gradient-to-r from-indigo-600 to-violet-600 hover:from-indigo-500 hover:to-violet-500 text-white font-semibold text-sm shadow-xl shadow-indigo-600/25 transition inline-flex items-center gap-2 disabled:opacity-50"
              >
                <Sparkles className="w-4 h-4" />
                {launchingDemo
                  ? "Initializing Aditya's Startup..."
                  : "Launch Aditya Demo (₹5L / 90 Days / 2 Devs)"}
              </button>

              <Link
                href="/login"
                className="px-6 py-3.5 rounded-xl bg-[#0B0F19] hover:bg-[#111827] border border-gray-700 text-white font-semibold text-sm transition inline-flex items-center gap-2"
              >
                Sign In or Onboard Your Startup
                <ArrowRight className="w-4 h-4" />
              </Link>
            </div>
          </div>

          {/* Aditya Example Card */}
          <div className="lg:col-span-5 p-6 rounded-2xl bg-[#0B0F19] border border-indigo-500/30 shadow-2xl space-y-4">
            <div className="flex items-center justify-between border-b border-gray-800 pb-3">
              <span className="text-xs font-bold uppercase tracking-wider text-indigo-400">
                End-to-End Demo Scenario
              </span>
              <span className="px-2.5 py-0.5 rounded-full text-[11px] bg-amber-500/15 text-amber-300 border border-amber-500/30">
                Aditya&apos;s 90-Day Question
              </span>
            </div>

            <div className="p-3.5 rounded-xl bg-[#111827] border border-gray-800">
              <div className="text-[11px] text-gray-400">ADITYA ASKS</div>
              <div className="text-sm font-bold text-white mt-0.5">
                &ldquo;Can we launch our MVP in 90 days with ₹5 lakh?&rdquo;
              </div>
              <div className="text-[11px] text-indigo-300 mt-1">
                Context: ₹5,00,000 budget · 90-day deadline · 2 developers
              </div>
            </div>

            <div className="space-y-2 text-xs">
              <div className="p-2.5 rounded-lg bg-[#111827] border border-gray-800 flex items-start gap-2">
                <span className="font-bold text-indigo-400 w-14 shrink-0">CTO</span>
                <span className="text-gray-300">
                  Full scope takes 115 days with 2 devs; P0-trimmed scope ships in 78 days.
                </span>
              </div>
              <div className="p-2.5 rounded-lg bg-[#111827] border border-gray-800 flex items-start gap-2">
                <span className="font-bold text-emerald-400 w-14 shrink-0">CFO</span>
                <span className="text-gray-300">
                  Combined requests total ₹5,70,000 (+₹70,000 overrun); requires 10% reserve.
                </span>
              </div>
              <div className="p-2.5 rounded-lg bg-[#111827] border border-gray-800 flex items-start gap-2">
                <span className="font-bold text-violet-400 w-14 shrink-0">Product</span>
                <span className="text-gray-300">
                  Cut MVP to 3 core workflows and defer P2 features to v1.1.
                </span>
              </div>
              <div className="p-2.5 rounded-lg bg-[#111827] border border-gray-800 flex items-start gap-2">
                <span className="font-bold text-amber-400 w-14 shrink-0">CMO</span>
                <span className="text-gray-300">
                  Needs Day-65 UI freeze for demos and 25 closed-beta partners before Day 90.
                </span>
              </div>
            </div>

            <div className="pt-2 border-t border-gray-800 text-[11px] text-emerald-300 flex items-center gap-1.5">
              <CheckCircle2 className="w-4 h-4 shrink-0" />
              <span>
                Conflicts detected → 3-Round Meeting → Revised Plan → Aditya approves → 6 Tasks
                created
              </span>
            </div>
          </div>
        </section>

        {/* AI Executive Team */}
        <section className="space-y-6">
          <div>
            <h2 className="text-2xl font-bold text-white flex items-center gap-2.5">
              <Users className="w-6 h-6 text-indigo-400" />
              An AI Executive Team with One Shared Startup Brain
            </h2>
            <p className="text-sm text-gray-400 mt-1">
              Every executive reads the same verified startup constraints, role-scoped RAG
              citations, and approved organizational memory.
            </p>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4">
            {mvpAgents.map((ag) => {
              const Icon = ag.icon;
              return (
                <div
                  key={ag.role}
                  className="p-5 rounded-2xl bg-[#0B0F19] border border-gray-800 space-y-3"
                >
                  <div className="flex items-center justify-between">
                    <Icon className={`w-5 h-5 ${ag.color}`} />
                    <span className="px-2 py-0.5 rounded-full text-[10px] font-semibold bg-indigo-500/20 text-indigo-300 border border-indigo-500/30">
                      {ag.tag}
                    </span>
                  </div>
                  <div className="font-bold text-white text-sm">{ag.role}</div>
                  <p className="text-xs text-gray-400 leading-relaxed">{ag.desc}</p>
                </div>
              );
            })}
          </div>

          <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
            {extendedAgents.map((ag) => (
              <div
                key={ag.role}
                className="p-4 rounded-xl bg-[#0B0F19] border border-gray-800/80 flex items-center justify-between gap-3"
              >
                <div>
                  <div className="text-xs font-bold text-white">{ag.role}</div>
                  <div className="text-[11px] text-gray-400 mt-0.5">{ag.desc}</div>
                </div>
                <span className="px-2 py-0.5 rounded bg-gray-800 text-gray-400 text-[10px] shrink-0">
                  Extended
                </span>
              </div>
            ))}
          </div>
        </section>

        {/* 6-Phase Workflow */}
        <section className="space-y-6">
          <div>
            <h2 className="text-2xl font-bold text-white flex items-center gap-2.5">
              <MessagesSquare className="w-6 h-6 text-violet-400" />
              How a Request Becomes Executed Work
            </h2>
            <p className="text-sm text-gray-400 mt-1">
              Simple questions route fast to a single specialist; cross-functional or conflicting
              calls trigger the bounded Executive Meeting Engine.
            </p>
          </div>

          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-4">
            {workflowSteps.map((step) => (
              <div
                key={step.num}
                className="p-5 rounded-2xl bg-[#0B0F19] border border-gray-800 space-y-2"
              >
                <div className="text-xs font-mono font-bold text-indigo-400">
                  PHASE {step.num}
                </div>
                <div className="font-bold text-white text-sm">{step.title}</div>
                <p className="text-xs text-gray-400 leading-relaxed">{step.desc}</p>
              </div>
            ))}
          </div>
        </section>

        {/* Governance, Memory, Safety & Evaluation */}
        <section className="grid grid-cols-1 md:grid-cols-4 gap-4">
          <div className="p-5 rounded-2xl bg-[#0B0F19] border border-gray-800 space-y-2">
            <BookOpen className="w-5 h-5 text-indigo-400" />
            <div className="text-sm font-bold text-white">Role-Aware RAG</div>
            <p className="text-xs text-gray-400">
              General, role-specific, and startup scopes with prompt-injection sanitization and
              visible citations.
            </p>
          </div>
          <div className="p-5 rounded-2xl bg-[#0B0F19] border border-gray-800 space-y-2">
            <BrainCircuit className="w-5 h-5 text-violet-400" />
            <div className="text-sm font-bold text-white">Organizational Memory</div>
            <p className="text-xs text-gray-400">
              Only founder-approved decisions enter authoritative memory; outdated facts are
              cleanly superseded.
            </p>
          </div>
          <div className="p-5 rounded-2xl bg-[#0B0F19] border border-gray-800 space-y-2">
            <ShieldCheck className="w-5 h-5 text-emerald-400" />
            <div className="text-sm font-bold text-white">Human Approval Gate</div>
            <p className="text-xs text-gray-400">
              Server-side gates ensure only founder-approved decisions create persisted tasks and
              audit records.
            </p>
          </div>
          <div className="p-5 rounded-2xl bg-[#0B0F19] border border-gray-800 space-y-2">
            <BarChart3 className="w-5 h-5 text-amber-400" />
            <div className="text-sm font-bold text-white">60-Scenario Benchmark</div>
            <p className="text-xs text-gray-400">
              Empirical comparison of Single LLM vs. Independent Agents vs. FoundStack across 9
              evaluation metrics.
            </p>
          </div>
        </section>
      </main>
    </div>
  );
}
