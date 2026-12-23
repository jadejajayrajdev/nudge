import sqlite3
from contextlib import closing
from pathlib import Path

DB_PATH = Path(__file__).with_name("nudge.db")

def connect():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn

def init_db():
    with closing(connect()) as conn, conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS items (
                id INTEGER PRIMARY KEY,
                type TEXT NOT NULL
                    CHECK(type IN ('task', 'bookmark')),
                content TEXT NOT NULL,
                link TEXT,
                energy_level TEXT NOT NULL DEFAULT 'low'
                    CHECK (energy_level IN ('low', 'high')),
                status TEXT NOT NULL DEFAULT 'active'
                    CHECK (status IN ('active', 'done', 'archived')),
                snooze_count INTEGER NOT NULL DEFAULT 0,
                snoozed_until DATETIME,
                created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
                completed_at DATETIME,
                last_sent_at DATETIME
            )
            """
        )

        conn.execute("""
            CREATE TABLE IF NOT EXISTS events (
                id INTEGER PRIMARY KEY,
                item_id INTEGER NOT NULL,
                action TEXT NOT NULL
                    CHECK (action IN ('added', 'sent', 'archived', 'snoozed', 'done')),
                timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
                CONSTRAINT fk_items FOREIGN KEY (item_id) REFERENCES items(id)
            )
            """
        )

if __name__ == "__main__":
    init_db()
