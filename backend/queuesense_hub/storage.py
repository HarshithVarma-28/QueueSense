"""SQLite telemetry persistence for historical queue & throughput analytics."""

from __future__ import annotations

import sqlite3
from collections.abc import Iterator
from contextlib import closing, contextmanager
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from .models import LaneState


class TelemetryStore:
    """Thread-safe lightweight SQLite store for QueueSense lane history."""

    def __init__(self, db_path: str | Path = "queuesense_telemetry.db") -> None:
        self.db_path = str(db_path)
        self._init_schema()

    @contextmanager
    def _connect(self) -> Iterator[sqlite3.Connection]:
        with closing(sqlite3.connect(self.db_path, check_same_thread=False)) as conn:
            conn.row_factory = sqlite3.Row
            with conn:
                yield conn

    def _init_schema(self) -> None:
        with self._connect() as conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS lane_history (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    recorded_at TEXT NOT NULL,
                    lane_id TEXT NOT NULL,
                    queue_count INTEGER NOT NULL,
                    avg_billing_min REAL NOT NULL,
                    estimated_wait_min REAL NOT NULL,
                    status_band TEXT NOT NULL,
                    total_served INTEGER NOT NULL
                )
                """
            )
            conn.execute(
                "CREATE INDEX IF NOT EXISTS idx_lane_history_time ON lane_history (recorded_at DESC)"
            )

    def record_snapshot(self, lanes: list[LaneState]) -> None:
        now_iso = datetime.now(UTC).isoformat()
        rows = [
            (
                now_iso,
                lane.lane_id,
                lane.queue_count,
                lane.avg_billing_min,
                lane.estimated_wait_min,
                lane.status_band.value,
                lane.total_served,
            )
            for lane in lanes
        ]
        if not rows:
            return
        with self._connect() as conn:
            conn.executemany(
                """
                INSERT INTO lane_history (
                    recorded_at, lane_id, queue_count, avg_billing_min,
                    estimated_wait_min, status_band, total_served
                ) VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                rows,
            )

    def fetch_recent_history(self, limit: int = 80) -> list[dict[str, Any]]:
        with self._connect() as conn:
            rows = conn.execute(
                """
                SELECT recorded_at, lane_id, queue_count, avg_billing_min,
                       estimated_wait_min, status_band, total_served
                FROM lane_history
                ORDER BY id DESC
                LIMIT ?
                """,
                (limit,),
            ).fetchall()
        return [dict(r) for r in reversed(rows)]
