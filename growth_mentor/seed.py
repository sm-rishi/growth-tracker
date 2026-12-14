"""Seed realistic sample skill roadmaps and practice logs for first-run UX."""

from __future__ import annotations

from datetime import date, timedelta

from growth_mentor.db import GrowthDatabase


def seed_sample_data(db: GrowthDatabase) -> bool:
    """Populate sample skill roadmaps only if the database currently has no skills."""
    if db.list_skills():
        return False

    today = date.today()

    ts_skill = db.create_skill(
        name="TypeScript & React Architecture",
        category="Technical",
        current_level=3,
        target_level=5,
        target_date=(today + timedelta(days=45)).isoformat(),
        notes="Focus on type-safe state machines, accessible UI primitives, and performance profiling.",
        milestones=[
            {
                "title": "Discriminated unions & generic type inference",
                "phase": "Foundations",
                "description": "Model finite state transitions cleanly without optional-field soup.",
                "estimated_hours": 3.0,
            },
            {
                "title": "Accessible dialog, form, and keyboard navigation patterns",
                "phase": "Guided Practice",
                "description": "Build native modal and form flows with proper focus and ARIA feedback.",
                "estimated_hours": 4.0,
            },
            {
                "title": "Ship a local-first dashboard with streaming updates",
                "phase": "Real-World Project",
                "description": "Build and profile an interactive dashboard with zero layout shift.",
                "estimated_hours": 6.0,
            },
            {
                "title": "Conduct a bundle & render flamegraph audit",
                "phase": "Mastery",
                "description": "Eliminate unnecessary re-renders and document architectural guidelines.",
                "estimated_hours": 3.0,
            },
        ],
    )
    db.set_milestone_completed(ts_skill["milestones"][0]["id"], True)
    db.set_milestone_completed(ts_skill["milestones"][1]["id"], True)

    ai_skill = db.create_skill(
        name="Local AI Agent Engineering",
        category="Technical",
        current_level=2,
        target_level=4,
        target_date=(today + timedelta(days=60)).isoformat(),
        notes="Master tool calling, memory persistence, and evaluation on local Gemma/Llama models.",
        milestones=[
            {
                "title": "Design deterministic tool schemas and docstrings",
                "phase": "Foundations",
                "description": "Create concise, unambiguous tool interfaces suitable for 7B–26B local models.",
                "estimated_hours": 2.5,
            },
            {
                "title": "Implement stateful conversation persistence & hooks",
                "phase": "Guided Practice",
                "description": "Persist session trajectories and add recovery hooks for malformed tool calls.",
                "estimated_hours": 4.0,
            },
            {
                "title": "Benchmark prompt latency and context compaction",
                "phase": "Real-World Project",
                "description": "Tune compaction thresholds to stay inside local KV-cache budgets.",
                "estimated_hours": 5.0,
            },
        ],
    )
    db.set_milestone_completed(ai_skill["milestones"][0]["id"], True)

    comm_skill = db.create_skill(
        name="Technical Writing & RFC Design",
        category="Communication",
        current_level=2,
        target_level=4,
        target_date=(today + timedelta(days=30)).isoformat(),
        notes="Write crisp architecture proposals with explicit trade-offs and measurable outcomes.",
        milestones=[
            {
                "title": "Adopt the Context → Options → Trade-offs → Decision template",
                "phase": "Foundations",
                "description": "Practice summarizing complex systems in one page.",
                "estimated_hours": 2.0,
            },
            {
                "title": "Draft 2 architecture RFCs and gather peer critique",
                "phase": "Guided Practice",
                "description": "Iterate on clarity, risk analysis, and rollback criteria.",
                "estimated_hours": 4.5,
            },
        ],
    )

    db.log_practice(
        skill_id=ts_skill["id"],
        milestone_id=ts_skill["milestones"][1]["id"],
        duration_minutes=45,
        focus_topic="Native HTML dialog & focus management",
        confidence=4,
        reflection="Using native <dialog> removed 60 lines of fragile focus-trap boilerplate.",
        practiced_at=(today - timedelta(days=2)).isoformat(),
    )
    db.log_practice(
        skill_id=ai_skill["id"],
        milestone_id=ai_skill["milestones"][0]["id"],
        duration_minutes=50,
        focus_topic="Tool docstring clarity for local models",
        confidence=3,
        reflection="Smaller local models follow schemas much better when enums and defaults are explicit.",
        blockers="Need to test compaction behavior across 15+ turns.",
        practiced_at=(today - timedelta(days=1)).isoformat(),
    )
    db.log_practice(
        skill_id=comm_skill["id"],
        milestone_id=comm_skill["milestones"][0]["id"],
        duration_minutes=30,
        focus_topic="One-page RFC trade-off matrix",
        confidence=4,
        reflection="Leading with the decision summary makes reviews twice as fast.",
        practiced_at=today.isoformat(),
    )

    db.add_learning_note(
        skill_id=ai_skill["id"],
        title="Local model context discipline",
        content="Keep tool return payloads concise and structured JSON so local models spend tokens on reasoning rather than parsing verbose prose.",
        note_type="insight",
    )
    return True
