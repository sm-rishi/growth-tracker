import { useState, type FormEvent } from "react";
import { Plus, Sparkles } from "lucide-react";
import type { Skill } from "../types";
import { NativeDialog } from "./NativeDialog";

interface SkillDetailDialogProps {
  skill: Skill | null;
  onClose: () => void;
  onToggleMilestone: (milestoneId: number, completed: boolean) => Promise<void>;
  onAddMilestone: (
    skillId: number,
    milestone: { title: string; phase: string; estimated_hours: number }
  ) => Promise<void>;
  onUpdateLevel: (skillId: number, level: number) => Promise<void>;
  onAskMentor: (skillName: string) => void;
}

export function SkillDetailDialog({
  skill,
  onClose,
  onToggleMilestone,
  onAddMilestone,
  onUpdateLevel,
  onAskMentor,
}: SkillDetailDialogProps) {
  const [title, setTitle] = useState("");
  const [phase, setPhase] = useState("Guided Practice");
  const [hours, setHours] = useState("3");
  const [adding, setAdding] = useState(false);

  const handleAddMilestone = async (e: FormEvent) => {
    e.preventDefault();
    if (!skill || !title.trim()) return;
    setAdding(true);
    try {
      await onAddMilestone(skill.id, {
        title: title.trim(),
        phase,
        estimated_hours: Math.max(0.5, Number(hours) || 2),
      });
      setTitle("");
    } finally {
      setAdding(false);
    }
  };

  return (
    <NativeDialog
      open={Boolean(skill)}
      onClose={onClose}
      titleId="skill-detail-title"
      title={skill ? skill.name : "Skill Roadmap"}
    >
      {skill && (
        <div className="form-stack">
          <div style={{ display: "flex", flexWrap: "wrap", gap: "0.75rem", alignItems: "center", justifyContent: "space-between" }}>
            <div style={{ display: "flex", gap: "0.5rem", flexWrap: "wrap" }}>
              <span className="badge">{skill.category}</span>
              <span className="badge">
                {skill.completed_milestones}/{skill.total_milestones} milestones ({skill.completion_pct}%)
              </span>
              <span className="badge">
                {(skill.total_practice_minutes / 60).toFixed(1)}h logged
              </span>
            </div>
            <button
              type="button"
              className="btn btn-sm"
              onClick={() => {
                onClose();
                onAskMentor(skill.name);
              }}
            >
              <Sparkles size={14} aria-hidden="true" />
              Refine with AI Mentor
            </button>
          </div>

          {skill.notes && <p className="section-subtitle">{skill.notes}</p>}

          <div className="field">
            <label htmlFor="detail-level-select">Current proficiency level</label>
            <select
              id="detail-level-select"
              value={String(skill.current_level)}
              onChange={(e) => onUpdateLevel(skill.id, Number(e.target.value))}
            >
              <option value="1">1 — Novice</option>
              <option value="2">2 — Beginner</option>
              <option value="3">3 — Practitioner</option>
              <option value="4">4 — Advanced</option>
              <option value="5">5 — Master</option>
            </select>
          </div>

          <div>
            <h2 className="section-title" style={{ fontSize: "0.98rem", marginBlockEnd: "0.6rem" }}>
              Learning Roadmap Milestones
            </h2>
            <ul className="milestone-preview">
              {skill.milestones.map((m) => (
                <li
                  key={m.id}
                  className="log-item"
                  style={{ flexDirection: "row", alignItems: "flex-start", gap: "0.65rem" }}
                >
                  <input
                    id={`detail-ms-${m.id}`}
                    type="checkbox"
                    checked={m.completed}
                    onChange={(e) => onToggleMilestone(m.id, e.target.checked)}
                    style={{ inlineSize: "1.2rem", blockSize: "1.2rem", marginBlockStart: "0.15rem" }}
                  />
                  <div style={{ flex: 1 }}>
                    <label
                      htmlFor={`detail-ms-${m.id}`}
                      className={m.completed ? "milestone-done" : undefined}
                      style={{ fontWeight: 600 }}
                    >
                      {m.title}
                    </label>
                    <div className="field-hint">
                      {m.phase} · ~{m.estimated_hours}h
                    </div>
                    {m.description && (
                      <p style={{ margin: "0.25rem 0 0", fontSize: "0.84rem" }}>
                        {m.description}
                      </p>
                    )}
                  </div>
                </li>
              ))}
            </ul>
          </div>

          <form className="form-stack" onSubmit={handleAddMilestone}>
            <h2 className="section-title" style={{ fontSize: "0.95rem" }}>
              Add Milestone
            </h2>
            <div className="field">
              <label htmlFor="add-ms-title">Milestone title</label>
              <input
                id="add-ms-title"
                type="text"
                value={title}
                onChange={(e) => setTitle(e.target.value)}
                required
              />
            </div>
            <div className="form-grid-2">
              <div className="field">
                <label htmlFor="add-ms-phase">Phase</label>
                <select
                  id="add-ms-phase"
                  value={phase}
                  onChange={(e) => setPhase(e.target.value)}
                >
                  <option value="Foundations">Foundations</option>
                  <option value="Guided Practice">Guided Practice</option>
                  <option value="Real-World Project">Real-World Project</option>
                  <option value="Mastery">Mastery</option>
                </select>
              </div>
              <div className="field">
                <label htmlFor="add-ms-hours">Estimated hours</label>
                <input
                  id="add-ms-hours"
                  type="text"
                  inputMode="decimal"
                  value={hours}
                  onChange={(e) => setHours(e.target.value)}
                />
              </div>
            </div>
            <button type="submit" className="btn btn-primary" disabled={adding || !title.trim()}>
              <Plus size={16} aria-hidden="true" />
              {adding ? "Adding..." : "Add Milestone"}
            </button>
          </form>
        </div>
      )}
    </NativeDialog>
  );
}
