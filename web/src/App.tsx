import { useCallback, useEffect, useState } from "react";
import { Compass, Flame, Layers, Settings, Target, Timer } from "lucide-react";
import {
  addMilestone,
  createSkill,
  fetchDashboard,
  fetchHealth,
  logPractice,
  saveRuntimeSettings,
  streamMentorChat,
  toggleMilestone,
  updateSkillLevel,
  type CreateSkillPayload,
} from "./api";
import { AddSkillDialog } from "./components/AddSkillDialog";
import { MentorChatPanel } from "./components/MentorChatPanel";
import { PracticeLogger } from "./components/PracticeLogger";
import { SettingsDialog } from "./components/SettingsDialog";
import { SkillDetailDialog } from "./components/SkillDetailDialog";
import { SkillRoadmapBoard } from "./components/SkillRoadmapBoard";
import type {
  ChatMessage,
  DashboardSummary,
  HealthStatus,
  RuntimeModelSettings,
  Skill,
  ThemePreference,
} from "./types";

function readStoredTheme(): ThemePreference {
  try {
    const val = localStorage.getItem("color-scheme");
    if (val === "light" || val === "dark") return val;
  } catch {
    // ignore storage failures
  }
  return "system";
}

function applyThemeMeta(pref: ThemePreference) {
  const meta = document.querySelector('meta[name="color-scheme"]');
  if (meta) {
    meta.setAttribute("content", pref === "system" ? "light dark" : pref);
  }
}

