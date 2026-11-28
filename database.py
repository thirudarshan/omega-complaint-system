import sqlite3
from pathlib import Path
from datetime import datetime

# SQLite database is created in the same folder as this file.
DB_PATH = Path(__file__).resolve().parent / "omega_complaints.db"


def get_connection():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    """Create the complaints table if it does not already exist."""
    with get_connection() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS complaints (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                ticket_id TEXT UNIQUE NOT NULL,
                student_name TEXT NOT NULL,
                student_id TEXT NOT NULL,
                department TEXT,
                location TEXT,
                complaint TEXT NOT NULL,
                category TEXT,
                confidence REAL,
                priority TEXT,
                status TEXT NOT NULL DEFAULT 'Pending',
                admin_note TEXT DEFAULT '',
                created_at TEXT NOT NULL
            )
        """)
        conn.commit()


def add_complaint(name, student_id, department, location, complaint,
                  category, confidence, priority):
    """Insert one complaint and return its ticket ID."""
    with get_connection() as conn:
        cursor = conn.execute("""
            INSERT INTO complaints (
                ticket_id, student_name, student_id, department, location,
                complaint, category, confidence, priority, status,
                admin_note, created_at
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, 'Pending', '', ?)
        """, (
            "TEMP-" + datetime.now().strftime("%Y%m%d%H%M%S%f"),
            name, student_id, department, location, complaint,
            category, float(confidence), priority,
            datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        ))
        row_id = cursor.lastrowid
        ticket_id = f"OMEGA-{row_id:05d}"
        conn.execute(
            "UPDATE complaints SET ticket_id = ? WHERE id = ?",
            (ticket_id, row_id)
        )
        conn.commit()
        return ticket_id


def get_complaint(ticket_id):
    """Return one complaint as a dictionary, or None if not found."""
    with get_connection() as conn:
        row = conn.execute(
            "SELECT * FROM complaints WHERE ticket_id = ?",
            (ticket_id,)
        ).fetchone()
        return dict(row) if row else None


def get_all_complaints():
    """Return all complaints, newest first, as dictionaries."""
    with get_connection() as conn:
        rows = conn.execute(
            "SELECT * FROM complaints ORDER BY id DESC"
        ).fetchall()
        return [dict(row) for row in rows]


def update_status(ticket_id, status, admin_note=""):
    """Update a complaint's status and the admin's note."""
    allowed_statuses = {"Pending", "In Progress", "Resolved"}
    if status not in allowed_statuses:
        raise ValueError("Invalid complaint status")

    with get_connection() as conn:
        conn.execute("""
            UPDATE complaints
            SET status = ?, admin_note = ?
            WHERE ticket_id = ?
        """, (status, admin_note, ticket_id))
        conn.commit()
