"""Penyimpanan riwayat percakapan Flight-Smart."""

import sqlite3
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional


DB_PATH = Path(__file__).resolve().parents[1] / "data" / "flight_smart.db"


def _connect() -> sqlite3.Connection:
    connection = sqlite3.connect(DB_PATH)
    connection.row_factory = sqlite3.Row
    return connection


def init_db() -> None:
    """Membuat database dan tabel riwayat chat bila belum tersedia."""
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    with _connect() as connection:
        connection.execute(
            """
            CREATE TABLE IF NOT EXISTS chat_history (
                id INTEGER PRIMARY KEY,
                session_id TEXT,
                sender TEXT,
                message TEXT,
                method_used TEXT,
                score REAL,
                timestamp TEXT
            )
            """
        )


def save_message(
    session_id: str,
    sender: str,
    message: str,
    method_used: Optional[str] = None,
    score: Optional[float] = None,
) -> None:
    """Menyimpan satu pesan chat."""
    timestamp = datetime.now(timezone.utc).isoformat()
    with _connect() as connection:
        connection.execute(
            """
            INSERT INTO chat_history
                (session_id, sender, message, method_used, score, timestamp)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (session_id, sender, message, method_used, score, timestamp),
        )


def get_history(session_id: str, limit: int = 50) -> List[Dict[str, Any]]:
    """Mengambil riwayat sesi dari yang paling lama ke yang paling baru."""
    limit = max(0, int(limit))
    with _connect() as connection:
        rows = connection.execute(
            """
            SELECT id, session_id, sender, message, method_used, score, timestamp
            FROM chat_history
            WHERE session_id = ?
            ORDER BY timestamp ASC, id ASC
            LIMIT ?
            """,
            (session_id, limit),
        ).fetchall()
    return [dict(row) for row in rows]


def clear_history(session_id: str) -> None:
    """Menghapus seluruh riwayat untuk satu sesi."""
    with _connect() as connection:
        connection.execute(
            "DELETE FROM chat_history WHERE session_id = ?",
            (session_id,),
        )
