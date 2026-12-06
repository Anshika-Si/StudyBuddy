"""db.py - all SQLite storage for StudyBuddy (owner: A).

Other files only call the functions below; they never write SQL themselves.
"""
import json
import sqlite3
from datetime import datetime
from pathlib import Path

# Keep the database and the sample notes next to this file, so the app works
# no matter which folder it is started from.
BASE_DIR = Path(__file__).parent
DB_PATH = BASE_DIR / "studybuddy.db"
DATA_DIR = BASE_DIR / "data"


def get_conn():
    """Open a connection. Row factory lets us turn rows into dicts easily."""
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def now_text():
    """Current date and time as text, e.g. 2026-12-06 16:45:00."""
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


# ---------------------------------------------------------------- setup

def init_db():
    """Create the tables. If there are no notes yet, load the 3 sample notes."""
    conn = get_conn()
    conn.execute(
        """CREATE TABLE IF NOT EXISTS notes (
               id INTEGER PRIMARY KEY AUTOINCREMENT,
               title TEXT NOT NULL,
               subject TEXT NOT NULL,
               content TEXT NOT NULL,
               created_at TEXT NOT NULL)"""
    )
    conn.execute(
        """CREATE TABLE IF NOT EXISTS study_cache (
               note_id INTEGER PRIMARY KEY,
               data TEXT NOT NULL)"""
    )
    conn.execute(
        """CREATE TABLE IF NOT EXISTS attempts (
               id INTEGER PRIMARY KEY AUTOINCREMENT,
               note_id INTEGER NOT NULL,
               date TEXT NOT NULL,
               difficulty TEXT NOT NULL,
               qtype TEXT NOT NULL,
               score INTEGER NOT NULL,
               total INTEGER NOT NULL,
               questions TEXT NOT NULL)"""
    )
    conn.execute(
        """CREATE TABLE IF NOT EXISTS settings (
               key TEXT PRIMARY KEY,
               value TEXT NOT NULL)"""
    )
    conn.commit()

    count = conn.execute("SELECT COUNT(*) FROM notes").fetchone()[0]
    conn.close()

    if count == 0:
        load_sample_notes()


def load_sample_notes():
    """Add every .md file in data/ as a note."""
    for path in sorted(DATA_DIR.glob("*.md")):
        content = path.read_text(encoding="utf-8")
        title, subject = title_and_subject(content, path.stem)
        add_note(title, subject, content)


def title_and_subject(content, fallback):
    """Read the first '# ' heading.

    '# DBMS - Normalization and Transactions' gives
    title 'DBMS - Normalization and Transactions' and subject 'DBMS'.
    If there is no heading, use the fallback (for example the file name).
    """
    for line in content.splitlines():
        if line.startswith("# "):
            title = line[2:].strip()
            subject = title.split(" - ")[0].strip()
            return title, subject
    return fallback, "General"


# ---------------------------------------------------------------- notes

def add_note(title, subject, content):
    """Save a new note and return its id."""
    conn = get_conn()
    cur = conn.execute(
        "INSERT INTO notes (title, subject, content, created_at) VALUES (?, ?, ?, ?)",
        (title, subject, content, now_text()),
    )
    conn.commit()
    note_id = cur.lastrowid
    conn.close()
    return note_id


def list_notes():
    """All notes, newest first, as a list of dicts."""
    conn = get_conn()
    rows = conn.execute("SELECT * FROM notes ORDER BY id DESC").fetchall()
    conn.close()
    return [dict(row) for row in rows]


def get_note(note_id):
    """One note as a dict, or None if it does not exist."""
    if note_id is None:
        return None
    conn = get_conn()
    row = conn.execute("SELECT * FROM notes WHERE id = ?", (note_id,)).fetchone()
    conn.close()
    if row is None:
        return None
    return dict(row)


def delete_note(note_id):
    """Delete a note and its cached summary.

    Quiz attempts are kept on purpose, so the progress history is not lost.
    """
    conn = get_conn()
    conn.execute("DELETE FROM notes WHERE id = ?", (note_id,))
    conn.execute("DELETE FROM study_cache WHERE note_id = ?", (note_id,))
    conn.commit()
    conn.close()


# ---------------------------------------------------------------- study cache

def get_study_cache(note_id):
    """Saved summary/concepts/flashcards for a note, or None."""
    conn = get_conn()
    row = conn.execute(
        "SELECT data FROM study_cache WHERE note_id = ?", (note_id,)
    ).fetchone()
    conn.close()
    if row is None:
        return None
    return json.loads(row["data"])


def save_study_cache(note_id, data_dict):
    """Save (or replace) the study data for a note."""
    conn = get_conn()
    conn.execute(
        "INSERT OR REPLACE INTO study_cache (note_id, data) VALUES (?, ?)",
        (note_id, json.dumps(data_dict)),
    )
    conn.commit()
    conn.close()


# ---------------------------------------------------------------- attempts

def save_attempt(note_id, difficulty, qtype, questions):
    """Mark every question, compute the score, save, and return the attempt id.

    This is the ONLY place where "correct" is decided.
    A question that timed out has user_answer None, and None never equals
    the answer string, so it counts as wrong.
    """
    score = 0
    for q in questions:
        q["correct"] = q.get("user_answer") == q["answer"]
        if q["correct"]:
            score += 1
    total = len(questions)

    conn = get_conn()
    cur = conn.execute(
        """INSERT INTO attempts (note_id, date, difficulty, qtype, score, total, questions)
           VALUES (?, ?, ?, ?, ?, ?, ?)""",
        (note_id, now_text(), difficulty, qtype, score, total, json.dumps(questions)),
    )
    conn.commit()
    attempt_id = cur.lastrowid
    conn.close()
    return attempt_id


def row_to_attempt(row):
    """Turn a database row into an attempt dict (questions back into a list)."""
    attempt = dict(row)
    attempt["questions"] = json.loads(attempt["questions"])
    return attempt


def get_attempt(attempt_id):
    """One attempt as a dict, or None."""
    if attempt_id is None:
        return None
    conn = get_conn()
    row = conn.execute("SELECT * FROM attempts WHERE id = ?", (attempt_id,)).fetchone()
    conn.close()
    if row is None:
        return None
    return row_to_attempt(row)


def list_attempts():
    """All attempts, oldest first."""
    conn = get_conn()
    rows = conn.execute("SELECT * FROM attempts ORDER BY id ASC").fetchall()
    conn.close()
    return [row_to_attempt(row) for row in rows]


def topic_scores(questions):
    """Count correct and total per topic: {topic: {"correct": int, "total": int}}.

    Every question is counted exactly once, so the topic totals always
    add up to the overall total.
    """
    scores = {}
    for q in questions:
        topic = q.get("topic") or "General"
        if topic not in scores:
            scores[topic] = {"correct": 0, "total": 0}
        scores[topic]["total"] += 1
        if q.get("correct"):
            scores[topic]["correct"] += 1
    return scores


# ---------------------------------------------------------------- profile

def get_profile_name():
    """The single user's name (default 'Student')."""
    conn = get_conn()
    row = conn.execute("SELECT value FROM settings WHERE key = 'profile_name'").fetchone()
    conn.close()
    if row is None:
        return "Student"
    return row["value"]


def set_profile_name(name):
    """Save the user's name."""
    conn = get_conn()
    conn.execute(
        "INSERT OR REPLACE INTO settings (key, value) VALUES ('profile_name', ?)",
        (name,),
    )
    conn.commit()
    conn.close()
