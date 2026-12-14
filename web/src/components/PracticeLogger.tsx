import { useState, type FormEvent } from "react";
import { BookOpenCheck } from "lucide-react";
import type { PracticeLog, Skill } from "../types";

interface PracticeLoggerProps {
  skills: Skill[];
  recentLogs: PracticeLog[];
  onLogPractice: (payload: {
    skill_id: number;
    duration_minutes: number;
    focus_topic: string;
    confidence: number;
    reflection: string;
    blockers: string;
  }) => Promise<void>;
}

export function PracticeLogger({
  skills,
  recentLogs,
  onLogPractice,
}: PracticeLoggerProps) {
  const [skillId, setSkillId] = useState<string>(skills[0] ? String(skills[0].id) : "");
  const [duration, setDuration] = useState<string>("45");
  const [focusTopic, setFocusTopic] = useState<string>("");
  const [confidence, setConfidence] = useState<string>("4");
  const [reflection, setReflection] = useState<string>("");
  const [blockers, setBlockers] = useState<string>("");
  const [topicError, setTopicError] = useState<string>("");
  const [submitting, setSubmitting] = useState<boolean>(false);
  const [statusMessage, setStatusMessage] = useState<string>("");

  const effectiveSkillId = skillId || (skills[0] ? String(skills[0].id) : "");

  const handleSubmit = async (e: FormEvent) => {
    e.preventDefault();
    if (!effectiveSkillId) return;

    if (!focusTopic.trim()) {
      setTopicError("Describe what you practiced in this session.");
      return;
    }

    setSubmitting(true);
    setStatusMessage("");
    try {
      await onLogPractice({
        skill_id: Number(effectiveSkillId),
        duration_minutes: Math.max(5, Number(duration) || 30),
        focus_topic: focusTopic.trim(),
        confidence: Number(confidence) || 3,
        reflection: reflection.trim(),
        blockers: blockers.trim(),
      });
      setFocusTopic("");
      setReflection("");
      setBlockers("");
      setTopicError("");
      setStatusMessage("Practice session logged.");
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <section className="section-card" aria-labelledby="practice-heading">
      <div className="section-header">
        <div>
          <h2 id="practice-heading" className="section-title">
            Deliberate Practice &amp; Reflection Log
          </h2>
          <p className="section-subtitle">
            Record focused study blocks, confidence scores, and blockers for your mentor to analyze.
          </p>
        </div>
      </div>

      <form className="form-stack" onSubmit={handleSubmit} aria-labelledby="practice-heading" noValidate>
        <div className="form-grid-2">
          <div className="field">
            <label htmlFor="practice-skill">Skill</label>
            <select
              id="practice-skill"
              name="skill_id"
              value={effectiveSkillId}
              onChange={(e) => setSkillId(e.target.value)}
              disabled={skills.length === 0}
            >
              {skills.map((s) => (
                <option key={s.id} value={s.id}>
                  {s.name}
                </option>
              ))}
            </select>
          </div>

          <div className="field">
            <label htmlFor="practice-duration">Duration (minutes)</label>
            <input
              id="practice-duration"
              name="duration_minutes"
              type="text"
              inputMode="numeric"
              pattern="\d+"
              value={duration}
              onChange={(e) => setDuration(e.target.value)}
              required
            />
          </div>
        </div>

        <div className="form-grid-2">
          <div className="field">
            <label htmlFor="practice-topic">
              Focus topic <span aria-hidden="true">*</span>
            </label>
            <input
              id="practice-topic"
              name="focus_topic"
              type="text"
              value={focusTopic}
              onChange={(e) => {
                setFocusTopic(e.target.value);
                if (topicError) setTopicError("");
              }}
              onBlur={() => {
                if (!focusTopic.trim()) {
                  setTopicError("Describe what you practiced in this session.");
                }
              }}
              aria-invalid={topicError ? "true" : undefined}
              aria-describedby={topicError ? "topic-err" : undefined}
              required
            />
            {topicError && (
              <span id="topic-err" className="field-error">
                {topicError}
              </span>
            )}
          </div>

          <div className="field">
            <label htmlFor="practice-confidence">Confidence (1–5)</label>
            <select
              id="practice-confidence"
              name="confidence"
              value={confidence}
              onChange={(e) => setConfidence(e.target.value)}
            >
              <option value="1">1 — Struggling</option>
              <option value="2">2 — Tentative</option>
              <option value="3">3 — Developing</option>
              <option value="4">4 — Solid</option>
              <option value="5">5 — Fluent</option>
            </select>
          </div>
        </div>

        <div className="form-grid-2">
          <div className="field">
            <label htmlFor="practice-reflection">Key takeaway</label>
            <textarea
              id="practice-reflection"
              name="reflection"
              value={reflection}
              onChange={(e) => setReflection(e.target.value)}
            />
          </div>
          <div className="field">
            <label htmlFor="practice-blockers">Blockers / open questions</label>
            <textarea
              id="practice-blockers"
              name="blockers"
              value={blockers}
              onChange={(e) => setBlockers(e.target.value)}
            />
          </div>
        </div>

        <div style={{ display: "flex", alignItems: "center", justifyContent: "space-between", gap: "1rem" }}>
          <span role="status" aria-live="polite" className="field-hint">
            {statusMessage}
          </span>
          <button
            type="submit"
            className="btn btn-primary"
            disabled={submitting || skills.length === 0}
          >
            <BookOpenCheck size={16} aria-hidden="true" />
            {submitting ? "Saving..." : "Log Practice Session"}
          </button>
        </div>
      </form>

      <div style={{ marginBlockStart: "1.25rem" }}>
        <h3 className="section-title" style={{ fontSize: "0.95rem", marginBlockEnd: "0.65rem" }}>
          Recent Sessions
        </h3>
        <div className="logs-list scroller">
          {recentLogs.map((log) => (
            <article key={log.id} className="log-item">
              <div className="log-item-head">
                <strong>
                  {log.skill_name} · {log.focus_topic}
                </strong>
                <span className="field-hint">
                  {log.duration_minutes}m · Confidence {log.confidence}/5 · {log.practiced_at}
                </span>
              </div>
              {log.reflection && <p style={{ margin: 0, fontSize: "0.86rem" }}>{log.reflection}</p>}
              {log.blockers && (
                <p style={{ margin: 0, fontSize: "0.82rem", color: "var(--warn)" }}>
                  Blocker: {log.blockers}
                </p>
              )}
            </article>
          ))}
        </div>
      </div>
    </section>
  );
}
