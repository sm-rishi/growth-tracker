"""Interactive terminal CLI for GrowthMentor powered by Google Antigravity SDK."""

from __future__ import annotations

import asyncio
import logging

from google.antigravity import Agent, types

from growth_mentor.agent import build_agent_config, resolve_effective_model_config
from growth_mentor.config import RuntimeSettings
from growth_mentor.db import GrowthDatabase
from growth_mentor.seed import seed_sample_data


async def run_cli() -> None:
    logging.basicConfig(level=logging.WARNING)
    settings = RuntimeSettings.from_env()
    db = GrowthDatabase(settings.db_path)
    seed_sample_data(db)

    provider, model_name, base_url, litert_path = resolve_effective_model_config(
        settings, db
    )
    print("============================================================")
    print("  GrowthMentor — Skill Acquisition & Growth Coach (Local AI)")
    print("============================================================")
    if provider == "litert":
        print(f"Runtime : LiteRT ({litert_path})")
    else:
        print(f"Runtime : {provider} | model={model_name} | url={base_url}")
    print(f"Database: {settings.db_path}")
    print("Commands: 'summary' for stats, 'new' for fresh chat, 'exit' to quit.\n")

    try:
        config = build_agent_config(settings, db)
    except FileNotFoundError as exc:
        print(f"[Setup Required] {exc}")
        return

    try:
        async with Agent(config=config) as agent:
            while True:
                try:
                    user_input = input("You: ").strip()
                except (EOFError, KeyboardInterrupt):
                    print("\nGoodbye — keep building momentum!")
                    break

                if not user_input:
                    continue
                if user_input.lower() in {"exit", "quit"}:
                    print("Goodbye — keep building momentum!")
                    break
                if user_input.lower() == "new":
                    db.set_setting("conversation_id", "")
                    print("Started a fresh conversation on next launch.\n")
                    continue
                if user_input.lower() == "summary":
                    user_input = (
                        "Call get_growth_overview and recommend_next_session, then "
                        "give me a concise summary of my skill progress and next step."
                    )

                print("Mentor: ", end="", flush=True)
                response = await agent.chat(user_input)
                async for token in response:
                    print(token, end="", flush=True)
                print("\n")

                conv_id = getattr(agent, "conversation_id", None)
                if conv_id:
                    db.set_setting("conversation_id", str(conv_id))
    except types.AntigravityConnectionError as exc:
        print(
            f"\n[Connection Error] Could not reach local model backend: {exc}\n"
            "Make sure Ollama (`ollama serve`), LM Studio local server, or LiteRT is ready."
        )


def main() -> None:
    asyncio.run(run_cli())


if __name__ == "__main__":
    main()
