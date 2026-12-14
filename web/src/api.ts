import type {
  DashboardSummary,
  HealthStatus,
  Milestone,
  PracticeLog,
  RuntimeModelSettings,
  Skill,
} from "./types";

const DEMO_STORAGE_KEY = "growth_mentor_demo_dashboard_v1";

function createInitialDemoSummary(): DashboardSummary {
  const today = new Date();
  const isoDay = (offsetDays: number) => {
    const d = new Date(today);
    d.setDate(d.getDate() + offsetDays);
    return d.toISOString().slice(0, 10);
  };
  const nowIso = today.toISOString();

  const skills: Skill[] = [
    {
      id: 1,
      name: "TypeScript & React Architecture",
      category: "Technical",
      current_level: 3,
      target_level: 5,
      target_date: isoDay(45),
      status: "active",
      notes: "Type-safe state machines, accessible UI primitives, and render profiling.",
      created_at: nowIso,
      updated_at: nowIso,
      completed_milestones: 2,
      total_milestones: 4,
      completion_pct: 50,
      total_practice_minutes: 95,
      session_count: 2,
      avg_confidence: 4.0,
      last_practiced_at: isoDay(-1),
      milestones: [
        {
          id: 101,
          skill_id: 1,
          title: "Discriminated unions & generic type inference",
          phase: "Foundations",
          description: "Model finite state transitions cleanly without optional-field soup.",
          estimated_hours: 3,
          sort_order: 0,
          completed: true,
          completed_at: nowIso,
          created_at: nowIso,
        },
        {
          id: 102,
          skill_id: 1,
          title: "Accessible dialog, form, and keyboard navigation patterns",
          phase: "Guided Practice",
          description: "Build native modal and form flows with proper focus and ARIA feedback.",
          estimated_hours: 4,
          sort_order: 1,
          completed: true,
          completed_at: nowIso,
          created_at: nowIso,
        },
        {
          id: 103,
          skill_id: 1,
          title: "Ship a local-first dashboard with streaming updates",
          phase: "Real-World Project",
          description: "Build and profile an interactive dashboard with zero layout shift.",
          estimated_hours: 6,
          sort_order: 2,
          completed: false,
          completed_at: null,
          created_at: nowIso,
        },
        {
          id: 104,
          skill_id: 1,
          title: "Conduct a bundle & render flamegraph audit",
          phase: "Mastery",
          description: "Eliminate unnecessary re-renders and document architectural guidelines.",
          estimated_hours: 3,
          sort_order: 3,
          completed: false,
          completed_at: null,
          created_at: nowIso,
        },
      ],
    },
    {
      id: 2,
      name: "Local AI Agent Engineering",
      category: "Technical",
      current_level: 2,
      target_level: 4,
      target_date: isoDay(60),
      status: "active",
      notes: "Master tool calling, memory persistence, and evaluation on local Gemma/Llama models.",
      created_at: nowIso,
      updated_at: nowIso,
      completed_milestones: 1,
      total_milestones: 3,
      completion_pct: 33,
      total_practice_minutes: 50,
      session_count: 1,
      avg_confidence: 3.0,
      last_practiced_at: isoDay(0),
      milestones: [
        {
          id: 201,
          skill_id: 2,
          title: "Design deterministic tool schemas and docstrings",
          phase: "Foundations",
          description: "Create concise tool interfaces suitable for 7B–26B local models.",
          estimated_hours: 2.5,
          sort_order: 0,
          completed: true,
          completed_at: nowIso,
          created_at: nowIso,
        },
        {
          id: 202,
          skill_id: 2,
          title: "Implement stateful conversation persistence & hooks",
          phase: "Guided Practice",
          description: "Persist trajectories and add recovery hooks for malformed tool calls.",
          estimated_hours: 4,
          sort_order: 1,
          completed: false,
          completed_at: null,
          created_at: nowIso,
        },
        {
          id: 203,
          skill_id: 2,
          title: "Benchmark prompt latency and context compaction",
          phase: "Real-World Project",
          description: "Tune compaction thresholds to stay inside local KV-cache budgets.",
          estimated_hours: 5,
          sort_order: 2,
          completed: false,
          completed_at: null,
          created_at: nowIso,
        },
      ],
    },
  ];

  const recentLogs: PracticeLog[] = [
    {
      id: 1,
      skill_id: 2,
      skill_name: "Local AI Agent Engineering",
      milestone_id: 201,
      duration_minutes: 50,
      focus_topic: "Tool docstring clarity for local models",
      confidence: 3,
      reflection: "Smaller models follow schemas much better with explicit JSON payloads.",
      blockers: "Need to benchmark context compaction over 15+ turns.",
      practiced_at: isoDay(0),
      created_at: nowIso,
    },
    {
      id: 2,
      skill_id: 1,
      skill_name: "TypeScript & React Architecture",
      milestone_id: 102,
      duration_minutes: 45,
      focus_topic: "Native HTML dialog & focus management",
      confidence: 4,
      reflection: "Using native <dialog> eliminated fragile custom focus-trap code.",
      blockers: "",
      practiced_at: isoDay(-1),
      created_at: nowIso,
    },
  ];

  return recomputeSummary({
    total_skills: skills.length,
    active_skills: 2,
    mastered_skills: 0,
    total_practice_minutes: 145,
    weekly_practice_minutes: 145,
    current_streak_days: 2,
    completed_milestones: 3,
    total_milestones: 7,
    skills,
    recent_logs: recentLogs,
    recent_notes: [
      {
        id: 1,
        skill_id: 2,
        skill_name: "Local AI Agent Engineering",
        title: "Local model context discipline",
        content:
          "Keep tool return payloads concise and structured JSON so local models focus reasoning tokens on synthesis.",
        note_type: "insight",
        created_at: nowIso,
      },
    ],
  });
}

