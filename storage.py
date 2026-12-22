"""
Persistence Layer: SQLite-backed storage for users, sessions, password resets, and per-user trips.
"""

from datetime import datetime, timezone
import json
import os
from pathlib import Path
import sqlite3
import time
from typing import Any, Dict, List, Optional
import uuid


def _get_db_path() -> Path:
    custom = os.environ.get("DB_PATH")
    if custom:
        return Path(custom)
    return Path(__file__).parent / "travel_planner.db"


def _utc_now_str() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M")


def _get_conn() -> sqlite3.Connection:
    conn = sqlite3.connect(_get_db_path())
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def init_db() -> None:
    """Initializes database tables and applies idempotent schema migrations."""
    with _get_conn() as conn:
        conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS users (
                id TEXT PRIMARY KEY,
                email TEXT UNIQUE NOT NULL,
                name TEXT NOT NULL DEFAULT '',
                password_hash TEXT NOT NULL,
                created_at TEXT NOT NULL
            );
            CREATE INDEX IF NOT EXISTS idx_users_email ON users(email);

            CREATE TABLE IF NOT EXISTS sessions (
                id TEXT PRIMARY KEY,
                user_id TEXT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
                token_hash TEXT UNIQUE NOT NULL,
                csrf_token TEXT NOT NULL,
                expires_at INTEGER NOT NULL,
                created_at TEXT NOT NULL
            );
            CREATE INDEX IF NOT EXISTS idx_sessions_token_hash ON sessions(token_hash);
            CREATE INDEX IF NOT EXISTS idx_sessions_user_id ON sessions(user_id);

            CREATE TABLE IF NOT EXISTS password_resets (
                id TEXT PRIMARY KEY,
                user_id TEXT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
                token_hash TEXT UNIQUE NOT NULL,
                expires_at INTEGER NOT NULL,
                used_at INTEGER
            );
            CREATE INDEX IF NOT EXISTS idx_password_resets_token_hash ON password_resets(token_hash);

            CREATE TABLE IF NOT EXISTS trips (
                id TEXT PRIMARY KEY,
                user_id TEXT REFERENCES users(id) ON DELETE CASCADE,
                title TEXT NOT NULL,
                destination TEXT NOT NULL,
                start_city TEXT NOT NULL,
                days INTEGER NOT NULL,
                travellers INTEGER NOT NULL,
                total_cost REAL NOT NULL,
                saved_at TEXT NOT NULL,
                trip_json TEXT NOT NULL
            );
            """
        )

        # Migrate legacy trips table if user_id column is missing
        cols = [row["name"] for row in conn.execute("PRAGMA table_info(trips)").fetchall()]
        if "user_id" not in cols:
            conn.execute("ALTER TABLE trips ADD COLUMN user_id TEXT REFERENCES users(id) ON DELETE CASCADE")

        conn.execute("CREATE INDEX IF NOT EXISTS idx_trips_user_id ON trips(user_id)")
        conn.commit()


# ---------------------------------------------------------------------------
# User & Auth Persistence
# ---------------------------------------------------------------------------

def create_user(email: str, name: str, password_hash: str) -> Optional[Dict[str, Any]]:
    """Creates a new user. Returns None if email already exists."""
    user_id = str(uuid.uuid4())
    created_at = _utc_now_str()
    try:
        with _get_conn() as conn:
            conn.execute(
                """
                INSERT INTO users (id, email, name, password_hash, created_at)
                VALUES (?, ?, ?, ?, ?)
                """,
                (user_id, email, name, password_hash, created_at),
            )
            conn.commit()
    except sqlite3.IntegrityError:
        return None
    return {
        "id": user_id,
        "email": email,
        "name": name,
        "created_at": created_at,
    }


def get_user_by_email_for_auth(email: str) -> Optional[Dict[str, Any]]:
    """Internal auth lookup including password_hash. Never expose directly in API responses."""
    with _get_conn() as conn:
        row = conn.execute(
            "SELECT id, email, name, password_hash, created_at FROM users WHERE email = ?",
            (email,),
        ).fetchone()
    return dict(row) if row else None


def get_user_by_id(user_id: str) -> Optional[Dict[str, Any]]:
    """Returns safe public user profile without password_hash."""
    with _get_conn() as conn:
        row = conn.execute(
            "SELECT id, email, name, created_at FROM users WHERE id = ?",
            (user_id,),
        ).fetchone()
    return dict(row) if row else None


def delete_user_and_data(user_id: str) -> bool:
    """Deletes a user and all associated sessions, resets, and saved trips."""
    with _get_conn() as conn:
        conn.execute("DELETE FROM sessions WHERE user_id = ?", (user_id,))
        conn.execute("DELETE FROM password_resets WHERE user_id = ?", (user_id,))
        conn.execute("DELETE FROM trips WHERE user_id = ?", (user_id,))
        cur = conn.execute("DELETE FROM users WHERE id = ?", (user_id,))
        conn.commit()
        return cur.rowcount > 0


# ---------------------------------------------------------------------------
# Session Persistence
# ---------------------------------------------------------------------------

def create_session(user_id: str, token_hash: str, csrf_token: str, expires_at: int) -> str:
    session_id = str(uuid.uuid4())
    created_at = _utc_now_str()
    with _get_conn() as conn:
        conn.execute(
            """
            INSERT INTO sessions (id, user_id, token_hash, csrf_token, expires_at, created_at)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (session_id, user_id, token_hash, csrf_token, expires_at, created_at),
        )
        conn.commit()
    return session_id


