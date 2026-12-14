# GrowthMentor — Personal Development & Skill Roadmap Agent

An intelligent personal development and skill-acquisition coach built with the **Google Antigravity SDK** (running on local/on-device models via **Ollama**, **LM Studio**, or **LiteRT**) paired with a **FastAPI** bridge and a **React + TypeScript** growth dashboard.

## Features

- **Skill Acquisition & Learning Roadmaps**: Break any target skill into structured stages and milestones, track current vs. target proficiency (1–5 scale), and monitor mastery progress.
- **Practice & Reflection Logging**: Log deliberate practice sessions (duration, focus area, confidence rating 1–5, blockers, and notes) with automatic streak and weekly-hour analytics.
- **Google Antigravity SDK Agent Core**:
  - Stateful custom tools (`create_skill`, `add_milestone`, `complete_milestone`, `log_practice`, `get_growth_summary`, `recommend_next_practice`, `save_learning_note`) backed by SQLite + `ToolContext`.
  - Conversation persistence via `save_dir` and `conversation_id` so the mentor remembers your long-term learning context.
  - Lifecycle hooks (`post_tool_call`, `on_tool_error`) for audit logging and resilient local-model recovery.
  - Local-first model presets via `LocalOpenAIAgentConfig(...).lightweight()` (Ollama / LM Studio) and `LiteRTAgentConfig` (on-device Gemma via LiteRT).
- **Web UI Dashboard**:
  - Overview metrics (active skills, total practice hours, weekly velocity, active streak).
  - Visual Skill Roadmap board with milestone checklists and interactive detail modals.
  - Live AI Mentor chat panel with SSE streaming, quick coaching prompts, and backend runtime selector.

## Prerequisites

1. **Python 3.11+** (or `uv`)
2. **A Local LLM Runtime** (choose one):
   - **Ollama**: Install Ollama, run `ollama serve`, and pull a model (e.g. `ollama pull gemma4:26b` or `ollama pull qwen2.5:7b`).
   - **LM Studio**: Enable the local OpenAI-compatible server (default `http://localhost:1234/v1`).
   - **LiteRT**: Install `litert-lm` and import a `.litertlm` checkpoint (e.g. Gemma 4 26B).
3. **Node.js 20+** for the Web UI (`web/`).

## Quick Start

### 1. Set up the Python environment

```bash
# Using venv + pip (Windows PowerShell)
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -e ".[dev]"
```

Or with `uv`:

```bash
uv sync
```

Copy `.env.example` to `.env` and adjust `GROWTH_MODEL_PROVIDER`, `GROWTH_MODEL_NAME`, or `GROWTH_LITERT_MODEL_PATH`.

### 2. Run the Interactive CLI Coach

```bash
python -m growth_mentor.cli
```

### 3. Run the FastAPI Backend + Web UI

Start the API server:

```bash
python -m growth_mentor.server
```

In a second terminal, start the Web UI:

```bash
cd web
npm install
npm run dev
```

Then open `http://localhost:5173`. (If you run `npm run build` inside `web/`, the FastAPI server at `http://127.0.0.1:8000` will also serve the compiled dashboard directly.)

## Running Tests

```bash
pytest
```