function recomputeSummary(summary: DashboardSummary): DashboardSummary {
  const skills = summary.skills.map((skill) => {
    const total = skill.milestones.length;
    const completed = skill.milestones.filter((m) => m.completed).length;
    const logs = summary.recent_logs.filter((l) => l.skill_id === skill.id);
    const mins = logs.reduce((acc, l) => acc + l.duration_minutes, 0);
    const avgConf =
      logs.length > 0
        ? Math.round((logs.reduce((acc, l) => acc + l.confidence, 0) / logs.length) * 10) / 10
        : skill.avg_confidence;
    return {
      ...skill,
      completed_milestones: completed,
      total_milestones: total,
      completion_pct: total ? Math.round((completed / total) * 100) : 0,
      total_practice_minutes: Math.max(skill.total_practice_minutes, mins),
      session_count: Math.max(skill.session_count, logs.length),
      avg_confidence: avgConf,
    };
  });

  const totalMinutes = summary.recent_logs.reduce((acc, l) => acc + l.duration_minutes, 0);
  return {
    ...summary,
    skills,
    total_skills: skills.length,
    active_skills: skills.filter((s) => s.status === "active").length,
    mastered_skills: skills.filter((s) => s.status === "mastered").length,
    total_practice_minutes: totalMinutes,
    weekly_practice_minutes: totalMinutes,
    completed_milestones: skills.reduce((acc, s) => acc + s.completed_milestones, 0),
    total_milestones: skills.reduce((acc, s) => acc + s.total_milestones, 0),
  };
}

function loadDemoSummary(): DashboardSummary {
  try {
    const raw = localStorage.getItem(DEMO_STORAGE_KEY);
    if (raw) {
      return recomputeSummary(JSON.parse(raw) as DashboardSummary);
    }
  } catch {
    // ignore storage failures
  }
  const initial = createInitialDemoSummary();
  saveDemoSummary(initial);
  return initial;
}

function saveDemoSummary(summary: DashboardSummary): void {
  try {
    localStorage.setItem(DEMO_STORAGE_KEY, JSON.stringify(summary));
  } catch {
    // ignore storage failures
  }
}

async function requestJson<T>(url: string, init?: RequestInit): Promise<T> {
  const response = await fetch(url, {
    ...init,
    headers: {
      "Content-Type": "application/json",
      ...(init?.headers ?? {}),
    },
  });
  if (!response.ok) {
    let detail = response.statusText;
    try {
      const parsed = (await response.json()) as { detail?: string };
      if (parsed.detail) detail = parsed.detail;
    } catch {
      // ignore parse failure
    }
    throw new Error(detail || `HTTP ${response.status}`);
  }
  return (await response.json()) as T;
}

