import sqlite3
import unittest
from contextlib import closing
from pathlib import Path

import db

DB_TEST_PATH = Path(__file__).with_name("test_nudge.db")
db.DB_PATH = DB_TEST_PATH

class TestDB(unittest.TestCase):

    def setUp(self):
        DB_TEST_PATH.unlink(missing_ok=True)
        db.init_db()

    def fetch_item(self, item_id: int):
        with closing(db.connect()) as conn, conn:
            row = conn.execute("""
                SELECT * FROM items
                WHERE id = ?
                """,
                (item_id,)
            ).fetchone()
            return row

    def fetch_event(self, item_id: int):
        with closing(db.connect()) as conn, conn:
            rows = conn.execute("""
                SELECT * FROM events
                WHERE item_id = ?
                """,
                (item_id,)
            ).fetchall()
            return rows

    def test_add_task(self):
        item_type = "task"
        content = "Send email to Bob"
        item_id = db.add_item(item_type, content)
        self.assertIsNotNone(item_id)
        row = self.fetch_item(item_id)
        self.assertEqual(row["type"], item_type)
        self.assertEqual(row["content"], content)
        self.assertIsNone(row["link"])
        self.assertEqual(row["energy_level"], "low")
        self.assertEqual(row["status"], "active")
        rows_event = self.fetch_event(item_id)
        self.assertEqual(len(rows_event), 1)
        self.assertEqual(rows_event[0]["action"], "added")

    def test_add_bookmark(self):
        item_type = "bookmark"
        content = "google site"
        link = "https://www.google.com/"
        energy_level = "high"
        item_id = db.add_item(item_type, content, link, energy_level)
        row = self.fetch_item(item_id)
        self.assertEqual(row["type"], item_type)
        self.assertEqual(row["content"], content)
        self.assertEqual(row["link"], link)
        self.assertEqual(row["energy_level"], energy_level)
        self.assertEqual(row["status"], "active")
        rows_event = self.fetch_event(item_id)
        self.assertEqual(len(rows_event), 1)
        self.assertEqual(rows_event[0]["action"], "added")

    def test_add_bookmark_no_link(self):
        item_type = "bookmark"
        content = "google site"
        self.assertRaises(sqlite3.IntegrityError, db.add_item, item_type, content)

    def test_mark_done(self):
        item_id = db.add_item("task", "Do laundry")
        db.mark_done(item_id)
        item = self.fetch_item(item_id)
        self.assertEqual(item["status"], "done")
        events = self.fetch_event(item_id)
        self.assertEqual(len(events), 2)
        self.assertEqual(events[0]["action"], "added")
        self.assertEqual(events[1]["action"], "done")

    def test_mark_done_2(self):
        item_id = db.add_item("task", "Do laundry")
        db.mark_done(item_id)
        self.assertEqual(db.mark_done(item_id), False)

    def test_list_items(self):
        item_id_1 = db.add_item("task", "Do laundry", energy_level="high")
        item_id_2 = db.add_item("task", "Send email")
        item_id_3 = db.add_item("bookmark", "google site", "https://www.google.com/")
        items = db.list_items()
        self.assertEqual(item_id_1, items[0]["id"])
        self.assertEqual(item_id_2, items[1]["id"])
        self.assertEqual(item_id_3, items[2]["id"])

    def test_list_items_2(self):
        item_id_1 = db.add_item("task", "Do laundry", energy_level="high")
        item_id_2 = db.add_item("task", "Send email")
        db.mark_done(item_id_1)
        item_id_3 = db.add_item("bookmark", "google site", "https://www.google.com/")
        items = db.list_items()
        self.assertEqual(item_id_2, items[0]["id"])
        self.assertEqual(item_id_3, items[1]["id"])

if __name__ == "__main__":
    unittest.main()
