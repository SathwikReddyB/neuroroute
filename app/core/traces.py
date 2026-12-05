"""SQLite persistence for NeuroRoute execution traces."""

from __future__ import annotations

import sqlite3
from pathlib import Path

from app.core.models import Trace


_SCHEMA_SQL = """
CREATE TABLE IF NOT EXISTS traces (
    trace_id TEXT PRIMARY KEY,
    created_at TEXT NOT NULL,
    query_id TEXT NOT NULL,
    task_type TEXT NOT NULL,
    budget TEXT NOT NULL,
    stop_reason TEXT NOT NULL,
    final_confidence REAL NOT NULL,
    low_confidence INTEGER NOT NULL,
    has_errors INTEGER NOT NULL,
    total_latency_ms REAL NOT NULL,
    total_load_duration_ms REAL NOT NULL,
    total_inference_latency_ms REAL NOT NULL,
    total_cost_units_estimate REAL NOT NULL,
    trace_json TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_traces_created_at ON traces(created_at DESC);
"""


class TraceStore:
    """Lightweight SQLite-backed store for Trace objects."""

    def __init__(self, db_path: str | Path = "traces.db") -> None:
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        with self._connect() as conn:
            conn.executescript(_SCHEMA_SQL)

    def _connect(self) -> sqlite3.Connection:
        return sqlite3.connect(self.db_path)

    def save(self, trace: Trace) -> None:
        """Insert or replace a Trace record."""
        payload = trace.model_dump_json()
        with self._connect() as conn:
            conn.execute(
                """
                INSERT OR REPLACE INTO traces (
                    trace_id, created_at, query_id, task_type, budget, stop_reason,
                    final_confidence, low_confidence, has_errors, total_latency_ms,
                    total_load_duration_ms, total_inference_latency_ms,
                    total_cost_units_estimate, trace_json
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    trace.trace_id,
                    trace.created_at,
                    trace.query.query_id,
                    trace.estimate.task_type.value,
                    trace.query.budget.value,
                    trace.stop_reason.value,
                    trace.final_confidence,
                    int(trace.low_confidence),
                    int(trace.has_errors),
                    trace.total_latency_ms,
                    trace.total_load_duration_ms,
                    trace.total_inference_latency_ms,
                    trace.total_cost_units_estimate,
                    payload,
                ),
            )

    def get(self, trace_id: str) -> Trace | None:
        """Load a single Trace by trace_id."""
        with self._connect() as conn:
            row = conn.execute(
                "SELECT trace_json FROM traces WHERE trace_id = ?",
                (trace_id,),
            ).fetchone()
        if row is None:
            return None
        return Trace.model_validate_json(row[0])

    def list_recent(self, limit: int = 50) -> list[Trace]:
        """Return the most recent Trace objects ordered newest first."""
        with self._connect() as conn:
            rows = conn.execute(
                "SELECT trace_json FROM traces ORDER BY created_at DESC LIMIT ?",
                (limit,),
            ).fetchall()
        return [Trace.model_validate_json(row[0]) for row in rows]

    def clear(self) -> None:
        """Delete all stored traces."""
        with self._connect() as conn:
            conn.execute("DELETE FROM traces")
