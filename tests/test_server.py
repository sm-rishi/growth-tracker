"""API tests for the GrowthMentor FastAPI server."""

from __future__ import annotations

from pathlib import Path

import httpx

import growth_mentor.server as server_mod
from growth_mentor.config import RuntimeSettings
from growth_mentor.server import create_app


async def test_dashboard_and_skill_crud(tmp_path: Path, monkeypatch) -> None:
    monkeypatch.setattr(
        server_mod,
        "_probe_runtime",
        lambda provider, base_url, litert_path: (False, "mocked in unit test"),
    )
    settings = RuntimeSettings(
        provider="ollama",
        model_name="gemma4:26b",
        openai_base_url="http://localhost:11434/v1",
        litert_model_path="",
        db_path=tmp_path / "api.db",
        agent_state_dir=tmp_path / "sessions",
        host="127.0.0.1",
        port=8000,
    )
    app = create_app(settings)
    transport = httpx.ASGITransport(app=app)

    async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
        health_resp = await client.get("/api/health")
        assert health_resp.status_code == 200
        assert health_resp.json()["status"] == "ok"

        dash_resp = await client.get("/api/dashboard")
        assert dash_resp.status_code == 200
        assert dash_resp.json()["total_skills"] >= 3

        create_resp = await client.post(
            "/api/skills",
            json={
                "name": "Distributed Systems",
                "category": "Technical",
                "current_level": 1,
                "target_level": 4,
                "milestones": [
                    {
                        "title": "Raft consensus walkthrough",
                        "phase": "Foundations",
                        "estimated_hours": 4,
                    }
                ],
            },
        )
        assert create_resp.status_code == 200
        skill_id = create_resp.json()["id"]
        milestone_id = create_resp.json()["milestones"][0]["id"]

        toggle_resp = await client.patch(
            f"/api/milestones/{milestone_id}", json={"completed": True}
        )
        assert toggle_resp.status_code == 200
        assert toggle_resp.json()["completed"] is True

        practice_resp = await client.post(
            "/api/practice",
            json={
                "skill_id": skill_id,
                "milestone_id": milestone_id,
                "duration_minutes": 45,
                "focus_topic": "Leader election invariants",
                "confidence": 4,
            },
        )
        assert practice_resp.status_code == 200
        assert practice_resp.json()["duration_minutes"] == 45
