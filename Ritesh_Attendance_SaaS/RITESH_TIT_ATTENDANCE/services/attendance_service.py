from datetime import datetime, date
from database.connection import get_connection
from services.auth_service import college_id
from services.audit_service import log_action

def roster(branch, year, semester, section):
    with get_connection() as con:
        return [dict(r) for r in con.execute(
            """SELECT id,full_name,enrollment_id,branch,academic_year,semester,section
               FROM users WHERE college_id=? AND role='student' AND active=1
               AND branch=? AND academic_year=? AND semester=? AND section=?
               ORDER BY full_name""",
            (college_id(), branch, year, semester, section)
        ).fetchall()]

def start_session(teacher, branch, year, semester, section, subject, lecture, class_date, start_time):
    students = roster(branch, year, semester, section)
    if not students:
        raise ValueError("No active students found in the selected class roster.")
    with get_connection() as con:
        cur = con.execute(
            """INSERT INTO sessions(
                college_id,teacher_id,teacher_name,branch,academic_year,semester,
                section,subject,lecture_label,class_date,start_time,status,created_at
            ) VALUES(?,?,?,?,?,?,?,?,?,?,?,'open',?)""",
            (college_id(), teacher["id"], teacher["full_name"], branch, year, semester,
             section, subject.strip(), lecture.strip(), str(class_date), start_time,
             datetime.now().isoformat(timespec="seconds"))
        )
        sid = cur.lastrowid
    log_action(college_id(), teacher["id"], "SESSION_STARTED", f"Session {sid}; {branch}; {subject}")
    return sid, len(students)

def scan_student(session_id, enrollment, actor):
    enrollment = enrollment.strip().upper()
    if not enrollment:
        raise ValueError("Scan or enter an enrollment number.")
    with get_connection() as con:
        session = con.execute(
            "SELECT * FROM sessions WHERE id=? AND college_id=? AND status='open'",
            (session_id, college_id())
        ).fetchone()
        if not session:
            raise ValueError("This attendance session is not open.")
        student = con.execute(
            """SELECT * FROM users WHERE college_id=? AND role='student'
               AND enrollment_id=? AND active=1 AND branch=? AND academic_year=?
               AND semester=? AND section=?""",
            (college_id(), enrollment, session["branch"], session["academic_year"],
             session["semester"], session["section"])
        ).fetchone()
        if not student:
            raise ValueError("ID not found in this class roster. Check enrollment and class details.")
        exists = con.execute(
            "SELECT id FROM attendance WHERE session_id=? AND student_id=?",
            (session_id, student["id"])
        ).fetchone()
        if exists:
            raise ValueError(f"{student['full_name']} has already been scanned.")
        con.execute(
            """INSERT INTO attendance(session_id,student_id,status,scanned_at,marked_by)
               VALUES(?,?,'present',?,?)""",
            (session_id, student["id"], datetime.now().isoformat(timespec="seconds"), actor["id"])
        )
    log_action(college_id(), actor["id"], "STUDENT_SCANNED",
               f"Session {session_id}; enrollment {enrollment}; PRESENT")
    return student["full_name"]

def close_session(session_id, actor):
    with get_connection() as con:
        session = con.execute(
            "SELECT * FROM sessions WHERE id=? AND college_id=? AND status='open'",
            (session_id, college_id())
        ).fetchone()
        if not session:
            raise ValueError("Session is not open or does not exist.")
        students = con.execute(
            """SELECT id FROM users WHERE college_id=? AND role='student' AND active=1
               AND branch=? AND academic_year=? AND semester=? AND section=?""",
            (college_id(), session["branch"], session["academic_year"],
             session["semester"], session["section"])
        ).fetchall()
        for student in students:
            con.execute(
                """INSERT OR IGNORE INTO attendance(session_id,student_id,status,scanned_at,marked_by)
                   VALUES(?,?,'absent',NULL,?)""",
                (session_id, student["id"], actor["id"])
            )
        con.execute(
            "UPDATE sessions SET status='closed',end_time=? WHERE id=?",
            (datetime.now().strftime("%H:%M:%S"), session_id)
        )
        present = con.execute(
            "SELECT COUNT(*) n FROM attendance WHERE session_id=? AND status='present'",
            (session_id,)
        ).fetchone()["n"]
    log_action(college_id(), actor["id"], "SESSION_CLOSED",
               f"Session {session_id}; present {present}; absent {len(students)-present}")
    return present, len(students)-present

