import json
import sqlite3
from pathlib import Path


class Database:
    """Shared SQLite connection and the small set of operations Nova4 needs."""

    def __init__(self, path: str | Path):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.connection = sqlite3.connect(self.path)
        self.connection.row_factory = sqlite3.Row
        self.connection.execute("PRAGMA foreign_keys = ON")
        self._create_tables()

    def _create_tables(self):
        self.connection.executescript(
            """
            CREATE TABLE IF NOT EXISTS raw_journal_events (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                received_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                journal_timestamp TEXT,
                event_name TEXT NOT NULL,
                raw_json TEXT NOT NULL
            );

            CREATE INDEX IF NOT EXISTS idx_raw_journal_events_name
                ON raw_journal_events(event_name);

            CREATE INDEX IF NOT EXISTS idx_raw_journal_events_timestamp
                ON raw_journal_events(journal_timestamp);

            CREATE TABLE IF NOT EXISTS states (
                name TEXT PRIMARY KEY,
                data_json TEXT NOT NULL,
                updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
            );
            """
        )
        self.connection.commit()

    def save_raw_event(self, event: dict, raw_json: str) -> int:
        cursor = self.connection.execute(
            """
            INSERT INTO raw_journal_events
                (journal_timestamp, event_name, raw_json)
            VALUES (?, ?, ?)
            """,
            (
                event.get("timestamp"),
                event.get("event", "Unknown"),
                raw_json,
            ),
        )
        self.connection.commit()
        return cursor.lastrowid

    def load_state(self, name: str):
        row = self.connection.execute(
            "SELECT data_json FROM states WHERE name = ?", (name,)
        ).fetchone()
        return None if row is None else json.loads(row["data_json"])

    def save_state(self, name: str, data: dict):
        data_json = json.dumps(data, ensure_ascii=False, separators=(",", ":"))
        self.connection.execute(
            """
            INSERT INTO states (name, data_json, updated_at)
            VALUES (?, ?, CURRENT_TIMESTAMP)
            ON CONFLICT(name) DO UPDATE SET
                data_json = excluded.data_json,
                updated_at = CURRENT_TIMESTAMP
            """,
            (name, data_json),
        )
        self.connection.commit()

    def close(self):
        self.connection.close()