export interface ApiResult<T> {
  data: T;
  offline: boolean;
}

export async function fetchHealth(): Promise<{ health: HealthStatus | null; apiOnline: boolean }> {
  try {
    const health = await requestJson<HealthStatus>("/api/health");
    return { health, apiOnline: true };
  } catch {
    return { health: null, apiOnline: false };
  }
}

export async function fetchDashboard(): Promise<ApiResult<DashboardSummary>> {
  try {
    const data = await requestJson<DashboardSummary>("/api/dashboard");
    return { data, offline: false };
  } catch {
    return { data: loadDemoSummary(), offline: true };
  }
}

export interface CreateSkillPayload {
  name: string;
  category: string;
  current_level: number;
  target_level: number;
  target_date?: string | null;
  notes?: string;
  milestones: Array<{
    title: string;
    phase: string;
    description?: string;
    estimated_hours: number;
  }>;
}

export async function createSkill(
  payload: CreateSkillPayload,
  offline: boolean
): Promise<Skill> {
  if (!offline) {
    return requestJson<Skill>("/api/skills", {
      method: "POST",
      body: JSON.stringify(payload),
    });
  }
  const demo = loadDemoSummary();
  const nextId = Date.now();
  const nowIso = new Date().toISOString();
  const milestones: Milestone[] = payload.milestones.map((m, idx) => ({
    id: nextId + idx + 1,
    skill_id: nextId,
    title: m.title,
    phase: m.phase,
    description: m.description ?? "",
    estimated_hours: m.estimated_hours,
    sort_order: idx,
    completed: false,
    completed_at: null,
    created_at: nowIso,
  }));
  const skill: Skill = {
    id: nextId,
    name: payload.name,
    category: payload.category,
    current_level: payload.current_level,
    target_level: payload.target_level,
    target_date: payload.target_date ?? null,
    status: payload.current_level >= payload.target_level ? "mastered" : "active",
    notes: payload.notes ?? "",
    created_at: nowIso,
    updated_at: nowIso,
    milestones,
    completed_milestones: 0,
    total_milestones: milestones.length,
    completion_pct: 0,
    total_practice_minutes: 0,
    session_count: 0,
    avg_confidence: null,
    last_practiced_at: null,
  };
  saveDemoSummary(recomputeSummary({ ...demo, skills: [skill, ...demo.skills] }));
  return skill;
}

export async function addMilestone(
  skillId: number,
  milestone: { title: string; phase: string; description?: string; estimated_hours: number },
  offline: boolean
): Promise<void> {
  if (!offline) {
    await requestJson(`/api/skills/${skillId}/milestones`, {
      method: "POST",
      body: JSON.stringify(milestone),
    });
    return;
  }
  const demo = loadDemoSummary();
  const nowIso = new Date().toISOString();
  const updatedSkills = demo.skills.map((skill) => {
    if (skill.id !== skillId) return skill;
    const item: Milestone = {
      id: Date.now(),
      skill_id: skillId,
      title: milestone.title,
      phase: milestone.phase,
      description: milestone.description ?? "",
      estimated_hours: milestone.estimated_hours,
      sort_order: skill.milestones.length,
      completed: false,
      completed_at: null,
      created_at: nowIso,
    };
    return { ...skill, milestones: [...skill.milestones, item] };
  });
  saveDemoSummary(recomputeSummary({ ...demo, skills: updatedSkills }));
}

export async function toggleMilestone(
  milestoneId: number,
  completed: boolean,
  offline: boolean
): Promise<void> {
  if (!offline) {
    await requestJson(`/api/milestones/${milestoneId}`, {
      method: "PATCH",
      body: JSON.stringify({ completed }),
    });
    return;
  }
  const demo = loadDemoSummary();
  const nowIso = new Date().toISOString();
  const updatedSkills = demo.skills.map((skill) => ({
    ...skill,
    milestones: skill.milestones.map((m) =>
      m.id === milestoneId
        ? { ...m, completed, completed_at: completed ? nowIso : null }
        : m
    ),
  }));
  saveDemoSummary(recomputeSummary({ ...demo, skills: updatedSkills }));
}