def open_sessions_for_teacher(teacher_id):
    with get_connection() as con:
        return [dict(r) for r in con.execute(
            "SELECT * FROM sessions WHERE college_id=? AND teacher_id=? AND status='open' ORDER BY id DESC",
            (college_id(), teacher_id)
        ).fetchall()]

def list_sessions(branch=None, status=None, limit=500):
    sql = "SELECT * FROM sessions WHERE college_id=?"
    params = [college_id()]
    if branch:
        sql += " AND branch=?"; params.append(branch)
    if status:
        sql += " AND status=?"; params.append(status)
    sql += " ORDER BY class_date DESC,id DESC LIMIT ?"; params.append(limit)
    with get_connection() as con:
        return [dict(r) for r in con.execute(sql, params).fetchall()]

def session_attendance(session_id):
    with get_connection() as con:
        return [dict(r) for r in con.execute(
            """SELECT u.id student_id,u.full_name,u.enrollment_id,a.status,a.scanned_at
               FROM attendance a JOIN users u ON u.id=a.student_id
               JOIN sessions s ON s.id=a.session_id
               WHERE a.session_id=? AND s.college_id=? ORDER BY u.full_name""",
            (session_id, college_id())
        ).fetchall()]

def attendance_totals(student_id, subject=None):
    sql = """SELECT COUNT(*) total,
             SUM(CASE WHEN a.status='present' THEN 1 ELSE 0 END) present
             FROM attendance a JOIN sessions s ON s.id=a.session_id
             WHERE a.student_id=? AND s.college_id=? AND s.status='closed'"""
    params = [student_id, college_id()]
    if subject:
        sql += " AND s.subject=?"; params.append(subject)
    with get_connection() as con:
        row = con.execute(sql, params).fetchone()
    total = row["total"] or 0
    present = row["present"] or 0
    return total, present, (present / total * 100 if total else 0.0)

def student_attendance_rows(student):
    with get_connection() as con:
        return [dict(r) for r in con.execute(
            """SELECT s.id session_id,s.class_date,s.start_time,s.end_time,s.subject,
                      s.lecture_label,s.teacher_name,a.status,a.scanned_at
               FROM attendance a JOIN sessions s ON s.id=a.session_id
               WHERE a.student_id=? AND s.college_id=? AND s.status='closed'
               ORDER BY s.class_date DESC,s.id DESC""",
            (student["id"], college_id())
        ).fetchall()]

def correct_attendance(actor, session_id, student_id, new_status, reason):
    if new_status not in {"present", "absent"} or not reason.strip():
        raise ValueError("Select a valid status and provide a correction reason.")
    with get_connection() as con:
        row = con.execute(
            """SELECT a.status,s.branch,s.status session_status,u.enrollment_id
               FROM attendance a JOIN sessions s ON s.id=a.session_id
               JOIN users u ON u.id=a.student_id
               WHERE a.session_id=? AND a.student_id=? AND s.college_id=?""",
            (session_id, student_id, college_id())
        ).fetchone()
        if not row:
            raise ValueError("Attendance record not found.")
        if row["session_status"] != "closed":
            raise ValueError("Only closed sessions can be corrected.")
        if actor["role"] == "hod" and actor.get("branch") != row["branch"]:
            raise PermissionError("HOD can only correct attendance in their assigned branch.")
        if actor["role"] not in {"admin", "hod"}:
            raise PermissionError("You are not authorized to correct attendance.")
        old = row["status"]
        if old == new_status:
            raise ValueError("The selected status is already recorded.")
        now = datetime.now().isoformat(timespec="seconds")
        con.execute(
            "UPDATE attendance SET status=?,marked_by=? WHERE session_id=? AND student_id=?",
            (new_status, actor["id"], session_id, student_id)
        )
        con.execute(
            """INSERT INTO attendance_history(
                college_id,session_id,student_id,old_status,new_status,reason,changed_by,changed_at
            ) VALUES(?,?,?,?,?,?,?,?)""",
            (college_id(), session_id, student_id, old, new_status, reason.strip(), actor["id"], now)
        )
    log_action(college_id(), actor["id"], "ATTENDANCE_CORRECTED",
               f"Session {session_id}; enrollment {row['enrollment_id']}; {old} -> {new_status}; {reason}")
