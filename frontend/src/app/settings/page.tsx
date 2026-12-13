"use client";

import React, { useEffect, useState } from "react";
import AppShell from "@/components/AppShell";
import { apiFetch, getStoredStartupId } from "@/lib/api";
import { Settings, Save, Cpu } from "lucide-react";

export default function SettingsPage() {
  const [startup, setStartup] = useState<any>(null);
  const [sysConfig, setSysConfig] = useState<any>(null);
  const [budget, setBudget] = useState("");
  const [deadlineDays, setDeadlineDays] = useState("");
  const [teamSize, setTeamSize] = useState("");
  const [maxRounds, setMaxRounds] = useState("3");
  const [maxParticipants, setMaxParticipants] = useState("6");
  const [defaultProvider, setDefaultProvider] = useState("auto");
  const [openaiKey, setOpenaiKey] = useState("");
  const [geminiKey, setGeminiKey] = useState("");
  const [anthropicKey, setAnthropicKey] = useState("");
  const [banner, setBanner] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    loadSettings();
    const onStartupChanged = () => loadSettings();
    window.addEventListener("foundstack:startup-changed", onStartupChanged);
    return () => window.removeEventListener("foundstack:startup-changed", onStartupChanged);
  }, []);

  async function loadSettings() {
    setError(null);
    try {
      const startupId = getStoredStartupId();
      const cfg = await apiFetch("/system/config");
      setSysConfig(cfg);
      setMaxRounds(String(cfg.max_meeting_rounds || 3));
      setMaxParticipants(String(cfg.max_meeting_participants || 6));

      if (startupId) {
        const s = await apiFetch(`/startups/${startupId}`);
        setStartup(s);
        setBudget(String(s.budget));
        setDeadlineDays(String(s.launch_deadline_days));
        setTeamSize(String(s.team_size));
      }
    } catch (err: any) {
      setError(err.message || "Failed to load settings.");
    }
  }

  async function handleSaveStartup(e: React.FormEvent) {
    e.preventDefault();
    if (!startup) return;
    setError(null);
    setBanner(null);
    try {
      const updated = await apiFetch(`/startups/${startup.id}`, {
        method: "PATCH",
        body: JSON.stringify({
          budget: parseFloat(budget),
          launch_deadline_days: parseInt(deadlineDays, 10),
          team_size: parseInt(teamSize, 10),
        }),
      });
      setStartup(updated);
      setBanner(
        "Startup constraints updated! Organizational Memory facts and Agent prompts have been automatically refreshed."
      );
    } catch (err: any) {
      setError(err.message || "Failed to update startup constraints.");
    }
  }

  async function handleSaveRuntimeConfig(e: React.FormEvent) {
    e.preventDefault();
    setError(null);
    setBanner(null);
    try {
      const updated = await apiFetch("/system/config", {
        method: "POST",
        body: JSON.stringify({
          default_llm_provider: defaultProvider,
          max_meeting_rounds: parseInt(maxRounds, 10),
          max_meeting_participants: parseInt(maxParticipants, 10),
          openai_api_key: openaiKey || undefined,
          gemini_api_key: geminiKey || undefined,
          anthropic_api_key: anthropicKey || undefined,
        }),
      });
      setSysConfig(updated);
      setOpenaiKey("");
      setGeminiKey("");
      setAnthropicKey("");
      setBanner("System AI provider & meeting safeguard settings updated.");
    } catch (err: any) {
      setError(err.message || "Failed to update system configuration.");
    }
  }

  return (
    <AppShell>
      <div className="space-y-6 max-w-4xl">
        <div>
          <h1 className="text-2xl font-bold text-white flex items-center gap-2.5">
            <Settings className="w-6 h-6 text-indigo-400" />
            Settings, Startup Profile & System Configuration
          </h1>
          <p className="text-sm text-gray-400 mt-1">
            Modify startup constraints (reflected in future agent workflows and memory) or
            configure external LLM API keys and Executive Meeting safeguards.
          </p>
        </div>

        {banner && (
          <div className="p-4 rounded-xl bg-emerald-950/70 border border-emerald-700 text-xs text-emerald-200">
            {banner}
          </div>
        )}
        {error && (
          <div className="p-4 rounded-xl bg-red-950/70 border border-red-800 text-xs text-red-200">
            {error}
          </div>
        )}

        {/* Startup Constraint Editor */}
        {startup && (
          <form
            onSubmit={handleSaveStartup}
            className="p-6 rounded-2xl bg-[#0B0F19] border border-gray-800 space-y-4"
          >
            <h2 className="text-base font-bold text-white">
              Edit Active Startup Constraints ({startup.name})
            </h2>
            <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
              <div>
                <label className="block text-xs text-gray-400 mb-1">
                  Budget ({startup.currency})
                </label>
                <input
                  type="number"
                  value={budget}
                  onChange={(e) => setBudget(e.target.value)}
                  className="w-full bg-[#111827] border border-gray-700 rounded-xl px-3 py-2 text-sm text-white"
                />
              </div>
              <div>
                <label className="block text-xs text-gray-400 mb-1">
                  Launch Deadline (Days)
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
                  Developer Capacity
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
              className="inline-flex items-center gap-2 px-5 py-2.5 rounded-xl bg-indigo-600 hover:bg-indigo-500 text-white text-xs font-semibold"
            >
              <Save className="w-4 h-4" />
              Update Startup Constraints & Supersede Memory Facts
            </button>
          </form>
        )}

        {/* Provider & Safeguard Configuration */}
        {sysConfig && (
          <form
            onSubmit={handleSaveRuntimeConfig}
            className="p-6 rounded-2xl bg-[#0B0F19] border border-gray-800 space-y-4"
          >
            <h2 className="text-base font-bold text-white flex items-center gap-2">
              <Cpu className="w-4 h-4 text-indigo-400" />
              AI Provider & Executive Meeting Safeguards
            </h2>
            <div className="p-4 rounded-xl bg-[#111827] border border-gray-800 text-xs space-y-1.5">
              <div>
                <strong>Active Provider:</strong>{" "}
                <span className="text-indigo-300 font-mono">{sysConfig.active_provider}</span> (
                {sysConfig.active_model})
              </div>
              <div>
                <strong>Database Dialect:</strong>{" "}
                <span className="text-emerald-400 font-mono">
                  {sysConfig.database_dialect}
                </span>
              </div>
              <div className="text-gray-400">{sysConfig.notice}</div>
            </div>

            <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
              <div>
                <label className="block text-xs text-gray-400 mb-1">
                  Provider Mode
                </label>
                <select
                  value={defaultProvider}
                  onChange={(e) => setDefaultProvider(e.target.value)}
                  className="w-full bg-[#111827] border border-gray-700 rounded-xl px-3 py-2 text-sm text-white"
                >
                  <option value="auto">Auto (Configured Key or Analytical)</option>
                  <option value="gemini">Google Gemini</option>
                  <option value="openai">OpenAI</option>
                  <option value="anthropic">Anthropic Claude</option>
                  <option value="deterministic">Deterministic Analytical Engine</option>
                </select>
              </div>
              <div>
                <label className="block text-xs text-gray-400 mb-1">
                  Max Executive Meeting Rounds (1–5)
                </label>
                <input
                  type="number"
                  min={1}
                  max={5}
                  value={maxRounds}
                  onChange={(e) => setMaxRounds(e.target.value)}
                  className="w-full bg-[#111827] border border-gray-700 rounded-xl px-3 py-2 text-sm text-white"
                />
              </div>
              <div>
                <label className="block text-xs text-gray-400 mb-1">
                  Max Meeting Participants (2–7)
                </label>
                <input
                  type="number"
                  min={2}
                  max={7}
                  value={maxParticipants}
                  onChange={(e) => setMaxParticipants(e.target.value)}
                  className="w-full bg-[#111827] border border-gray-700 rounded-xl px-3 py-2 text-sm text-white"
                />
              </div>
            </div>

            <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
              <div>
                <label className="block text-xs text-gray-400 mb-1">
                  OpenAI API Key (Optional)
                </label>
                <input
                  type="password"
                  value={openaiKey}
                  onChange={(e) => setOpenaiKey(e.target.value)}
                  placeholder="sk-..."
                  className="w-full bg-[#111827] border border-gray-700 rounded-xl px-3 py-2 text-xs text-white"
                />
              </div>
              <div>
                <label className="block text-xs text-gray-400 mb-1">
                  Google Gemini API Key (Optional)
                </label>
                <input
                  type="password"
                  value={geminiKey}
                  onChange={(e) => setGeminiKey(e.target.value)}
                  placeholder="AIza..."
                  className="w-full bg-[#111827] border border-gray-700 rounded-xl px-3 py-2 text-xs text-white"
                />
              </div>
              <div>
                <label className="block text-xs text-gray-400 mb-1">
                  Anthropic API Key (Optional)
                </label>
                <input
                  type="password"
                  value={anthropicKey}
                  onChange={(e) => setAnthropicKey(e.target.value)}
                  placeholder="sk-ant-..."
                  className="w-full bg-[#111827] border border-gray-700 rounded-xl px-3 py-2 text-xs text-white"
                />
              </div>
            </div>

            <button
              type="submit"
              className="inline-flex items-center gap-2 px-5 py-2.5 rounded-xl bg-indigo-600 hover:bg-indigo-500 text-white text-xs font-semibold"
            >
              <Save className="w-4 h-4" />
              Save Runtime Provider & Safeguard Settings
            </button>
          </form>
        )}
      </div>
    </AppShell>
  );
}
