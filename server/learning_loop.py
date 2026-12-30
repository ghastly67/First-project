"""Evidence-based feedback loop. It proposes changes; it never rewrites executable code."""
from __future__ import annotations

import json
import os
import sqlite3
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

DB_PATH = Path(os.getenv("ORION_DB_PATH", "orion.sqlite3"))


def _connect() -> sqlite3.Connection:
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    connection = sqlite3.connect(DB_PATH)
    connection.row_factory = sqlite3.Row
    return connection


def init_db() -> None:
    with _connect() as db:
        db.executescript(
            """
            CREATE TABLE IF NOT EXISTS tasks (
                task_id TEXT PRIMARY KEY,
                transcript TEXT NOT NULL,
                response TEXT NOT NULL,
                created_at TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS feedback (
                feedback_id TEXT PRIMARY KEY,
                task_id TEXT NOT NULL,
                rating INTEGER NOT NULL CHECK(rating BETWEEN 1 AND 5),
                correction TEXT NOT NULL DEFAULT '',
                created_at TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS candidates (
                candidate_id TEXT PRIMARY KEY,
                proposal TEXT NOT NULL,
                evidence_json TEXT NOT NULL,
                status TEXT NOT NULL DEFAULT 'proposed',
                created_at TEXT NOT NULL
            );
            """
        )


def record_task(transcript: str, response: str) -> str:
    task_id = str(uuid.uuid4())
    with _connect() as db:
        db.execute(
            "INSERT INTO tasks(task_id, transcript, response, created_at) VALUES (?, ?, ?, ?)",
            (task_id, transcript[:4000], response[:8000], datetime.now(timezone.utc).isoformat()),
        )
    return task_id


def record_feedback(task_id: str, rating: int, correction: str = "") -> None:
    if not 1 <= rating <= 5:
        raise ValueError("rating must be between 1 and 5")
    with _connect() as db:
        exists = db.execute("SELECT 1 FROM tasks WHERE task_id = ?", (task_id,)).fetchone()
        if not exists:
            raise ValueError("unknown task_id")
        db.execute(
            "INSERT INTO feedback(feedback_id, task_id, rating, correction, created_at) VALUES (?, ?, ?, ?, ?)",
            (str(uuid.uuid4()), task_id, rating, correction[:4000], datetime.now(timezone.utc).isoformat()),
        )


def propose_improvement(limit: int = 50) -> dict[str, Any]:
    """Create a reviewable proposal from recent low-rated feedback."""
    with _connect() as db:
        rows = db.execute(
            """
            SELECT f.rating, f.correction, t.transcript, t.response
            FROM feedback f JOIN tasks t ON t.task_id = f.task_id
            ORDER BY f.created_at DESC LIMIT ?
            """,
            (max(1, min(limit, 200)),),
        ).fetchall()

    if not rows:
        return {
            "status": "insufficient_data",
            "proposal": "Collect a few task ratings before proposing a change.",
            "evidence_count": 0,
        }

    low = [row for row in rows if row["rating"] <= 3]
    corrections = [row["correction"].strip() for row in low if row["correction"].strip()]
    if not low:
        proposal = "No broad weakness detected. Keep the current instruction set and continue testing."
    elif corrections:
        examples = [item[:180] for item in corrections[:5]]
        proposal = (
            "Candidate improvement: address the recurring user corrections below. "
            "Convert these into explicit response checks, then run the regression suite. "
            "Do not promote this candidate until a reviewer approves it. "
            + " | ".join(examples)
        )
    else:
        proposal = (
            "Candidate improvement: inspect the low-rated tasks for missing context, unsupported claims, "
            "or incomplete task execution. Add one targeted regression test per recurring failure."
        )

    evidence = {
        "feedback_count": len(rows),
        "low_rated_count": len(low),
        "average_rating": round(sum(row["rating"] for row in rows) / len(rows), 2),
    }
    candidate_id = str(uuid.uuid4())
    with _connect() as db:
        db.execute(
            "INSERT INTO candidates(candidate_id, proposal, evidence_json, created_at) VALUES (?, ?, ?, ?)",
            (candidate_id, proposal, json.dumps(evidence), datetime.now(timezone.utc).isoformat()),
        )
    return {
        "status": "proposed",
        "candidate_id": candidate_id,
        "proposal": proposal,
        "evidence": evidence,
        "promotion": "blocked_pending_tests_and_human_approval",
    }


def latest_metrics() -> dict[str, Any]:
    with _connect() as db:
        task_count = db.execute("SELECT COUNT(*) AS n FROM tasks").fetchone()["n"]
        feedback = db.execute("SELECT COUNT(*) AS n, AVG(rating) AS avg FROM feedback").fetchone()
        pending = db.execute("SELECT COUNT(*) AS n FROM candidates WHERE status = 'proposed'").fetchone()["n"]
    average = feedback["avg"]
    return {
        "tasks": task_count,
        "feedback": feedback["n"],
        "average_rating": round(average, 2) if average is not None else None,
        "pending_candidates": pending,
    }
