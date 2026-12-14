"""Unit tests for SQLite persistence and analytics."""

from __future__ import annotations

from datetime import date, timedelta
from pathlib import Path

from growth_mentor.db import GrowthDatabase
from growth_mentor.seed import seed_sample_data


def test_skill_roadmap_and_practice_lifecycle(tmp_path: Path) -> None:
    db = GrowthDatabase(tmp_path / "test.db")
    skill = db.create_skill(
        name="Rust Async",
        category="Technical",
        current_level=1,
        target_level=4,
        milestones=[
            {"title": "Futures & Pinning", "phase": "Foundations", "estimated_hours": 3},
            {"title": "Tokio Tasks & Channels", "phase": "Guided Practice", "estimated_hours": 4},
        ],
    )
    assert skill["total_milestones"] == 2
    assert skill["completion_pct"] == 0

    m1_id = skill["milestones"][0]["id"]
    db.set_milestone_completed(m1_id, True)
    today = date.today()
    db.log_practice(
        skill_id=skill["id"],
        milestone_id=m1_id,
        duration_minutes=45,
        focus_topic="Implement custom Future",
        confidence=4,
        practiced_at=today.isoformat(),
    )
    db.log_practice(
        skill_id=skill["id"],
        duration_minutes=30,
        focus_topic="Select! macro drills",
        confidence=3,
        practiced_at=(today - timedelta(days=1)).isoformat(),
    )

    summary = db.get_dashboard_summary(reference_date=today)
    assert summary["total_skills"] == 1
    assert summary["completed_milestones"] == 1
    assert summary["total_practice_minutes"] == 75
    assert summary["current_streak_days"] == 2

    refreshed = db.get_skill(skill["id"])
    assert refreshed is not None
    assert refreshed["completion_pct"] == 50
    assert refreshed["avg_confidence"] == 3.5


def test_seed_sample_data_is_idempotent(tmp_path: Path) -> None:
    db = GrowthDatabase(tmp_path / "seed.db")
    assert seed_sample_data(db) is True
    assert seed_sample_data(db) is False
    assert len(db.list_skills()) == 3
