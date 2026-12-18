from datetime import datetime
from database.connection import get_connection
from config import COLLEGE_NAME, COLLEGE_CODE

def initialize_database():
    now = datetime.now().isoformat(timespec="seconds")
    with get_connection() as con:
        con.executescript("""
        CREATE TABLE IF NOT EXISTS colleges(
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            code TEXT NOT NULL UNIQUE,
            created_at TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS branches(
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            college_id INTEGER NOT NULL,
            name TEXT NOT NULL,
            code TEXT,
            active INTEGER NOT NULL DEFAULT 1,
            UNIQUE(college_id, name),
            FOREIGN KEY(college_id) REFERENCES colleges(id)
        );
        CREATE TABLE IF NOT EXISTS users(
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            college_id INTEGER NOT NULL,
            username TEXT NOT NULL,
            password_hash TEXT NOT NULL,
            full_name TEXT NOT NULL,
            role TEXT NOT NULL CHECK(role IN ('admin','teacher','hod','student')),
            enrollment_id TEXT,
            branch TEXT,
            academic_year TEXT,
            semester TEXT,
            section TEXT,
            email TEXT,
            active INTEGER NOT NULL DEFAULT 1,
            created_at TEXT NOT NULL,
            UNIQUE(college_id, username),
            UNIQUE(college_id, enrollment_id),
            FOREIGN KEY(college_id) REFERENCES colleges(id)
        );
        CREATE TABLE IF NOT EXISTS subjects(
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            college_id INTEGER NOT NULL,
            branch TEXT NOT NULL,
            academic_year TEXT NOT NULL,
            semester TEXT NOT NULL,
            section TEXT NOT NULL,
            subject_name TEXT NOT NULL,
            subject_code TEXT,
            active INTEGER NOT NULL DEFAULT 1,
            FOREIGN KEY(college_id) REFERENCES colleges(id)
        );
        CREATE TABLE IF NOT EXISTS sessions(
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            college_id INTEGER NOT NULL,
            teacher_id INTEGER NOT NULL,
            teacher_name TEXT NOT NULL,
            branch TEXT NOT NULL,
            academic_year TEXT NOT NULL,
            semester TEXT NOT NULL,
            section TEXT NOT NULL,
            subject TEXT NOT NULL,
            lecture_label TEXT NOT NULL,
            class_date TEXT NOT NULL,
            start_time TEXT NOT NULL,
            end_time TEXT,
            status TEXT NOT NULL DEFAULT 'open' CHECK(status IN ('open','closed')),
            created_at TEXT NOT NULL,
            FOREIGN KEY(college_id) REFERENCES colleges(id),
            FOREIGN KEY(teacher_id) REFERENCES users(id)
        );
        CREATE TABLE IF NOT EXISTS attendance(
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            session_id INTEGER NOT NULL,
            student_id INTEGER NOT NULL,
            status TEXT NOT NULL CHECK(status IN ('present','absent')),
            scanned_at TEXT,
            marked_by INTEGER,
            UNIQUE(session_id, student_id),
            FOREIGN KEY(session_id) REFERENCES sessions(id),
            FOREIGN KEY(student_id) REFERENCES users(id),
            FOREIGN KEY(marked_by) REFERENCES users(id)
        );
        CREATE TABLE IF NOT EXISTS attendance_history(
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            college_id INTEGER NOT NULL,
            session_id INTEGER NOT NULL,
            student_id INTEGER NOT NULL,
            old_status TEXT,
            new_status TEXT NOT NULL,
            reason TEXT NOT NULL,
            changed_by INTEGER NOT NULL,
            changed_at TEXT NOT NULL,
            FOREIGN KEY(session_id) REFERENCES sessions(id),
            FOREIGN KEY(student_id) REFERENCES users(id),
            FOREIGN KEY(changed_by) REFERENCES users(id)
        );
        CREATE TABLE IF NOT EXISTS notices(
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            college_id INTEGER NOT NULL,
            title TEXT NOT NULL,
            body TEXT NOT NULL,
            created_by INTEGER NOT NULL,
            created_at TEXT NOT NULL,
            active INTEGER NOT NULL DEFAULT 1,
            FOREIGN KEY(created_by) REFERENCES users(id)
        );
        CREATE TABLE IF NOT EXISTS audit_logs(
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            college_id INTEGER NOT NULL,
            actor_id INTEGER,
            action TEXT NOT NULL,
            details TEXT NOT NULL,
            created_at TEXT NOT NULL,
            FOREIGN KEY(actor_id) REFERENCES users(id)
        );
        CREATE INDEX IF NOT EXISTS idx_users_roster
            ON users(college_id, role, branch, academic_year, semester, section);
        CREATE INDEX IF NOT EXISTS idx_sessions_roster
            ON sessions(college_id, branch, academic_year, semester, section, class_date);
        CREATE INDEX IF NOT EXISTS idx_attendance_student
            ON attendance(student_id, session_id);
        """)
        con.execute(
            "INSERT OR IGNORE INTO colleges(name, code, created_at) VALUES(?,?,?)",
            (COLLEGE_NAME, COLLEGE_CODE, now)
        )
        college = con.execute("SELECT id FROM colleges WHERE code=?", (COLLEGE_CODE,)).fetchone()
        # Keep a small initial set of branch choices; admin can add more.
        for name, code in [
            ("CSE", "CSE"), ("CSE (Data Science)", "CSE-DS"),
            ("CSE (AI & ML)", "CSE-AIML"), ("IT", "IT"),
            ("ECE", "ECE"), ("ME", "ME"), ("Civil", "CIVIL")
        ]:
            con.execute(
                "INSERT OR IGNORE INTO branches(college_id,name,code) VALUES(?,?,?)",
                (college["id"], name, code)
            )
