# database.py
# Same as Project 3 — no changes needed for deployment.

import sqlite3
import os

DB_PATH = os.path.join(os.path.dirname(__file__), "urls.db")


def get_connection():
    """Opens and returns a connection to the SQLite database."""
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    """Creates the urls table if it doesn't already exist."""
    conn = get_connection()

    conn.execute("""
        CREATE TABLE IF NOT EXISTS urls (
            id            INTEGER PRIMARY KEY AUTOINCREMENT,
            original_url  TEXT    NOT NULL,
            short_code    TEXT    NOT NULL UNIQUE,
            hit_count     INTEGER NOT NULL DEFAULT 0,
            created_at    TEXT    NOT NULL
        )
    """)

    conn.commit()
    conn.close()


# This is called by Gunicorn before starting the server.
# Gunicorn doesn't run the __main__ block in app.py,
# so we initialize the database here to make sure it always runs.
init_db()
