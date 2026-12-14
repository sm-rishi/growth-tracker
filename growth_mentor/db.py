"""SQLite persistence layer for skills, roadmaps, practice logs, and notes."""

from __future__ import annotations

import sqlite3
from contextlib import contextmanager
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Iterator

DEFAULT_PHASES = ("Foundations", "Guided Practice", "Real-World Project", "Mastery")


def utc_now_iso() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat()


class GrowthDatabase:
    """Thread-safe SQLite repository for personal growth and skill tracking."""

    def __init__(self, db_path: Path | str) -> None:
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._init_schema()

    @contextmanager
    def _connect(self) -> Iterator[sqlite3.Connection]:
        conn = sqlite3.connect(str(self.db_path), check_same_thread=False)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON;")
        try:
            yield conn
            conn.commit()
        except Exception:
            conn.rollback()
            raise
        finally:
            conn.close()

    def _init_schema(self) -> None:
        with self._connect() as conn:
            conn.executescript(
                """
                CREATE TABLE IF NOT EXISTS skills (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    name TEXT NOT NULL UNIQUE COLLATE NOCASE,
                    category TEXT NOT NULL DEFAULT 'Technical',
                    current_level INTEGER NOT NULL DEFAULT 1 CHECK (current_level BETWEEN 1 AND 5),
                    target_level INTEGER NOT NULL DEFAULT 4 CHECK (target_level BETWEEN 1 AND 5),
                    target_date TEXT,
                    status TEXT NOT NULL DEFAULT 'active' CHECK (status IN ('active', 'paused', 'mastered')),
                    notes TEXT NOT NULL DEFAULT '',
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS milestones (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    skill_id INTEGER NOT NULL REFERENCES skills(id) ON DELETE CASCADE,
                    title TEXT NOT NULL,
                    phase TEXT NOT NULL DEFAULT 'Foundations',
                    description TEXT NOT NULL DEFAULT '',
                    estimated_hours REAL NOT NULL DEFAULT 2.0,
                    sort_order INTEGER NOT NULL DEFAULT 0,
                    completed INTEGER NOT NULL DEFAULT 0 CHECK (completed IN (0, 1)),
                    completed_at TEXT,
                    created_at TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS practice_logs (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    skill_id INTEGER NOT NULL REFERENCES skills(id) ON DELETE CASCADE,
                    milestone_id INTEGER REFERENCES milestones(id) ON DELETE SET NULL,
                    duration_minutes INTEGER NOT NULL CHECK (duration_minutes > 0),
                    focus_topic TEXT NOT NULL,
                    confidence INTEGER NOT NULL DEFAULT 3 CHECK (confidence BETWEEN 1 AND 5),
                    reflection TEXT NOT NULL DEFAULT '',
                    blockers TEXT NOT NULL DEFAULT '',
                    practiced_at TEXT NOT NULL,
                    created_at TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS learning_notes (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    skill_id INTEGER REFERENCES skills(id) ON DELETE CASCADE,
                    title TEXT NOT NULL,
                    content TEXT NOT NULL,
                    note_type TEXT NOT NULL DEFAULT 'insight' CHECK (note_type IN ('insight', 'resource', 'retrospective')),
                    created_at TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS app_settings (
                    key TEXT PRIMARY KEY,
                    value TEXT NOT NULL
                );
                """
            )

    # ------------------------------------------------------------------
    # Settings
    # ------------------------------------------------------------------
    def get_setting(self, key: str, default: str | None = None) -> str | None:
        with self._connect() as conn:
            row = conn.execute(
                "SELECT value FROM app_settings WHERE key = ?", (key,)
            ).fetchone()
            return row["value"] if row else default

    def set_setting(self, key: str, value: str) -> None:
        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO app_settings (key, value) VALUES (?, ?)
                ON CONFLICT(key) DO UPDATE SET value = excluded.value
                """,
                (key, value),
            )

    def get_all_settings(self) -> dict[str, str]:
        with self._connect() as conn:
            rows = conn.execute("SELECT key, value FROM app_settings").fetchall()
            return {row["key"]: row["value"] for row in rows}

    # ------------------------------------------------------------------
    # Skills & Roadmaps
    # ------------------------------------------------------------------
    def create_skill(
        self,
        name: str,
        category: str = "Technical",
        current_level: int = 1,
        target_level: int = 4,
        target_date: str | None = None,
        notes: str = "",
        milestones: list[dict[str, Any]] | None = None,
    ) -> dict[str, Any]:
        cleaned_name = name.strip()
        if not cleaned_name:
            raise ValueError("Skill name cannot be empty.")
        if not (1 <= current_level <= 5 and 1 <= target_level <= 5):
            raise ValueError("Skill levels must be between 1 and 5.")

        now = utc_now_iso()
        status = "mastered" if current_level >= target_level else "active"

        with self._connect() as conn:
            cursor = conn.execute(
                """
                INSERT INTO skills (
                    name, category, current_level, target_level,
                    target_date, status, notes, created_at, updated_at
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    cleaned_name,
                    category.strip() or "Technical",
                    current_level,
                    target_level,
                    target_date,
                    status,
                    notes.strip(),
                    now,
                    now,
                ),
            )
            skill_id = int(cursor.lastrowid)

            if milestones:
                for idx, item in enumerate(milestones):
                    conn.execute(
                        """
                        INSERT INTO milestones (
                            skill_id, title, phase, description,
                            estimated_hours, sort_order, completed, created_at
                        )
                        VALUES (?, ?, ?, ?, ?, ?, 0, ?)
                        """,
                        (
                            skill_id,
                            str(item["title"]).strip(),
                            str(item.get("phase") or "Foundations").strip(),
                            str(item.get("description") or "").strip(),
                            float(item.get("estimated_hours") or 2.0),
                            int(item.get("sort_order", idx)),
                            now,
                        ),
                    )

        skill = self.get_skill(skill_id)
        assert skill is not None
        return skill

    def get_skill(self, skill_id: int) -> dict[str, Any] | None:
        with self._connect() as conn:
            row = conn.execute(
                "SELECT * FROM skills WHERE id = ?", (skill_id,)
            ).fetchone()
            if not row:
                return None
            return self._hydrate_skill(conn, row)

    def get_skill_by_name(self, name: str) -> dict[str, Any] | None:
        with self._connect() as conn:
            row = conn.execute(
                "SELECT * FROM skills WHERE LOWER(name) = LOWER(?)",
                (name.strip(),),
            ).fetchone()
            if not row:
                return None
            return self._hydrate_skill(conn, row)

    def list_skills(self, status: str | None = None) -> list[dict[str, Any]]:
        with self._connect() as conn:
            if status:
                rows = conn.execute(
                    "SELECT * FROM skills WHERE status = ? ORDER BY updated_at DESC",
                    (status,),
                ).fetchall()
            else:
                rows = conn.execute(
                    "SELECT * FROM skills ORDER BY CASE status WHEN 'active' THEN 0 WHEN 'paused' THEN 1 ELSE 2 END, updated_at DESC"
                ).fetchall()
            return [self._hydrate_skill(conn, row) for row in rows]

    def update_skill(self, skill_id: int, **fields: Any) -> dict[str, Any]:
        allowed = {"name", "category", "current_level", "target_level", "target_date", "status", "notes"}
        updates = {k: v for k, v in fields.items() if k in allowed and v is not None}
        if not updates:
            existing = self.get_skill(skill_id)
            if not existing:
                raise ValueError(f"Skill {skill_id} not found.")
            return existing

        updates["updated_at"] = utc_now_iso()
        set_clause = ", ".join(f"{col} = ?" for col in updates)
        values = list(updates.values()) + [skill_id]

        with self._connect() as conn:
            cur = conn.execute(
                f"UPDATE skills SET {set_clause} WHERE id = ?", values
            )
            if cur.rowcount == 0:
                raise ValueError(f"Skill {skill_id} not found.")

        updated = self.get_skill(skill_id)
        assert updated is not None
        return updated

    def delete_skill(self, skill_id: int) -> bool:
        with self._connect() as conn:
            cur = conn.execute("DELETE FROM skills WHERE id = ?", (skill_id,))
            return cur.rowcount > 0

    def _hydrate_skill(
        self, conn: sqlite3.Connection, row: sqlite3.Row
    ) -> dict[str, Any]:
        skill = dict(row)
        milestones = [
            dict(m)
            for m in conn.execute(
                "SELECT * FROM milestones WHERE skill_id = ? ORDER BY sort_order ASC, id ASC",
                (skill["id"],),
            ).fetchall()
        ]
        for m in milestones:
            m["completed"] = bool(m["completed"])

        stats = conn.execute(
            """
            SELECT
                COALESCE(SUM(duration_minutes), 0) AS total_minutes,
                COUNT(*) AS session_count,
                AVG(confidence) AS avg_confidence,
                MAX(practiced_at) AS last_practiced_at
            FROM practice_logs
            WHERE skill_id = ?
            """,
            (skill["id"],),
        ).fetchone()

        total_ms = len(milestones)
        done_ms = sum(1 for m in milestones if m["completed"])
        skill["milestones"] = milestones
        skill["completed_milestones"] = done_ms
        skill["total_milestones"] = total_ms
        skill["completion_pct"] = round((done_ms / total_ms) * 100) if total_ms else 0
        skill["total_practice_minutes"] = int(stats["total_minutes"] or 0)
        skill["session_count"] = int(stats["session_count"] or 0)
        skill["avg_confidence"] = (
            round(float(stats["avg_confidence"]), 1)
            if stats["avg_confidence"] is not None
            else None
        )
        skill["last_practiced_at"] = stats["last_practiced_at"]
        return skill

    # ------------------------------------------------------------------
    # Milestones
    # ------------------------------------------------------------------
    def add_milestone(
        self,
        skill_id: int,
        title: str,
        phase: str = "Foundations",
        description: str = "",
        estimated_hours: float = 2.0,
    ) -> dict[str, Any]:
        cleaned_title = title.strip()
        if not cleaned_title:
            raise ValueError("Milestone title cannot be empty.")

        now = utc_now_iso()
        with self._connect() as conn:
            skill_exists = conn.execute(
                "SELECT 1 FROM skills WHERE id = ?", (skill_id,)
            ).fetchone()
            if not skill_exists:
                raise ValueError(f"Skill {skill_id} not found.")

            max_order = conn.execute(
                "SELECT COALESCE(MAX(sort_order), -1) FROM milestones WHERE skill_id = ?",
                (skill_id,),
            ).fetchone()[0]

            cur = conn.execute(
                """
                INSERT INTO milestones (
                    skill_id, title, phase, description,
                    estimated_hours, sort_order, completed, created_at
                )
                VALUES (?, ?, ?, ?, ?, ?, 0, ?)
                """,
                (
                    skill_id,
                    cleaned_title,
                    phase.strip() or "Foundations",
                    description.strip(),
                    max(0.25, float(estimated_hours)),
                    int(max_order) + 1,
                    now,
                ),
            )
            conn.execute(
                "UPDATE skills SET updated_at = ? WHERE id = ?", (now, skill_id)
            )
            row = conn.execute(
                "SELECT * FROM milestones WHERE id = ?", (cur.lastrowid,)
            ).fetchone()
            result = dict(row)
            result["completed"] = bool(result["completed"])
            return result

    def set_milestone_completed(
        self, milestone_id: int, completed: bool
    ) -> dict[str, Any]:
        now = utc_now_iso()
        completed_at = now if completed else None
        with self._connect() as conn:
            row = conn.execute(
                "SELECT skill_id FROM milestones WHERE id = ?", (milestone_id,)
            ).fetchone()
            if not row:
                raise ValueError(f"Milestone {milestone_id} not found.")

            conn.execute(
                "UPDATE milestones SET completed = ?, completed_at = ? WHERE id = ?",
                (1 if completed else 0, completed_at, milestone_id),
            )
            conn.execute(
                "UPDATE skills SET updated_at = ? WHERE id = ?",
                (now, row["skill_id"]),
            )
            updated = conn.execute(
                "SELECT * FROM milestones WHERE id = ?", (milestone_id,)
            ).fetchone()
            result = dict(updated)
            result["completed"] = bool(result["completed"])
            return result

    def delete_milestone(self, milestone_id: int) -> bool:
        with self._connect() as conn:
            cur = conn.execute("DELETE FROM milestones WHERE id = ?", (milestone_id,))
            return cur.rowcount > 0

    # ------------------------------------------------------------------
    # Practice Logs
    # ------------------------------------------------------------------
    def log_practice(
        self,
        skill_id: int,
        duration_minutes: int,
        focus_topic: str,
        confidence: int = 3,
        reflection: str = "",
        blockers: str = "",
        milestone_id: int | None = None,
        practiced_at: str | None = None,
    ) -> dict[str, Any]:
        if duration_minutes <= 0:
            raise ValueError("duration_minutes must be positive.")
        if not (1 <= confidence <= 5):
            raise ValueError("confidence must be between 1 and 5.")
        cleaned_topic = focus_topic.strip()
        if not cleaned_topic:
            raise ValueError("focus_topic cannot be empty.")

        now = utc_now_iso()
        practice_date = practiced_at or date.today().isoformat()

        with self._connect() as conn:
            skill_exists = conn.execute(
                "SELECT 1 FROM skills WHERE id = ?", (skill_id,)
            ).fetchone()
            if not skill_exists:
                raise ValueError(f"Skill {skill_id} not found.")

            cur = conn.execute(
                """
                INSERT INTO practice_logs (
                    skill_id, milestone_id, duration_minutes, focus_topic,
                    confidence, reflection, blockers, practiced_at, created_at
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    skill_id,
                    milestone_id,
                    int(duration_minutes),
                    cleaned_topic,
                    int(confidence),
                    reflection.strip(),
                    blockers.strip(),
                    practice_date,
                    now,
                ),
            )
            conn.execute(
                "UPDATE skills SET updated_at = ? WHERE id = ?", (now, skill_id)
            )
            row = conn.execute(
                """
                SELECT p.*, s.name AS skill_name
                FROM practice_logs p
                JOIN skills s ON s.id = p.skill_id
                WHERE p.id = ?
                """,
                (cur.lastrowid,),
            ).fetchone()
            return dict(row)

    def list_practice_logs(
        self, skill_id: int | None = None, limit: int = 50
    ) -> list[dict[str, Any]]:
        with self._connect() as conn:
            if skill_id is not None:
                rows = conn.execute(
                    """
                    SELECT p.*, s.name AS skill_name
                    FROM practice_logs p
                    JOIN skills s ON s.id = p.skill_id
                    WHERE p.skill_id = ?
                    ORDER BY p.practiced_at DESC, p.id DESC
                    LIMIT ?
                    """,
                    (skill_id, limit),
                ).fetchall()
            else:
                rows = conn.execute(
                    """
                    SELECT p.*, s.name AS skill_name
                    FROM practice_logs p
                    JOIN skills s ON s.id = p.skill_id
                    ORDER BY p.practiced_at DESC, p.id DESC
                    LIMIT ?
                    """,
                    (limit,),
                ).fetchall()
            return [dict(r) for r in rows]

    # ------------------------------------------------------------------
    # Learning Notes
    # ------------------------------------------------------------------
    def add_learning_note(
        self,
        title: str,
        content: str,
        skill_id: int | None = None,
        note_type: str = "insight",
    ) -> dict[str, Any]:
        if note_type not in {"insight", "resource", "retrospective"}:
            note_type = "insight"
        now = utc_now_iso()
        with self._connect() as conn:
            cur = conn.execute(
                """
                INSERT INTO learning_notes (skill_id, title, content, note_type, created_at)
                VALUES (?, ?, ?, ?, ?)
                """,
                (skill_id, title.strip(), content.strip(), note_type, now),
            )
            row = conn.execute(
                """
                SELECT n.*, s.name AS skill_name
                FROM learning_notes n
                LEFT JOIN skills s ON s.id = n.skill_id
                WHERE n.id = ?
                """,
                (cur.lastrowid,),
            ).fetchone()
            return dict(row)

    def list_learning_notes(
        self, skill_id: int | None = None, limit: int = 30
    ) -> list[dict[str, Any]]:
        with self._connect() as conn:
            if skill_id is not None:
                rows = conn.execute(
                    """
                    SELECT n.*, s.name AS skill_name
                    FROM learning_notes n
                    LEFT JOIN skills s ON s.id = n.skill_id
                    WHERE n.skill_id = ?
                    ORDER BY n.id DESC
                    LIMIT ?
                    """,
                    (skill_id, limit),
                ).fetchall()
            else:
                rows = conn.execute(
                    """
                    SELECT n.*, s.name AS skill_name
                    FROM learning_notes n
                    LEFT JOIN skills s ON s.id = n.skill_id
                    ORDER BY n.id DESC
                    LIMIT ?
                    """,
                    (limit,),
                ).fetchall()
            return [dict(r) for r in rows]

    # ------------------------------------------------------------------
    # Dashboard Analytics & Recommendations
    # ------------------------------------------------------------------
    def get_dashboard_summary(self, reference_date: date | None = None) -> dict[str, Any]:
        today = reference_date or date.today()
        week_start = (today - timedelta(days=6)).isoformat()

        skills = self.list_skills()
        recent_logs = self.list_practice_logs(limit=15)
        notes = self.list_learning_notes(limit=10)

        with self._connect() as conn:
            totals = conn.execute(
                """
                SELECT
                    COALESCE(SUM(duration_minutes), 0) AS total_minutes,
                    COALESCE(SUM(CASE WHEN substr(practiced_at, 1, 10) >= ? THEN duration_minutes ELSE 0 END), 0) AS weekly_minutes
                FROM practice_logs
                """,
                (week_start,),
            ).fetchone()

            date_rows = conn.execute(
                "SELECT DISTINCT substr(practiced_at, 1, 10) AS d FROM practice_logs ORDER BY d DESC"
            ).fetchall()

        practiced_dates = {
            date.fromisoformat(r["d"])
            for r in date_rows
            if r["d"]
        }
        streak = self._compute_streak(practiced_dates, today)

        total_milestones = sum(s["total_milestones"] for s in skills)
        completed_milestones = sum(s["completed_milestones"] for s in skills)

        return {
            "total_skills": len(skills),
            "active_skills": sum(1 for s in skills if s["status"] == "active"),
            "mastered_skills": sum(1 for s in skills if s["status"] == "mastered"),
            "total_practice_minutes": int(totals["total_minutes"] or 0),
            "weekly_practice_minutes": int(totals["weekly_minutes"] or 0),
            "current_streak_days": streak,
            "completed_milestones": completed_milestones,
            "total_milestones": total_milestones,
            "skills": skills,
            "recent_logs": recent_logs,
            "recent_notes": notes,
        }

    @staticmethod
    def _compute_streak(practiced_dates: set[date], today: date) -> int:
        if not practiced_dates:
            return 0
        cursor = today if today in practiced_dates else today - timedelta(days=1)
        if cursor not in practiced_dates:
            return 0
        streak = 0
        while cursor in practiced_dates:
            streak += 1
            cursor -= timedelta(days=1)
        return streak

    def reset_all_data(self) -> None:
        with self._connect() as conn:
            conn.executescript(
                """
                DELETE FROM learning_notes;
                DELETE FROM practice_logs;
                DELETE FROM milestones;
                DELETE FROM skills;
                """
            )
