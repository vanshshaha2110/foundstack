"use client";

import React, { useState } from "react";
import { useRouter } from "next/navigation";
import AppShell from "@/components/AppShell";
import { apiFetch, setStoredStartupId } from "@/lib/api";
import { Rocket, CheckCircle2, Sparkles } from "lucide-react";

export default function OnboardingPage() {
  const router = useRouter();
  const [name, setName] = useState("");
  const [tagline, setTagline] = useState("");
  const [problemStatement, setProblemStatement] = useState("");
  const [businessIdea, setBusinessIdea] = useState("");
  const [targetUsers, setTargetUsers] = useState("");
  const [targetMarket, setTargetMarket] = useState("India B2B SaaS");
  const [currentStage, setCurrentStage] = useState("mvp_build");
  const [budget, setBudget] = useState("500000");
  const [currency, setCurrency] = useState("INR");
  const [launchDeadlineDays, setLaunchDeadlineDays] = useState("90");
  const [teamSize, setTeamSize] = useState("2");
  const [skillsText, setSkillsText] = useState(
    "Full-Stack TypeScript / Next.js\nPython / FastAPI / PostgreSQL"
  );
  const [goalsText, setGoalsText] = useState(
    "Launch MVP in 90 days within ₹5,00,000 budget\nOnboard 25 closed-beta customers by Day 68"
  );
  const [scopeText, setScopeText] = useState(
    "Multi-tenant authentication & onboarding\nCore invoice & payment ledger workflow\nCustomer analytics dashboard\nAdvanced ERP sync & BI report builder (P2 candidate)\nNative mobile app (P2 candidate)"
  );
  const [constraintsText, setConstraintsText] = useState(
    "Strict ₹5,00,000 capital ceiling\nFixed 90-day launch window\n2 developers total capacity\n21-day pre-launch UI freeze needed for marketing demos"
  );
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  function fillAdityaPreset() {
    setName("KisanFlow Ledger (Aditya Startup)");
    setTagline("Automated GST Invoicing & WhatsApp Credit Ledger for SMB Merchants");
    setProblemStatement(
      "Small Indian B2B merchants lose 10 hours/week reconciling WhatsApp orders, GST invoices, and overdue UPI payments."
    );
    setBusinessIdea(
      "Multi-tenant SaaS converting merchant order messages into GST-compliant invoices with automated credit reminders."
    );
    setTargetUsers("Small & mid-sized Indian B2B wholesalers and distributors");
    setTargetMarket("India B2B FinTech & SMB SaaS");
    setCurrentStage("mvp_build");
    setBudget("500000");
    setCurrency("INR");
    setLaunchDeadlineDays("90");
    setTeamSize("2");
  }

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    setLoading(true);
    setError(null);
    try {
      const splitLines = (s: string) =>
        s
          .split("\n")
          .map((l) => l.trim())
          .filter(Boolean);

      const created = await apiFetch("/startups", {
        method: "POST",
        body: JSON.stringify({
          name,
          tagline: tagline || undefined,
          problem_statement: problemStatement,
          business_idea: businessIdea,
          target_users: targetUsers,
          target_market: targetMarket,
          current_stage: currentStage,
          budget: parseFloat(budget),
          currency,
          launch_deadline_days: parseInt(launchDeadlineDays, 10),
          team_size: parseInt(teamSize, 10),
          available_skills: splitLines(skillsText),
          business_goals: splitLines(goalsText),
          mvp_scope: splitLines(scopeText),
          constraints_and_risks: splitLines(constraintsText),
          is_demo: false,
        }),
      });
      setStoredStartupId(created.id);
      router.push("/dashboard");
    } catch (err: any) {
      setError(err.message || "Failed to save startup profile.");
    } finally {
      setLoading(false);
    }
  }

  return (
    <AppShell>
      <div className="max-w-4xl mx-auto">
        <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 mb-6">
          <div>
            <h1 className="text-2xl font-bold text-white flex items-center gap-2.5">
              <Rocket className="w-6 h-6 text-indigo-400" />
              Startup Onboarding Wizard
            </h1>
            <p className="text-sm text-gray-400 mt-1">
              Configure your startup context, budget, deadline, team capacity, and MVP scope.
              All AI executive agents and deterministic tools use these parameters.
            </p>
          </div>
          <button
            type="button"
            onClick={fillAdityaPreset}
            className="inline-flex items-center gap-2 px-3.5 py-2 rounded-xl bg-violet-600/20 text-violet-300 border border-violet-500/30 text-xs font-semibold hover:bg-violet-600/30 transition shrink-0"
          >
            <Sparkles className="w-4 h-4" />
            Autofill Aditya Preset (₹5L / 90d / 2 Devs)
          </button>
        </div>

        {error && (
          <div className="mb-6 p-4 rounded-xl bg-red-950/70 border border-red-800 text-xs text-red-200">
            {error}
          </div>
        )}

        <form
          onSubmit={handleSubmit}
          className="bg-[#0B0F19] border border-gray-800 rounded-2xl p-6 space-y-6"
        >
          {/* Section 1: Identity */}
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
            <div>
              <label className="block text-xs font-medium text-gray-300 mb-1">
                Startup Name *
              </label>
              <input
                type="text"
                required
                value={name}
                onChange={(e) => setName(e.target.value)}
                placeholder="e.g., KisanFlow Ledger"
                className="w-full bg-[#111827] border border-gray-700 rounded-xl px-3.5 py-2.5 text-sm text-white"
              />
            </div>
            <div>
              <label className="block text-xs font-medium text-gray-300 mb-1">
                Tagline
              </label>
              <input
                type="text"
                value={tagline}
                onChange={(e) => setTagline(e.target.value)}
                placeholder="Short one-line value proposition"
                className="w-full bg-[#111827] border border-gray-700 rounded-xl px-3.5 py-2.5 text-sm text-white"
              />
            </div>
          </div>

          <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
            <div>
              <label className="block text-xs font-medium text-gray-300 mb-1">
                Problem Statement *
              </label>
              <textarea
                rows={3}
                required
                value={problemStatement}
                onChange={(e) => setProblemStatement(e.target.value)}
                placeholder="What acute customer pain point are you solving?"
                className="w-full bg-[#111827] border border-gray-700 rounded-xl px-3.5 py-2.5 text-sm text-white"
              />
            </div>
            <div>
              <label className="block text-xs font-medium text-gray-300 mb-1">
                Business Idea & Solution *
              </label>
              <textarea
                rows={3}
                required
                value={businessIdea}
                onChange={(e) => setBusinessIdea(e.target.value)}
                placeholder="How does your product solve this problem?"
                className="w-full bg-[#111827] border border-gray-700 rounded-xl px-3.5 py-2.5 text-sm text-white"
              />
            </div>
          </div>

          {/* Section 2: Market & Stage */}
          <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
            <div>
              <label className="block text-xs font-medium text-gray-300 mb-1">
                Target Users *
              </label>
              <input
                type="text"
                required
                value={targetUsers}
                onChange={(e) => setTargetUsers(e.target.value)}
                placeholder="Indian SMB wholesalers"
                className="w-full bg-[#111827] border border-gray-700 rounded-xl px-3.5 py-2.5 text-sm text-white"
              />
            </div>
            <div>
              <label className="block text-xs font-medium text-gray-300 mb-1">
                Target Market *
              </label>
              <input
                type="text"
                required
                value={targetMarket}
                onChange={(e) => setTargetMarket(e.target.value)}
                className="w-full bg-[#111827] border border-gray-700 rounded-xl px-3.5 py-2.5 text-sm text-white"
              />
            </div>
            <div>
              <label className="block text-xs font-medium text-gray-300 mb-1">
                Current Business Stage *
              </label>
              <select
                value={currentStage}
                onChange={(e) => setCurrentStage(e.target.value)}
                className="w-full bg-[#111827] border border-gray-700 rounded-xl px-3.5 py-2.5 text-sm text-white"
              >
                <option value="idea">Idea / Discovery</option>
                <option value="mvp_build">MVP Build</option>
                <option value="closed_beta">Closed Beta</option>
                <option value="early_revenue">Early Revenue</option>
              </select>
            </div>
          </div>

          {/* Section 3: Hard Constraints (Budget, Currency, Deadline, Team Size) */}
          <div className="p-4 rounded-xl bg-[#111827]/70 border border-indigo-500/20 grid grid-cols-1 sm:grid-cols-4 gap-4">
            <div>
              <label className="block text-xs font-medium text-indigo-300 mb-1">
                Available Budget *
              </label>
              <input
                type="number"
                required
                min={1000}
                value={budget}
                onChange={(e) => setBudget(e.target.value)}
                className="w-full bg-[#0B0F19] border border-gray-700 rounded-xl px-3 py-2 text-sm text-white font-semibold"
              />
            </div>
            <div>
              <label className="block text-xs font-medium text-indigo-300 mb-1">
                Currency *
              </label>
              <select
                value={currency}
                onChange={(e) => setCurrency(e.target.value)}
                className="w-full bg-[#0B0F19] border border-gray-700 rounded-xl px-3 py-2 text-sm text-white"
              >
                <option value="INR">INR (₹)</option>
                <option value="USD">USD ($)</option>
                <option value="EUR">EUR (€)</option>
              </select>
            </div>
            <div>
              <label className="block text-xs font-medium text-indigo-300 mb-1">
                Launch Deadline (Days) *
              </label>
              <input
                type="number"
                required
                min={7}
                max={730}
                value={launchDeadlineDays}
                onChange={(e) => setLaunchDeadlineDays(e.target.value)}
                className="w-full bg-[#0B0F19] border border-gray-700 rounded-xl px-3 py-2 text-sm text-white font-semibold"
              />
            </div>
            <div>
              <label className="block text-xs font-medium text-indigo-300 mb-1">
                Team Capacity (Developers) *
              </label>
              <input
                type="number"
                required
                min={1}
                max={100}
                value={teamSize}
                onChange={(e) => setTeamSize(e.target.value)}
                className="w-full bg-[#0B0F19] border border-gray-700 rounded-xl px-3 py-2 text-sm text-white font-semibold"
              />
            </div>
          </div>

          {/* Section 4: Skills, Goals, Scope, Constraints */}
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
            <div>
              <label className="block text-xs font-medium text-gray-300 mb-1">
                Available Team Skills (One per line)
              </label>
              <textarea
                rows={3}
                value={skillsText}
                onChange={(e) => setSkillsText(e.target.value)}
                className="w-full bg-[#111827] border border-gray-700 rounded-xl px-3.5 py-2 text-xs text-white"
              />
            </div>
            <div>
              <label className="block text-xs font-medium text-gray-300 mb-1">
                Business Goals (One per line)
              </label>
              <textarea
                rows={3}
                value={goalsText}
                onChange={(e) => setGoalsText(e.target.value)}
                className="w-full bg-[#111827] border border-gray-700 rounded-xl px-3.5 py-2 text-xs text-white"
              />
            </div>
          </div>

          <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
            <div>
              <label className="block text-xs font-medium text-gray-300 mb-1">
                Desired Product / MVP Scope (One item per line)
              </label>
              <textarea
                rows={4}
                value={scopeText}
                onChange={(e) => setScopeText(e.target.value)}
                className="w-full bg-[#111827] border border-gray-700 rounded-xl px-3.5 py-2 text-xs text-white"
              />
            </div>
            <div>
              <label className="block text-xs font-medium text-gray-300 mb-1">
                Known Constraints & Risks (One per line)
              </label>
              <textarea
                rows={4}
                value={constraintsText}
                onChange={(e) => setConstraintsText(e.target.value)}
                className="w-full bg-[#111827] border border-gray-700 rounded-xl px-3.5 py-2 text-xs text-white"
              />
            </div>
          </div>

          <div className="flex justify-end pt-2">
            <button
              type="submit"
              disabled={loading}
              className="inline-flex items-center gap-2 px-6 py-3 rounded-xl bg-indigo-600 hover:bg-indigo-500 text-white font-semibold text-sm shadow-lg shadow-indigo-600/25 transition disabled:opacity-50"
            >
              <CheckCircle2 className="w-4 h-4" />
              {loading ? "Saving Startup Profile..." : "Save Startup & Initialize AI Executive Team"}
            </button>
          </div>
        </form>
      </div>
    </AppShell>
  );
}
