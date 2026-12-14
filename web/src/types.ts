export type SkillStatus = "active" | "paused" | "mastered";

export interface Milestone {
  id: number;
  skill_id: number;
  title: string;
  phase: string;
  description: string;
  estimated_hours: number;
  sort_order: number;
  completed: boolean;
  completed_at: string | null;
  created_at: string;
}

export interface Skill {
  id: number;
  name: string;
  category: string;
  current_level: number;
  target_level: number;
  target_date: string | null;
  status: SkillStatus;
  notes: string;
  created_at: string;
  updated_at: string;
  milestones: Milestone[];
  completed_milestones: number;
  total_milestones: number;
  completion_pct: number;
  total_practice_minutes: number;
  session_count: number;
  avg_confidence: number | null;
  last_practiced_at: string | null;
}

export interface PracticeLog {
  id: number;
  skill_id: number;
  skill_name: string;
  milestone_id: number | null;
  duration_minutes: number;
  focus_topic: string;
  confidence: number;
  reflection: string;
  blockers: string;
  practiced_at: string;
  created_at: string;
}

export interface LearningNote {
  id: number;
  skill_id: number | null;
  skill_name: string | null;
  title: string;
  content: string;
  note_type: "insight" | "resource" | "retrospective";
  created_at: string;
}

export interface DashboardSummary {
  total_skills: number;
  active_skills: number;
  mastered_skills: number;
  total_practice_minutes: number;
  weekly_practice_minutes: number;
  current_streak_days: number;
  completed_milestones: number;
  total_milestones: number;
  skills: Skill[];
  recent_logs: PracticeLog[];
  recent_notes: LearningNote[];
}

export interface HealthStatus {
  status: string;
  provider: "ollama" | "lmstudio" | "litert";
  model_name: string;
  openai_base_url: string;
  litert_model_path: string;
  model_ready: boolean;
  model_detail: string;
  conversation_id: string | null;
}

export interface RuntimeModelSettings {
  provider: "ollama" | "lmstudio" | "litert";
  model_name: string;
  openai_base_url: string;
  litert_model_path: string;
}

export interface ChatMessage {
  id: string;
  role: "user" | "assistant" | "system";
  content: string;
  createdAt: string;
}

export type ThemePreference = "system" | "light" | "dark";
