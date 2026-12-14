import { useState, type FormEvent } from "react";
import type { CreateSkillPayload } from "../api";
import { NativeDialog } from "./NativeDialog";

interface AddSkillDialogProps {
  open: boolean;
  onClose: () => void;
  onCreate: (payload: CreateSkillPayload) => Promise<void>;
}

export function AddSkillDialog({ open, onClose, onCreate }: AddSkillDialogProps) {
  const [name, setName] = useState("");
  const [category, setCategory] = useState("Technical");
  const [currentLevel, setCurrentLevel] = useState("1");
  const [targetLevel, setTargetLevel] = useState("4");
  const [targetDate, setTargetDate] = useState("");
  const [notes, setNotes] = useState("");
  const [milestoneText, setMilestoneText] = useState(
    "Core concepts & mental model\nGuided exercises & drills\nCapstone real-world build"
  );
  const [nameError, setNameError] = useState("");
  const [saving, setSaving] = useState(false);

  const handleSubmit = async (e: FormEvent) => {
    e.preventDefault();
    if (!name.trim()) {
      setNameError("Enter a skill name to track.");
      return;
    }

    const phases = ["Foundations", "Guided Practice", "Real-World Project", "Mastery"];
    const milestones = milestoneText
      .split("\n")
      .map((line) => line.trim())
      .filter(Boolean)
      .map((title, idx) => ({
        title,
        phase: phases[Math.min(idx, phases.length - 1)],
        estimated_hours: 3,
      }));

    setSaving(true);
    try {
      await onCreate({
        name: name.trim(),
        category,
        current_level: Number(currentLevel),
        target_level: Number(targetLevel),
        target_date: targetDate || null,
        notes: notes.trim(),
        milestones,
      });
      setName("");
      setNotes("");
      setNameError("");
      onClose();
    } catch (err) {
      setNameError(err instanceof Error ? err.message : "Could not create skill.");
    } finally {
      setSaving(false);
    }
  };

  return (
    <NativeDialog
      open={open}
      onClose={onClose}
      titleId="add-skill-title"
      title="Create Skill Roadmap"
    >
      <form className="form-stack" onSubmit={handleSubmit} noValidate>
        <div className="field">
          <label htmlFor="new-skill-name">
            Skill name <span aria-hidden="true">*</span>
          </label>
          <input
            id="new-skill-name"
            name="name"
            type="text"
            autoFocus
            value={name}
            onChange={(e) => {
              setName(e.target.value);
              if (nameError) setNameError("");
            }}
            aria-invalid={nameError ? "true" : undefined}
            aria-describedby={nameError ? "new-skill-err" : undefined}
            required
          />
          {nameError && (
            <span id="new-skill-err" className="field-error">
              {nameError}
            </span>
          )}
        </div>

        <div className="form-grid-2">
          <div className="field">
            <label htmlFor="new-skill-category">Category</label>
            <select
              id="new-skill-category"
              name="category"
              value={category}
              onChange={(e) => setCategory(e.target.value)}
            >
              <option value="Technical">Technical</option>
              <option value="Communication">Communication</option>
              <option value="Leadership">Leadership</option>
              <option value="Craft">Craft</option>
              <option value="Cognitive">Cognitive</option>
            </select>
          </div>

          <div className="field">
            <label htmlFor="new-skill-date">Target date (optional)</label>
            <input
              id="new-skill-date"
              name="target_date"
              type="date"
              value={targetDate}
              onChange={(e) => setTargetDate(e.target.value)}
            />
          </div>
        </div>

        <div className="form-grid-2">
          <div className="field">
            <label htmlFor="new-skill-cur">Current level (1–5)</label>
            <select
              id="new-skill-cur"
              name="current_level"
              value={currentLevel}
              onChange={(e) => setCurrentLevel(e.target.value)}
            >
              <option value="1">1 — Novice</option>
              <option value="2">2 — Beginner</option>
              <option value="3">3 — Practitioner</option>
              <option value="4">4 — Advanced</option>
              <option value="5">5 — Master</option>
            </select>
          </div>

          <div className="field">
            <label htmlFor="new-skill-tgt">Target level (1–5)</label>
            <select
              id="new-skill-tgt"
              name="target_level"
              value={targetLevel}
              onChange={(e) => setTargetLevel(e.target.value)}
            >
              <option value="2">2 — Beginner</option>
              <option value="3">3 — Practitioner</option>
              <option value="4">4 — Advanced</option>
              <option value="5">5 — Master</option>
            </select>
          </div>
        </div>

        <div className="field">
          <label htmlFor="new-skill-milestones">Initial milestones (one per line)</label>
          <textarea
            id="new-skill-milestones"
            name="milestones"
            value={milestoneText}
            onChange={(e) => setMilestoneText(e.target.value)}
            rows={4}
          />
          <span className="field-hint">
            Each line maps sequentially onto Foundations, Guided Practice, Real-World Project, and Mastery.
          </span>
        </div>

        <div className="field">
          <label htmlFor="new-skill-notes">Learning strategy / why it matters</label>
          <textarea
            id="new-skill-notes"
            name="notes"
            value={notes}
            onChange={(e) => setNotes(e.target.value)}
          />
        </div>

        <div className="dialog-footer" style={{ paddingInline: 0, paddingBlockEnd: 0 }}>
          <button type="button" className="btn" onClick={onClose}>
            Cancel
          </button>
          <button type="submit" className="btn btn-primary" disabled={saving}>
            {saving ? "Creating..." : "Create Roadmap"}
          </button>
        </div>
      </form>
    </NativeDialog>
  );
}
