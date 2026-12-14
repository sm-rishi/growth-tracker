"""FastAPI REST + SSE bridge connecting the GrowthMentor Web UI to SQLite and Antigravity SDK."""

from __future__ import annotations

import json
import os
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any, AsyncIterator

import uvicorn
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, StreamingResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from growth_mentor.agent import GrowthMentorSession, resolve_effective_model_config
from growth_mentor.config import PROJECT_ROOT, RuntimeSettings
from growth_mentor.db import GrowthDatabase
from growth_mentor.seed import seed_sample_data


class MilestoneCreate(BaseModel):
    title: str = Field(min_length=1, max_length=200)
    phase: str = Field(default="Foundations", max_length=60)
    description: str = Field(default="", max_length=1000)
    estimated_hours: float = Field(default=2.0, gt=0, le=500)


class SkillCreate(BaseModel):
    name: str = Field(min_length=1, max_length=120)
    category: str = Field(default="Technical", max_length=60)
    current_level: int = Field(default=1, ge=1, le=5)
    target_level: int = Field(default=4, ge=1, le=5)
    target_date: str | None = None
    notes: str = Field(default="", max_length=2000)
    milestones: list[MilestoneCreate] = Field(default_factory=list)


class SkillUpdate(BaseModel):
    name: str | None = None
    category: str | None = None
    current_level: int | None = Field(default=None, ge=1, le=5)
    target_level: int | None = Field(default=None, ge=1, le=5)
    target_date: str | None = None
    status: str | None = None
    notes: str | None = None


class MilestonePatch(BaseModel):
    completed: bool


class PracticeCreate(BaseModel):
    skill_id: int
    milestone_id: int | None = None
    duration_minutes: int = Field(gt=0, le=1440)
    focus_topic: str = Field(min_length=1, max_length=200)
    confidence: int = Field(default=3, ge=1, le=5)
    reflection: str = Field(default="", max_length=2000)
    blockers: str = Field(default="", max_length=1000)
    practiced_at: str | None = None


class NoteCreate(BaseModel):
    skill_id: int | None = None
    title: str = Field(min_length=1, max_length=200)
    content: str = Field(min_length=1, max_length=4000)
    note_type: str = Field(default="insight")


class RuntimeModelSettingsUpdate(BaseModel):
    provider: str = Field(pattern="^(ollama|lmstudio|litert)$")
    model_name: str = Field(min_length=1, max_length=120)
    openai_base_url: str = Field(min_length=1, max_length=300)
    litert_model_path: str = Field(default="", max_length=500)


class ChatRequest(BaseModel):
    message: str = Field(min_length=1, max_length=8000)
    conversation_id: str | None = None
    reset_conversation: bool = False


def _probe_runtime(provider: str, base_url: str, litert_path: str) -> tuple[bool, str]:
    if provider == "litert":
        exists = os.path.isfile(litert_path)
        detail = (
            f"Checkpoint ready at {litert_path}"
            if exists
            else f"Checkpoint missing at {litert_path}"
        )
        return exists, detail

    probe_url = base_url.rstrip("/") + "/models"
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    req = urllib.request.Request(probe_url, method="GET")
    try:
        with opener.open(req, timeout=0.6) as resp:
            if 200 <= resp.status < 400:
                return True, f"Connected to {base_url}"
    except (urllib.error.URLError, OSError, TimeoutError, ValueError):
        pass
    return False, f"No local server detected at {base_url}"


