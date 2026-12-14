"""Runtime and local-model configuration for GrowthMentor."""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path
from typing import Literal

from dotenv import load_dotenv

load_dotenv()

ProviderType = Literal["ollama", "lmstudio", "litert"]

PROJECT_ROOT = Path(__file__).resolve().parent.parent


@dataclass(frozen=True)
class RuntimeSettings:
    """Configuration for storage, local LLM backend, and API server."""

    provider: ProviderType
    model_name: str
    openai_base_url: str
    litert_model_path: str
    db_path: Path
    agent_state_dir: Path
    host: str
    port: int

    @classmethod
    def from_env(cls) -> "RuntimeSettings":
        provider_raw = os.getenv("GROWTH_MODEL_PROVIDER", "ollama").strip().lower()
        if provider_raw not in {"ollama", "lmstudio", "litert"}:
            provider_raw = "ollama"

        default_base = (
            "http://localhost:1234/v1"
            if provider_raw == "lmstudio"
            else "http://localhost:11434/v1"
        )
        default_litert = os.path.expanduser(
            "~/.litert-lm/models/gemma4-26b/model.litertlm"
        )
        litert_raw = os.getenv("GROWTH_LITERT_MODEL_PATH", "").strip()
        litert_path = os.path.expanduser(litert_raw) if litert_raw else default_litert

        db_raw = os.getenv("GROWTH_DB_PATH", str(PROJECT_ROOT / "data" / "growth.db"))
        state_raw = os.getenv(
            "GROWTH_AGENT_STATE_DIR",
            str(PROJECT_ROOT / "data" / "agent_sessions"),
        )

        return cls(
            provider=provider_raw,  # type: ignore[arg-type]
            model_name=os.getenv("GROWTH_MODEL_NAME", "gemma4:26b").strip(),
            openai_base_url=os.getenv("GROWTH_OPENAI_BASE_URL", default_base).strip(),
            litert_model_path=litert_path,
            db_path=Path(db_raw).expanduser().resolve(),
            agent_state_dir=Path(state_raw).expanduser().resolve(),
            host=os.getenv("GROWTH_HOST", "127.0.0.1").strip(),
            port=int(os.getenv("GROWTH_PORT", "8000")),
        )
