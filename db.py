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
                last_sent_at DATETIME,
                CHECK(IIF(type = 'bookmark', link IS NOT NULL, 1))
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

def add_item(item_type: str, content: str, link: str | None = None, energy_level: str = "low") -> int:
    with closing(connect()) as conn, conn:
        cur = conn.execute("""
            INSERT INTO items (type, content, link, energy_level)
            VALUES (?, ?, ?, ?)
            """,
            (item_type, content, link, energy_level),
        )

        conn.execute("""
            INSERT INTO events (item_id, action)
            VALUES (?, ?)
            """,
            (cur.lastrowid, "added"),
        )

        return cur.lastrowid

def list_items(item_type: str | None = None) -> list[dict]:
    query = "SELECT * FROM items WHERE status = 'active'"
    parameters = []
    if item_type:
        parameters.append(item_type)
        query += " AND type = ?"
    query += " ORDER BY id"
    with closing(connect()) as conn:
        rows = conn.execute(query, parameters).fetchall()
        return [dict(row) for row in rows]


def mark_done(item_id: int) -> bool:
    with closing(connect()) as conn, conn:
        cur = conn.execute("""
            UPDATE items
            SET status = 'done',
                completed_at = CURRENT_TIMESTAMP
            WHERE
                id = ?
                AND status = 'active'
            """,
            (item_id,),
        )

        result = cur.rowcount > 0

        if result:
            conn.execute("""
                INSERT INTO events (item_id, action)
                VALUES (?, ?)
                """,
                (item_id, 'done'),
            )

        return result


if __name__ == "__main__":
    init_db()