export default function App() {
  const [dashboard, setDashboard] = useState<DashboardSummary | null>(null);
  const [offlineMode, setOfflineMode] = useState(false);
  const [health, setHealth] = useState<HealthStatus | null>(null);
  const [apiOnline, setApiOnline] = useState(false);

  const [selectedSkillId, setSelectedSkillId] = useState<number | null>(null);
  const [addSkillOpen, setAddSkillOpen] = useState(false);
  const [settingsOpen, setSettingsOpen] = useState(false);

  const [themePref, setThemePref] = useState<ThemePreference>(readStoredTheme);
  const [systemIsDark, setSystemIsDark] = useState<boolean>(() =>
    window.matchMedia("(prefers-color-scheme: dark)").matches
  );

  const [messages, setMessages] = useState<ChatMessage[]>([
    {
      id: "welcome",
      role: "assistant",
      content:
        "Welcome to GrowthMentor. I can design 4-phase skill roadmaps, recommend your next deliberate practice block, and analyze your blockers using your local model.",
      createdAt: new Date().toISOString(),
    },
  ]);
  const [conversationId, setConversationId] = useState<string | null>(null);
  const [streaming, setStreaming] = useState(false);

  const refresh = useCallback(async () => {
    const [dashRes, healthRes] = await Promise.all([fetchDashboard(), fetchHealth()]);
    setDashboard(dashRes.data);
    setOfflineMode(dashRes.offline);
    setHealth(healthRes.health);
    setApiOnline(healthRes.apiOnline);
    if (healthRes.health?.conversation_id) {
      setConversationId(healthRes.health.conversation_id);
    }
  }, []);

  useEffect(() => {
    void refresh();
  }, [refresh]);

  useEffect(() => {
    const mql = window.matchMedia("(prefers-color-scheme: dark)");
    const onMediaChange = (e: MediaQueryListEvent) => setSystemIsDark(e.matches);
    mql.addEventListener("change", onMediaChange);

    const onStorage = (e: StorageEvent) => {
      if (e.key === "color-scheme") {
        const next = readStoredTheme();
        setThemePref(next);
        applyThemeMeta(next);
      }
    };
    window.addEventListener("storage", onStorage);
    return () => {
      mql.removeEventListener("change", onMediaChange);
      window.removeEventListener("storage", onStorage);
    };
  }, []);

  const handleChangeTheme = (next: ThemePreference) => {
    setThemePref(next);
    applyThemeMeta(next);
    try {
      if (next === "system") {
        localStorage.removeItem("color-scheme");
      } else {
        localStorage.setItem("color-scheme", next);
      }
    } catch {
      // ignore storage errors
    }
  };

  const handleToggleMilestone = async (milestoneId: number, completed: boolean) => {
    await toggleMilestone(milestoneId, completed, offlineMode);
    await refresh();
  };

  const handleCreateSkill = async (payload: CreateSkillPayload) => {
    await createSkill(payload, offlineMode);
    await refresh();
  };

  const handleAddMilestone = async (
    skillId: number,
    milestone: { title: string; phase: string; estimated_hours: number }
  ) => {
    await addMilestone(skillId, milestone, offlineMode);
    await refresh();
  };

  const handleUpdateLevel = async (skillId: number, level: number) => {
    await updateSkillLevel(skillId, level, offlineMode);
    await refresh();
  };

  const handleLogPractice = async (payload: {
    skill_id: number;
    duration_minutes: number;
    focus_topic: string;
    confidence: number;
    reflection: string;
    blockers: string;
  }) => {
    await logPractice(payload, offlineMode);
    await refresh();
  };

  const handleSendChat = async (text: string) => {
    const userMsg: ChatMessage = {
      id: `u-${Date.now()}`,
      role: "user",
      content: text,
      createdAt: new Date().toISOString(),
    };
    const assistantId = `a-${Date.now() + 1}`;
    const assistantMsg: ChatMessage = {
      id: assistantId,
      role: "assistant",
      content: "",
      createdAt: new Date().toISOString(),
    };

    setMessages((prev) => [...prev, userMsg, assistantMsg]);
    setStreaming(true);

    await streamMentorChat(text, {
      conversationId,
      onToken: (token) => {
        setMessages((prev) =>
          prev.map((m) =>
            m.id === assistantId ? { ...m, content: m.content + token } : m
          )
        );
      },
      onMeta: (convId) => setConversationId(convId),
      onError: (err) => {
        setMessages((prev) =>
          prev.map((m) =>
            m.id === assistantId
              ? { ...m, role: "system", content: err }
              : m
          )
        );
      },
      onDone: () => {
        setStreaming(false);
        void refresh();
      },
    });
  };

  const handleResetChat = () => {
    setConversationId(null);
    setMessages([
      {
        id: `reset-${Date.now()}`,
        role: "assistant",
        content:
          "Started a fresh coaching thread. Which skill or roadmap milestone should we focus on next?",
        createdAt: new Date().toISOString(),
      },
    ]);
  };

  const handleSaveRuntime = async (next: RuntimeModelSettings) => {
    await saveRuntimeSettings(next);
    await refresh();
  };

  const selectedSkill: Skill | null =
    dashboard?.skills.find((s) => s.id === selectedSkillId) ?? null;

  const runtimeSettings: RuntimeModelSettings = {
    provider: health?.provider ?? "ollama",
    model_name: health?.model_name ?? "gemma4:26b",
    openai_base_url: health?.openai_base_url ?? "http://localhost:11434/v1",
    litert_model_path: health?.litert_model_path ?? "",
  };

  const providerLabel = health
    ? `${health.provider} (${health.model_name})`
    : "Local AI (offline)";

  return (
    <div className="app-shell">
      <header className="app-header">
        <div className="brand-group">
          <div className="brand-mark" aria-hidden="true">
            <Compass size={22} />
          </div>
          <div>
            <h1 className="brand-title">GrowthMentor</h1>
            <p className="brand-subtitle">
              Skill Acquisition, Learning Roadmaps &amp; Local AI Growth Coach
            </p>
          </div>
        </div>

        <div className="header-actions">
          <span className="status-pill" title={health?.model_detail ?? "API offline"}>
            <span
              className={`status-dot ${
                !apiOnline ? "offline" : health?.model_ready ? "ready" : ""
              }`}
              aria-hidden="true"
            />
            {!apiOnline
              ? "UI Demo Mode (Start Python API)"
              : health?.model_ready
              ? `Ready · ${health.provider}`
              : `API Online · ${health?.provider} idle`}
          </span>

          <button
            type="button"
            className="btn"
            onClick={() => setSettingsOpen(true)}
          >
            <Settings size={16} aria-hidden="true" />
            Settings
          </button>
        </div>
      </header>

      <section className="metrics-grid" aria-label="Growth metrics overview">
        <article className="metric-card">
          <span className="metric-label">
            <Layers size={14} aria-hidden="true" /> Active Skills
          </span>
          <span className="metric-value">{dashboard?.active_skills ?? 0}</span>
          <span className="metric-hint">
            {dashboard?.mastered_skills ?? 0} mastered · {dashboard?.total_skills ?? 0} total
          </span>
        </article>

        <article className="metric-card">
          <span className="metric-label">
            <Target size={14} aria-hidden="true" /> Roadmap Milestones
          </span>
          <span className="metric-value">
            {dashboard?.completed_milestones ?? 0}/{dashboard?.total_milestones ?? 0}
          </span>
          <span className="metric-hint">Completed deliverables</span>
        </article>

        <article className="metric-card">
          <span className="metric-label">
            <Timer size={14} aria-hidden="true" /> Weekly Practice
          </span>
          <span className="metric-value">
            {((dashboard?.weekly_practice_minutes ?? 0) / 60).toFixed(1)}h
          </span>
          <span className="metric-hint">
            {((dashboard?.total_practice_minutes ?? 0) / 60).toFixed(1)}h total logged
          </span>
        </article>

        <article className="metric-card">
          <span className="metric-label">
            <Flame size={14} aria-hidden="true" /> Practice Streak
          </span>
          <span className="metric-value">{dashboard?.current_streak_days ?? 0}d</span>
          <span className="metric-hint">Consecutive days</span>
        </article>
      </section>

      <main className="main-workspace">
        <SkillRoadmapBoard
          skills={dashboard?.skills ?? []}
          onToggleMilestone={(id, done) => void handleToggleMilestone(id, done)}
          onSelectSkill={(skill) => setSelectedSkillId(skill.id)}
          onOpenAddSkill={() => setAddSkillOpen(true)}
          onAskMentorForPlan={(skillName) =>
            void handleSendChat(
              `Inspect my progress on "${skillName}", check any blockers, and suggest my next high-leverage milestone or 45-minute practice drill.`
            )
          }
        />

        <PracticeLogger
          skills={dashboard?.skills ?? []}
          recentLogs={dashboard?.recent_logs ?? []}
          onLogPractice={handleLogPractice}
        />
      </main>

      <MentorChatPanel
        messages={messages}
        streaming={streaming}
        modelReady={Boolean(health?.model_ready)}
        providerLabel={providerLabel}
        onSendMessage={(text) => void handleSendChat(text)}
        onResetChat={handleResetChat}
      />

      <AddSkillDialog
        open={addSkillOpen}
        onClose={() => setAddSkillOpen(false)}
        onCreate={handleCreateSkill}
      />

      <SkillDetailDialog
        skill={selectedSkill}
        onClose={() => setSelectedSkillId(null)}
        onToggleMilestone={handleToggleMilestone}
        onAddMilestone={handleAddMilestone}
        onUpdateLevel={handleUpdateLevel}
        onAskMentor={(skillName) =>
          void handleSendChat(
            `Review my roadmap for "${skillName}" and propose any missing milestones to reach my target proficiency.`
          )
        }
      />

      <SettingsDialog
        open={settingsOpen}
        onClose={() => setSettingsOpen(false)}
        apiOnline={apiOnline}
        runtimeSettings={runtimeSettings}
        themePreference={themePref}
        systemIsDark={systemIsDark}
        onSaveRuntime={handleSaveRuntime}
        onChangeTheme={handleChangeTheme}
      />
    </div>
  );
}
