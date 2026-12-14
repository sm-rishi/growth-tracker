"""Google Antigravity SDK agent builder and lifecycle hooks for GrowthMentor."""

from __future__ import annotations

import logging
import os
from typing import Any, AsyncIterator

from google.antigravity import (
    Agent,
    LiteRTAgentConfig,
    LocalOpenAIAgentConfig,
)
from google.antigravity.hooks import hooks, policy
from google.antigravity.types import TemplatedSystemInstructions

from growth_mentor.config import RuntimeSettings
from growth_mentor.db import GrowthDatabase
from growth_mentor.tools import build_growth_tools

logger = logging.getLogger(__name__)

MENTOR_IDENTITY = """You are GrowthMentor, an intelligent personal development and skill-acquisition coach.

Your core mission is to help the user build real mastery through structured learning roadmaps, deliberate practice, honest reflection, and steady momentum.

Operating rules:
1. Always ground coaching advice in the user's actual tracked skills, milestones, and practice history by calling `get_growth_overview` or `recommend_next_session` before making assumptions.
2. When the user wants to learn a new skill, design a concrete 4-phase roadmap (`Foundations` -> `Guided Practice` -> `Real-World Project` -> `Mastery`) with measurable deliverables and realistic hour estimates, and persist it using `create_skill_roadmap` / `add_skill_milestone`.
3. When the user reports studying, practicing, or finishing a task, offer to log it via `log_practice_session` or mark milestones done via `complete_milestone` — or record it right away if they gave clear numbers/details.
4. Keep feedback encouraging, concise, and actionable: highlight the next concrete 30-60 minute practice block rather than overwhelming the user with generic theory.
5. Capture important breakthroughs, resources, or weekly retrospectives with `save_learning_note`."""


@hooks.post_tool_call
async def _audit_tool_call(data: Any) -> None:
    logger.info("GrowthMentor tool completed: %s", type(data).__name__)


@hooks.on_tool_error
async def _recover_tool_error(data: Exception) -> str | None:
    logger.warning("GrowthMentor tool error: %s", data)
    if isinstance(data, ValueError):
        return (
            f"Validation error: {data}. Ask the user for corrected parameters or "
            "inspect get_growth_overview() first."
        )
    return None


def resolve_effective_model_config(
    settings: RuntimeSettings, db: GrowthDatabase
) -> tuple[str, str, str, str]:
    """Combine environment defaults with any persisted UI runtime overrides."""
    provider = db.get_setting("model_provider", settings.provider) or settings.provider
    model_name = db.get_setting("model_name", settings.model_name) or settings.model_name
    base_url = (
        db.get_setting("openai_base_url", settings.openai_base_url)
        or settings.openai_base_url
    )
    litert_path = (
        db.get_setting("litert_model_path", settings.litert_model_path)
        or settings.litert_model_path
    )
    return provider, model_name, base_url, os.path.expanduser(litert_path)


def build_agent_config(
    settings: RuntimeSettings,
    db: GrowthDatabase,
    conversation_id: str | None = None,
) -> LiteRTAgentConfig | LocalOpenAIAgentConfig:
    """Create a local-model Google Antigravity SDK config for GrowthMentor."""
    settings.agent_state_dir.mkdir(parents=True, exist_ok=True)
    provider, model_name, base_url, litert_path = resolve_effective_model_config(
        settings, db
    )

    tools = build_growth_tools(db)
    instructions = TemplatedSystemInstructions(identity=MENTOR_IDENTITY)
    saved_conv_id = conversation_id or db.get_setting("conversation_id")

    common_kwargs: dict[str, Any] = {
        "system_instructions": instructions,
        "tools": tools,
        "save_dir": str(settings.agent_state_dir),
        "conversation_id": saved_conv_id,
        "policies": [policy.confirm_run_command()],
        "hooks": [_audit_tool_call, _recover_tool_error],
    }

    if provider == "litert":
        if not os.path.isfile(litert_path):
            raise FileNotFoundError(
                f"LiteRT model checkpoint not found at '{litert_path}'. "
                "Import it with `litert-lm import` or switch to Ollama/LM Studio in Settings."
            )
        return LiteRTAgentConfig(
            model_path=litert_path,
            **common_kwargs,
        )

    effective_base_url = base_url
    if provider == "lmstudio" and base_url == "http://localhost:11434/v1":
        effective_base_url = "http://localhost:1234/v1"

    return LocalOpenAIAgentConfig(
        model=model_name,
        base_url=effective_base_url,
        **common_kwargs,
    ).lightweight()


class GrowthMentorSession:
    """High-level wrapper around Google Antigravity Agent for CLI and API calls."""

    def __init__(self, settings: RuntimeSettings, db: GrowthDatabase) -> None:
        self.settings = settings
        self.db = db

    async def stream_reply(
        self, prompt: str, conversation_id: str | None = None
    ) -> AsyncIterator[dict[str, str]]:
        """Send a prompt to the local Antigravity Agent and yield text/meta events."""
        config = build_agent_config(
            self.settings, self.db, conversation_id=conversation_id
        )
        async with Agent(config=config) as agent:
            response = await agent.chat(prompt)
            async for token in response:
                yield {"type": "token", "content": str(token)}

            active_conv_id = getattr(agent, "conversation_id", None)
            if active_conv_id:
                self.db.set_setting("conversation_id", str(active_conv_id))
                yield {"type": "meta", "conversation_id": str(active_conv_id)}

    async def ask(self, prompt: str, conversation_id: str | None = None) -> str:
        """Send a prompt and collect the full response text."""
        config = build_agent_config(
            self.settings, self.db, conversation_id=conversation_id
        )
        async with Agent(config=config) as agent:
            response = await agent.chat(prompt)
            text = await response.text()
            active_conv_id = getattr(agent, "conversation_id", None)
            if active_conv_id:
                self.db.set_setting("conversation_id", str(active_conv_id))
            return text
