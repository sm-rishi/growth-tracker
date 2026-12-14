"""Unit tests for custom Google Antigravity SDK tools."""

from __future__ import annotations

import json
from pathlib import Path

from growth_mentor.db import GrowthDatabase
from growth_mentor.tools import build_growth_tools


class _DummyToolContext:
    def __init__(self) -> None:
        self._state: dict[str, object] = {}

    def get_state(self, key: str, default: object = None) -> object:
        return self._state.get(key, default)

    def set_state(self, key: str, value: object) -> None:
        self._state[key] = value


def test_tools_end_to_end(tmp_path: Path) -> None:
    db = GrowthDatabase(tmp_path / "tools.db")
    tools = {fn.__name__: fn for fn in build_growth_tools(db)}
    ctx = _DummyToolContext()

    created = json.loads(
        tools["create_skill_roadmap"](
            name="System Design",
            category="Technical",
            current_level=2,
            target_level=5,
            milestones_json=json.dumps(
                [{"title": "Consistent Hashing", "phase": "Foundations", "estimated_hours": 2}]
            ),
            ctx=ctx,
        )
    )
    assert created["ok"] is True
    assert ctx.get_state("focus_skill") == "System Design"

    logged = json.loads(
        tools["log_practice_session"](
            skill_name="System Design",
            duration_minutes=40,
            focus_topic="Partitioning & replication trade-offs",
            confidence=4,
            ctx=ctx,
        )
    )
    assert logged["ok"] is True

    rec = json.loads(tools["recommend_next_session"](available_minutes=45))
    assert rec["ok"] is True
    assert rec["recommended_skill"] == "System Design"
    assert rec["next_milestone"]["title"] == "Consistent Hashing"


def test_agent_config_builders(tmp_path: Path) -> None:
    import pytest
    from google.antigravity import LocalOpenAIAgentConfig

    from growth_mentor.agent import build_agent_config
    from growth_mentor.config import RuntimeSettings

    db = GrowthDatabase(tmp_path / "cfg.db")
    settings = RuntimeSettings(
        provider="ollama",
        model_name="gemma4:26b",
        openai_base_url="http://localhost:11434/v1",
        litert_model_path=str(tmp_path / "missing.litertlm"),
        db_path=tmp_path / "cfg.db",
        agent_state_dir=tmp_path / "sessions",
        host="127.0.0.1",
        port=8000,
    )
    cfg = build_agent_config(settings, db)
    assert isinstance(cfg, LocalOpenAIAgentConfig)
    assert len(cfg.tools) == 8

    db.set_setting("model_provider", "litert")
    with pytest.raises(FileNotFoundError):
        build_agent_config(settings, db)

