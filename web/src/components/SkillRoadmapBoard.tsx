import { CheckCircle2, Clock, Plus, Sparkles } from "lucide-react";
import type { Skill } from "../types";

interface SkillRoadmapBoardProps {
  skills: Skill[];
  onToggleMilestone: (milestoneId: number, completed: boolean) => void;
  onSelectSkill: (skill: Skill) => void;
  onOpenAddSkill: () => void;
  onAskMentorForPlan: (skillName: string) => void;
}

export function SkillRoadmapBoard({
  skills,
  onToggleMilestone,
  onSelectSkill,
  onOpenAddSkill,
  onAskMentorForPlan,
}: SkillRoadmapBoardProps) {
  return (
    <section className="section-card" aria-labelledby="roadmaps-heading">
      <div className="section-header">
        <div>
          <h2 id="roadmaps-heading" className="section-title">
            Skill Acquisition &amp; Learning Roadmaps
          </h2>
          <p className="section-subtitle">
            Track milestones across Foundations, Guided Practice, Real-World Projects, and Mastery.
          </p>
        </div>
        <button type="button" className="btn btn-primary" onClick={onOpenAddSkill}>
          <Plus size={16} aria-hidden="true" />
          New Skill Roadmap
        </button>
      </div>

      {skills.length === 0 ? (
        <p className="section-subtitle">
          No skills tracked yet. Create a roadmap or ask GrowthMentor to build one for you.
        </p>
      ) : (
        <div className="skills-grid">
          {skills.map((skill) => {
            const nextMilestones = skill.milestones.slice(0, 3);
            const remaining = skill.milestones.length - nextMilestones.length;
            return (
              <article key={skill.id} className="skill-card-wrap">
                <div className="skill-card-head">
                  <div>
                    <span className="badge">{skill.category}</span>
                    <h3 className="skill-title">{skill.name}</h3>
                  </div>
                  <span
                    className={`badge ${skill.status === "mastered" ? "mastered" : ""}`}
                  >
                    {skill.status === "mastered" && (
                      <CheckCircle2 size={13} aria-hidden="true" />
                    )}
                    Lv {skill.current_level}/{skill.target_level}
                  </span>
                </div>

                <div className="skill-card-body">
                  <div>
                    <div className="progress-row">
                      <span>
                        {skill.completed_milestones}/{skill.total_milestones} milestones
                      </span>
                      <span>{skill.completion_pct}%</span>
                    </div>
                    <progress
                      className="skill-progress"
                      value={skill.completion_pct}
                      max={100}
                      aria-label={`${skill.name} milestone progress`}
                    />
                  </div>

                  <ul className="milestone-preview">
                    {nextMilestones.map((m) => (
                      <li key={m.id} className="milestone-preview-item">
                        <input
                          id={`ms-${m.id}`}
                          type="checkbox"
                          checked={m.completed}
                          onChange={(e) => onToggleMilestone(m.id, e.target.checked)}
                        />
                        <label
                          htmlFor={`ms-${m.id}`}
                          className={m.completed ? "milestone-done" : undefined}
                        >
                          {m.title}
                        </label>
                      </li>
                    ))}
                    {remaining > 0 && (
                      <li className="field-hint">+{remaining} more milestone(s)</li>
                    )}
                  </ul>
                </div>

                <div className="skill-card-foot">
                  <span className="field-hint" style={{ display: "inline-flex", alignItems: "center", gap: "0.3rem" }}>
                    <Clock size={14} aria-hidden="true" />
                    {(skill.total_practice_minutes / 60).toFixed(1)}h logged
                  </span>
                  <div style={{ display: "flex", gap: "0.4rem", flexWrap: "wrap" }}>
                    <button
                      type="button"
                      className="btn btn-sm"
                      onClick={() => onAskMentorForPlan(skill.name)}
                    >
                      <Sparkles size={14} aria-hidden="true" />
                      Coach Me
                    </button>
                    <button
                      type="button"
                      className="btn btn-sm"
                      onClick={() => onSelectSkill(skill)}
                    >
                      Open Roadmap
                    </button>
                  </div>
                </div>
              </article>
            );
          })}
        </div>
      )}
    </section>
  );
}