def get_session_by_token_hash(token_hash: str) -> Optional[Dict[str, Any]]:
    """Returns active session + safe user info, or None if missing/expired."""
    now = int(time.time())
    with _get_conn() as conn:
        row = conn.execute(
            """
            SELECT s.id AS session_id, s.user_id, s.csrf_token, s.expires_at,
                   u.email, u.name, u.created_at
            FROM sessions s
            JOIN users u ON u.id = s.user_id
            WHERE s.token_hash = ?
            """,
            (token_hash,),
        ).fetchone()
        if not row:
            return None
        if int(row["expires_at"]) <= now:
            conn.execute("DELETE FROM sessions WHERE id = ?", (row["session_id"],))
            conn.commit()
            return None
        return dict(row)


def delete_session_by_token_hash(token_hash: str) -> None:
    with _get_conn() as conn:
        conn.execute("DELETE FROM sessions WHERE token_hash = ?", (token_hash,))
        conn.commit()


# ---------------------------------------------------------------------------
# Password Reset Persistence
# ---------------------------------------------------------------------------

def create_password_reset(user_id: str, token_hash: str, expires_at: int) -> None:
    reset_id = str(uuid.uuid4())
    with _get_conn() as conn:
        conn.execute(
            """
            INSERT INTO password_resets (id, user_id, token_hash, expires_at, used_at)
            VALUES (?, ?, ?, ?, NULL)
            """,
            (reset_id, user_id, token_hash, expires_at),
        )
        conn.commit()


def consume_password_reset(token_hash: str, new_password_hash: str) -> bool:
    """Validates reset token, updates password, marks token used, and revokes sessions."""
    now = int(time.time())
    with _get_conn() as conn:
        row = conn.execute(
            """
            SELECT id, user_id, expires_at, used_at
            FROM password_resets
            WHERE token_hash = ?
            """,
            (token_hash,),
        ).fetchone()
        if not row or row["used_at"] is not None or int(row["expires_at"]) <= now:
            return False

        conn.execute(
            "UPDATE users SET password_hash = ? WHERE id = ?",
            (new_password_hash, row["user_id"]),
        )
        conn.execute(
            "UPDATE password_resets SET used_at = ? WHERE id = ?",
            (now, row["id"]),
        )
        conn.execute("DELETE FROM sessions WHERE user_id = ?", (row["user_id"],))
        conn.commit()
        return True


# ---------------------------------------------------------------------------
# Per-User Trip Persistence
# ---------------------------------------------------------------------------

def save_trip(trip_data: Dict[str, Any], user_id: str, title: str = "") -> Dict[str, Any]:
    """Saves a generated trip itinerary to SQLite scoped to user_id."""
    if not user_id:
        raise ValueError("user_id is required to save a trip")

    trip_id = str(uuid.uuid4())[:12]
    dest = str(trip_data.get("destination", "Trip"))[:80]
    start_city = str(trip_data.get("start_city", ""))[:80]
    days = max(1, min(14, int(trip_data.get("days", 3))))
    travellers = max(1, min(20, int(trip_data.get("travellers", 1))))
    total_cost = float(trip_data.get("budget", {}).get("breakdown", {}).get("total", 0))
    saved_at = _utc_now_str()
    clean_title = (title or "").strip()[:120]
    final_title = clean_title or f"{days}-Day {dest} Trip"

    with _get_conn() as conn:
        conn.execute(
            """
            INSERT INTO trips (id, user_id, title, destination, start_city, days, travellers, total_cost, saved_at, trip_json)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                trip_id,
                user_id,
                final_title,
                dest,
                start_city,
                days,
                travellers,
                total_cost,
                saved_at,
                json.dumps(trip_data),
            ),
        )
        conn.commit()

    return {
        "id": trip_id,
        "title": final_title,
        "saved_at": saved_at,
        "destination": dest,
        "days": days,
    }


def list_trips(user_id: str) -> List[Dict[str, Any]]:
    """Lists saved trips belonging strictly to user_id, newest first."""
    if not user_id:
        return []
    with _get_conn() as conn:
        rows = conn.execute(
            """
            SELECT id, title, destination, start_city, days, travellers, total_cost, saved_at
            FROM trips
            WHERE user_id = ?
            ORDER BY saved_at DESC, rowid DESC
            """,
            (user_id,),
        ).fetchall()
    return [dict(row) for row in rows]


def load_trip(trip_id: str, user_id: str) -> Optional[Dict[str, Any]]:
    """Loads a saved trip by ID only if it belongs to user_id."""
    if not user_id:
        return None
    with _get_conn() as conn:
        row = conn.execute(
            "SELECT id, title, saved_at, trip_json FROM trips WHERE id = ? AND user_id = ?",
            (trip_id, user_id),
        ).fetchone()
    if not row:
        return None
    return {
        "id": row["id"],
        "title": row["title"],
        "saved_at": row["saved_at"],
        "trip": json.loads(row["trip_json"]),
    }


def delete_trip(trip_id: str, user_id: str) -> bool:
    """Deletes a saved trip by ID only if it belongs to user_id."""
    if not user_id:
        return False
    with _get_conn() as conn:
        cur = conn.execute(
            "DELETE FROM trips WHERE id = ? AND user_id = ?",
            (trip_id, user_id),
        )
        conn.commit()
        return cur.rowcount > 0
