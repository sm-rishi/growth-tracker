"""Custom Google Antigravity SDK tools for skill acquisition and growth tracking."""

from __future__ import annotations

import json
from typing import Any

from google.antigravity import ToolContext

from growth_mentor.db import GrowthDatabase


def _json_ok(payload: dict[str, Any]) -> str:
    return json.dumps({"ok": True, **payload}, ensure_ascii=False)


def _json_err(message: str) -> str:
    return json.dumps({"ok": False, "error": message}, ensure_ascii=False)


def build_growth_tools(db: GrowthDatabase) -> list[Any]:
    """Create stateful tool callables bound to a GrowthDatabase instance."""

    def get_growth_overview(ctx: ToolContext) -> str:
        """Get a summary of all tracked skills, milestones, streaks, and recent practice logs.

        Args:
            ctx: Tool execution context (injected automatically).
        """
        summary = db.get_dashboard_summary()
        focus_skill = ctx.get_state("focus_skill", None)
        compact_skills = [
            {
                "id": s["id"],
                "name": s["name"],
                "category": s["category"],
                "current_level": s["current_level"],
                "target_level": s["target_level"],
                "status": s["status"],
                "completion_pct": s["completion_pct"],
                "completed_milestones": s["completed_milestones"],
                "total_milestones": s["total_milestones"],
                "total_practice_minutes": s["total_practice_minutes"],
                "next_milestone": next(
                    (m["title"] for m in s["milestones"] if not m["completed"]),
                    None,
                ),
            }
            for s in summary["skills"]
        ]
        return _json_ok(
            {
                "focus_skill": focus_skill,
                "total_skills": summary["total_skills"],
                "active_skills": summary["active_skills"],
                "mastered_skills": summary["mastered_skills"],
                "weekly_practice_minutes": summary["weekly_practice_minutes"],
                "total_practice_minutes": summary["total_practice_minutes"],
                "current_streak_days": summary["current_streak_days"],
                "completed_milestones": summary["completed_milestones"],
                "total_milestones": summary["total_milestones"],
                "skills": compact_skills,
                "recent_logs": [
                    {
                        "skill_name": log["skill_name"],
                        "duration_minutes": log["duration_minutes"],
                        "focus_topic": log["focus_topic"],
                        "confidence": log["confidence"],
                        "practiced_at": log["practiced_at"],
                    }
                    for log in summary["recent_logs"][:5]
                ],
            }
        )

    def create_skill_roadmap(
        ctx: ToolContext,
        name: str,
        category: str = "Technical",
        current_level: int = 1,
        target_level: int = 4,
        target_date: str = "",
        notes: str = "",
        milestones_json: str = "[]",
    ) -> str:
        """Create a new skill and optional ordered learning roadmap milestones.

        Args:
            name: Name of the skill, e.g. "Rust Systems Programming".
            category: Category such as Technical, Communication, Leadership, Craft, or Cognitive.
            current_level: Current proficiency from 1 (Novice) to 5 (Master).
            target_level: Desired proficiency from 1 to 5.
            target_date: Optional target completion date in YYYY-MM-DD format.
            notes: Motivation or high-level learning strategy notes.
            milestones_json: JSON array of objects with keys title, phase, description, estimated_hours.
            ctx: Tool execution context (injected automatically).
        """
        existing = db.get_skill_by_name(name)
        if existing:
            return _json_err(f"Skill '{name}' already exists (id={existing['id']}).")

        try:
            parsed_milestones = json.loads(milestones_json) if milestones_json else []
            if not isinstance(parsed_milestones, list):
                return _json_err("milestones_json must be a JSON array.")
        except json.JSONDecodeError as exc:
            return _json_err(f"Invalid milestones_json: {exc}")

        skill = db.create_skill(
            name=name,
            category=category,
            current_level=current_level,
            target_level=target_level,
            target_date=target_date.strip() or None,
            notes=notes,
            milestones=parsed_milestones,
        )
        if ctx is not None:
            ctx.set_state("focus_skill", skill["name"])
        return _json_ok({"skill": skill})

    def add_skill_milestone(
        skill_name: str,
        title: str,
        phase: str = "Foundations",
        description: str = "",
        estimated_hours: float = 2.0,
    ) -> str:
        """Append a learning milestone to an existing skill roadmap.

        Args:
            skill_name: Exact name of the existing skill.
            title: Actionable milestone title.
            phase: Roadmap phase: Foundations, Guided Practice, Real-World Project, or Mastery.
            description: Concrete deliverable or acceptance criteria for this milestone.
            estimated_hours: Estimated hours of focused work required.
        """
        skill = db.get_skill_by_name(skill_name)
        if not skill:
            return _json_err(f"Skill '{skill_name}' not found.")
        milestone = db.add_milestone(
            skill_id=skill["id"],
            title=title,
            phase=phase,
            description=description,
            estimated_hours=estimated_hours,
        )
        return _json_ok({"skill_name": skill["name"], "milestone": milestone})

    def complete_milestone(
        skill_name: str,
        milestone_title_or_id: str,
        completed: bool = True,
    ) -> str:
        """Mark a roadmap milestone as completed or incomplete.

        Args:
            skill_name: Name of the skill owning the milestone.
            milestone_title_or_id: Numeric milestone ID or case-insensitive title substring.
            completed: True to mark complete, False to reopen.
        """
        skill = db.get_skill_by_name(skill_name)
        if not skill:
            return _json_err(f"Skill '{skill_name}' not found.")

        target_id: int | None = None
        query = milestone_title_or_id.strip()
        if query.isdigit():
            q_id = int(query)
            if any(m["id"] == q_id for m in skill["milestones"]):
                target_id = q_id
        if target_id is None:
            q_lower = query.lower()
            for m in skill["milestones"]:
                if q_lower in m["title"].lower():
                    target_id = m["id"]
                    break

        if target_id is None:
            return _json_err(
                f"Milestone '{milestone_title_or_id}' not found on skill '{skill['name']}'."
            )

        updated = db.set_milestone_completed(target_id, completed)
        return _json_ok({"skill_name": skill["name"], "milestone": updated})

    def log_practice_session(
        ctx: ToolContext,
        skill_name: str,
        duration_minutes: int,
        focus_topic: str,
        confidence: int = 3,
        reflection: str = "",
        blockers: str = "",
    ) -> str:
        """Record a deliberate practice or study session for a skill.

        Args:
            skill_name: Name of the skill practiced.
            duration_minutes: Duration in minutes (must be > 0).
            focus_topic: Specific sub-skill, exercise, or project worked on.
            confidence: Self-assessed confidence after the session from 1 to 5.
            reflection: Key takeaway or what clicked during practice.
            blockers: Any confusion, error, or obstacle encountered.
            ctx: Tool execution context (injected automatically).
        """
        skill = db.get_skill_by_name(skill_name)
        if not skill:
            return _json_err(f"Skill '{skill_name}' not found.")

        log = db.log_practice(
            skill_id=skill["id"],
            duration_minutes=duration_minutes,
            focus_topic=focus_topic,
            confidence=confidence,
            reflection=reflection,
            blockers=blockers,
        )
        if ctx is not None:
            ctx.set_state("focus_skill", skill["name"])
        return _json_ok({"practice_log": log})

    def update_skill_level(
        skill_name: str,
        current_level: int,
        status: str = "",
    ) -> str:
        """Update the user's current proficiency level (1-5) or status on a skill.

        Args:
            skill_name: Name of the skill to update.
            current_level: Updated proficiency level between 1 and 5.
            status: Optional status override: active, paused, or mastered.
        """
        skill = db.get_skill_by_name(skill_name)
        if not skill:
            return _json_err(f"Skill '{skill_name}' not found.")
        if not (1 <= current_level <= 5):
            return _json_err("current_level must be between 1 and 5.")

        resolved_status = status.strip().lower() if status else None
        if not resolved_status:
            resolved_status = (
                "mastered" if current_level >= skill["target_level"] else "active"
            )
        updated = db.update_skill(
            skill["id"], current_level=current_level, status=resolved_status
        )
        return _json_ok({"skill": updated})

    def recommend_next_session(available_minutes: int = 45) -> str:
        """Recommend the highest-leverage next practice session based on skill gaps, recency, and milestones.

        Args:
            available_minutes: Time the user has available for practice right now.
        """
        skills = [s for s in db.list_skills() if s["status"] == "active"]
        if not skills:
            return _json_ok(
                {
                    "recommendation": None,
                    "reason": "No active skills found. Create a skill roadmap first.",
                }
            )

        def score(skill: dict[str, Any]) -> tuple[int, int, str]:
            gap = max(0, skill["target_level"] - skill["current_level"])
            last = skill["last_practiced_at"] or "0000-00-00"
            return (-gap, skill["total_practice_minutes"], last)

        ranked = sorted(skills, key=score)
        top = ranked[0]
        next_ms = next((m for m in top["milestones"] if not m["completed"]), None)
        recent_blockers = [
            log["blockers"]
            for log in db.list_practice_logs(skill_id=top["id"], limit=3)
            if log["blockers"]
        ]

        return _json_ok(
            {
                "available_minutes": available_minutes,
                "recommended_skill": top["name"],
                "level_gap": f"{top['current_level']} -> {top['target_level']}",
                "next_milestone": next_ms,
                "recent_blockers": recent_blockers,
                "suggested_structure": {
                    "warmup_minutes": max(5, round(available_minutes * 0.15)),
                    "deliberate_practice_minutes": max(
                        15, round(available_minutes * 0.7)
                    ),
                    "reflection_minutes": max(5, round(available_minutes * 0.15)),
                },
            }
        )

    def save_learning_note(
        title: str,
        content: str,
        skill_name: str = "",
        note_type: str = "insight",
    ) -> str:
        """Save a reusable insight, learning resource, or retrospective note.

        Args:
            title: Concise title for the note.
            content: Markdown or plain-text note content.
            skill_name: Optional skill name to associate the note with.
            note_type: One of insight, resource, or retrospective.
        """
        skill_id: int | None = None
        if skill_name.strip():
            skill = db.get_skill_by_name(skill_name)
            if not skill:
                return _json_err(f"Skill '{skill_name}' not found.")
            skill_id = skill["id"]

        note = db.add_learning_note(
            title=title,
            content=content,
            skill_id=skill_id,
            note_type=note_type,
        )
        return _json_ok({"note": note})

    return [
        get_growth_overview,
        create_skill_roadmap,
        add_skill_milestone,
        complete_milestone,
        log_practice_session,
        update_skill_level,
        recommend_next_session,
        save_learning_note,
    ]