export async function updateSkillLevel(
  skillId: number,
  currentLevel: number,
  offline: boolean
): Promise<void> {
  if (!offline) {
    await requestJson(`/api/skills/${skillId}`, {
      method: "PATCH",
      body: JSON.stringify({ current_level: currentLevel }),
    });
    return;
  }
  const demo = loadDemoSummary();
  const updatedSkills = demo.skills.map((skill) =>
    skill.id === skillId
      ? {
          ...skill,
          current_level: currentLevel,
          status: currentLevel >= skill.target_level ? ("mastered" as const) : ("active" as const),
        }
      : skill
  );
  saveDemoSummary(recomputeSummary({ ...demo, skills: updatedSkills }));
}

export async function logPractice(
  payload: {
    skill_id: number;
    milestone_id?: number | null;
    duration_minutes: number;
    focus_topic: string;
    confidence: number;
    reflection?: string;
    blockers?: string;
  },
  offline: boolean
): Promise<void> {
  if (!offline) {
    await requestJson("/api/practice", {
      method: "POST",
      body: JSON.stringify(payload),
    });
    return;
  }
  const demo = loadDemoSummary();
  const skill = demo.skills.find((s) => s.id === payload.skill_id);
  const nowIso = new Date().toISOString();
  const newLog: PracticeLog = {
    id: Date.now(),
    skill_id: payload.skill_id,
    skill_name: skill?.name ?? "Skill",
    milestone_id: payload.milestone_id ?? null,
    duration_minutes: payload.duration_minutes,
    focus_topic: payload.focus_topic,
    confidence: payload.confidence,
    reflection: payload.reflection ?? "",
    blockers: payload.blockers ?? "",
    practiced_at: nowIso.slice(0, 10),
    created_at: nowIso,
  };
  saveDemoSummary(
    recomputeSummary({
      ...demo,
      recent_logs: [newLog, ...demo.recent_logs],
    })
  );
}

export async function saveRuntimeSettings(
  settings: RuntimeModelSettings
): Promise<RuntimeModelSettings> {
  return requestJson<RuntimeModelSettings>("/api/settings", {
    method: "PUT",
    body: JSON.stringify(settings),
  });
}

export async function streamMentorChat(
  message: string,
  options: {
    conversationId?: string | null;
    resetConversation?: boolean;
    onToken: (token: string) => void;
    onMeta?: (conversationId: string) => void;
    onError: (error: string) => void;
    onDone: () => void;
  }
): Promise<void> {
  let response: Response;
  try {
    response = await fetch("/api/chat/stream", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        message,
        conversation_id: options.conversationId ?? null,
        reset_conversation: options.resetConversation ?? false,
      }),
    });
  } catch {
    options.onError(
      "Backend API is offline. Start `python -m growth_mentor.server` to chat with the local Google Antigravity SDK mentor."
    );
    options.onDone();
    return;
  }

  if (!response.ok || !response.body) {
    options.onError(`Mentor stream failed (HTTP ${response.status}).`);
    options.onDone();
    return;
  }

  const reader = response.body.getReader();
  const decoder = new TextDecoder();
  let buffer = "";

  while (true) {
    const { done, value } = await reader.read();
    if (done) break;
    buffer += decoder.decode(value, { stream: true });

    const lines = buffer.split("\n\n");
    buffer = lines.pop() ?? "";

    for (const chunk of lines) {
      const dataLine = chunk
        .split("\n")
        .find((line) => line.startsWith("data: "));
      if (!dataLine) continue;
      const jsonText = dataLine.slice(6).trim();
      if (!jsonText) continue;
      try {
        const event = JSON.parse(jsonText) as {
          type: "token" | "meta" | "error" | "done";
          content?: string;
          conversation_id?: string;
          error?: string;
        };
        if (event.type === "token" && event.content) {
          options.onToken(event.content);
        } else if (event.type === "meta" && event.conversation_id && options.onMeta) {
          options.onMeta(event.conversation_id);
        } else if (event.type === "error" && event.error) {
          options.onError(event.error);
        } else if (event.type === "done") {
          options.onDone();
          return;
        }
      } catch {
        // ignore malformed chunk
      }
    }
  }
  options.onDone();
}
