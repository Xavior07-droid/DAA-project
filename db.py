"""
Database Module — SQLite initialization and schema
"""

import sqlite3
import os


def get_db(app):
    """Get a database connection."""
    conn = sqlite3.connect(app.config['DATABASE'])
    conn.row_factory = sqlite3.Row
    return conn


def init_db(app):
    """Initialize the database schema."""
    os.makedirs(os.path.dirname(app.config['DATABASE']), exist_ok=True)
    os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)

    with app.app_context():
        conn = sqlite3.connect(app.config['DATABASE'])
        cursor = conn.cursor()

        # ── Candidates table ──────────────────────────────────────────────
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS candidates (
                id          INTEGER PRIMARY KEY AUTOINCREMENT,
                name        TEXT NOT NULL,
                email       TEXT,
                phone       TEXT,
                resume_text TEXT,
                skills      TEXT,          -- JSON array of skills
                education   TEXT,          -- JSON object
                experience  REAL DEFAULT 0,-- years of experience
                cgpa        REAL DEFAULT 0,
                file_name   TEXT,
                uploaded_at DATETIME DEFAULT CURRENT_TIMESTAMP
            )
        ''')

        # ── Analysis Sessions table ───────────────────────────────────────
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS analysis_sessions (
                id              INTEGER PRIMARY KEY AUTOINCREMENT,
                job_description TEXT NOT NULL,
                job_title       TEXT,
                created_at      DATETIME DEFAULT CURRENT_TIMESTAMP,
                status          TEXT DEFAULT 'pending'  -- pending|running|done
            )
        ''')

        # ── Results table ─────────────────────────────────────────────────
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS results (
                id              INTEGER PRIMARY KEY AUTOINCREMENT,
                session_id      INTEGER REFERENCES analysis_sessions(id),
                candidate_id    INTEGER REFERENCES candidates(id),
                lcs_score       REAL DEFAULT 0,   -- LCS match %
                knapsack_value  REAL DEFAULT 0,   -- greedy selection score
                rank            INTEGER,
                status          TEXT DEFAULT 'pending',  -- selected|rejected
                matched_keywords TEXT,            -- JSON array
                created_at      DATETIME DEFAULT CURRENT_TIMESTAMP
            )
        ''')

        # ── Interviews table ──────────────────────────────────────────────
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS interviews (
                id           INTEGER PRIMARY KEY AUTOINCREMENT,
                session_id   INTEGER REFERENCES analysis_sessions(id),
                candidate_id INTEGER REFERENCES candidates(id),
                result_id    INTEGER REFERENCES results(id),
                start_time   TEXT NOT NULL,        -- "09:00"
                end_time     TEXT NOT NULL,        -- "09:45"
                date         TEXT NOT NULL,        -- "2025-07-14"
                slot_index   INTEGER,
                interviewer  TEXT DEFAULT 'HR Panel'
            )
        ''')

        conn.commit()
        conn.close()
        print("✅ Database initialized successfully.")