def create_app(settings: RuntimeSettings | None = None) -> FastAPI:
    runtime = settings or RuntimeSettings.from_env()
    db = GrowthDatabase(runtime.db_path)
    seed_sample_data(db)
    mentor_session = GrowthMentorSession(runtime, db)

    app = FastAPI(title="GrowthMentor API", version="0.1.0")
    app.add_middleware(
        CORSMiddleware,
        allow_origins=[
            "http://localhost:5173",
            "http://127.0.0.1:5173",
            "http://localhost:4173",
            "http://127.0.0.1:4173",
        ],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    @app.get("/api/health")
    def health() -> dict[str, Any]:
        provider, model_name, base_url, litert_path = resolve_effective_model_config(
            runtime, db
        )
        ready, detail = _probe_runtime(provider, base_url, litert_path)
        return {
            "status": "ok",
            "provider": provider,
            "model_name": model_name,
            "openai_base_url": base_url,
            "litert_model_path": litert_path,
            "model_ready": ready,
            "model_detail": detail,
            "conversation_id": db.get_setting("conversation_id") or None,
        }

    @app.get("/api/dashboard")
    def dashboard() -> dict[str, Any]:
        return db.get_dashboard_summary()

    @app.post("/api/skills")
    def create_skill(body: SkillCreate) -> dict[str, Any]:
        if db.get_skill_by_name(body.name):
            raise HTTPException(
                status_code=409, detail=f"Skill '{body.name}' already exists."
            )
        return db.create_skill(
            name=body.name,
            category=body.category,
            current_level=body.current_level,
            target_level=body.target_level,
            target_date=body.target_date,
            notes=body.notes,
            milestones=[m.model_dump() for m in body.milestones],
        )

    @app.patch("/api/skills/{skill_id}")
    def update_skill(skill_id: int, body: SkillUpdate) -> dict[str, Any]:
        try:
            return db.update_skill(skill_id, **body.model_dump(exclude_unset=True))
        except ValueError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc

    @app.delete("/api/skills/{skill_id}")
    def delete_skill(skill_id: int) -> dict[str, bool]:
        deleted = db.delete_skill(skill_id)
        if not deleted:
            raise HTTPException(status_code=404, detail="Skill not found.")
        return {"deleted": True}

    @app.post("/api/skills/{skill_id}/milestones")
    def add_milestone(skill_id: int, body: MilestoneCreate) -> dict[str, Any]:
        try:
            return db.add_milestone(
                skill_id=skill_id,
                title=body.title,
                phase=body.phase,
                description=body.description,
                estimated_hours=body.estimated_hours,
            )
        except ValueError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc

    @app.patch("/api/milestones/{milestone_id}")
    def toggle_milestone(milestone_id: int, body: MilestonePatch) -> dict[str, Any]:
        try:
            return db.set_milestone_completed(milestone_id, body.completed)
        except ValueError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc

    @app.delete("/api/milestones/{milestone_id}")
    def remove_milestone(milestone_id: int) -> dict[str, bool]:
        if not db.delete_milestone(milestone_id):
            raise HTTPException(status_code=404, detail="Milestone not found.")
        return {"deleted": True}

    @app.post("/api/practice")
    def log_practice(body: PracticeCreate) -> dict[str, Any]:
        try:
            return db.log_practice(**body.model_dump())
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @app.post("/api/notes")
    def create_note(body: NoteCreate) -> dict[str, Any]:
        return db.add_learning_note(**body.model_dump())

    @app.get("/api/settings")
    def get_settings() -> dict[str, Any]:
        provider, model_name, base_url, litert_path = resolve_effective_model_config(
            runtime, db
        )
        return {
            "provider": provider,
            "model_name": model_name,
            "openai_base_url": base_url,
            "litert_model_path": litert_path,
        }

    @app.put("/api/settings")
    def update_settings(body: RuntimeModelSettingsUpdate) -> dict[str, Any]:
        db.set_setting("model_provider", body.provider)
        db.set_setting("model_name", body.model_name.strip())
        db.set_setting("openai_base_url", body.openai_base_url.strip())
        db.set_setting("litert_model_path", body.litert_model_path.strip())
        return get_settings()

    @app.post("/api/seed")
    def reseed_demo(force: bool = False) -> dict[str, Any]:
        if force:
            db.reset_all_data()
        seeded = seed_sample_data(db)
        return {"seeded": seeded, "dashboard": db.get_dashboard_summary()}

    @app.post("/api/chat/stream")
    async def chat_stream(body: ChatRequest) -> StreamingResponse:
        if body.reset_conversation:
            db.set_setting("conversation_id", "")
            conv_id = None
        else:
            conv_id = body.conversation_id

        async def event_stream() -> AsyncIterator[str]:
            try:
                async for event in mentor_session.stream_reply(
                    body.message, conversation_id=conv_id
                ):
                    yield f"data: {json.dumps(event, ensure_ascii=False)}\n\n"
                yield f"data: {json.dumps({'type': 'done'})}\n\n"
            except Exception as exc:
                err_payload = {
                    "type": "error",
                    "error": (
                        f"Local AI runtime unavailable ({exc}). Check that Ollama, "
                        "LM Studio, or your LiteRT checkpoint is configured in Settings."
                    ),
                }
                yield f"data: {json.dumps(err_payload, ensure_ascii=False)}\n\n"

        return StreamingResponse(
            event_stream(),
            media_type="text/event-stream",
            headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
        )

    dist_dir = PROJECT_ROOT / "web" / "dist"
    if dist_dir.is_dir():
        assets_dir = dist_dir / "assets"
        if assets_dir.is_dir():
            app.mount("/assets", StaticFiles(directory=str(assets_dir)), name="assets")

        @app.get("/{full_path:path}", include_in_schema=False)
        def serve_spa(full_path: str) -> FileResponse:
            candidate = Path(dist_dir / full_path)
            if full_path and candidate.is_file():
                return FileResponse(candidate)
            return FileResponse(dist_dir / "index.html")

    return app


def main() -> None:
    settings = RuntimeSettings.from_env()
    app = create_app(settings)
    uvicorn.run(app, host=settings.host, port=settings.port)


if __name__ == "__main__":
    main()
