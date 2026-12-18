from datetime import datetime
from database.connection import get_connection
from services.auth_service import college_id

DAYS = ["Monday","Tuesday","Wednesday","Thursday","Friday","Saturday"]

def ensure():
    with get_connection() as con:
        con.executescript("""
        CREATE TABLE IF NOT EXISTS timetable(id INTEGER PRIMARY KEY, college_id INT, branch TEXT, semester TEXT,
          section TEXT, day TEXT, start_time TEXT, end_time TEXT, subject TEXT, teacher TEXT);
        CREATE TABLE IF NOT EXISTS fees(id INTEGER PRIMARY KEY, college_id INT, student_id INT, head TEXT, due REAL, paid REAL);
        CREATE TABLE IF NOT EXISTS grievances(id INTEGER PRIMARY KEY, college_id INT, student_id INT, body TEXT,
          status TEXT DEFAULT 'open', created_at TEXT);""")

def q(sql, args=()):
    ensure()
    with get_connection() as con:
        return [dict(r) for r in con.execute(sql, args).fetchall()]

def x(sql, args=()):
    ensure()
    with get_connection() as con:
        con.execute(sql, args)

def add_slot(branch, sem, sec, day, st, en, subject, teacher):
    x("INSERT INTO timetable(college_id,branch,semester,section,day,start_time,end_time,subject,teacher) VALUES(?,?,?,?,?,?,?,?,?)",
      (college_id(), branch, sem, sec, day, st, en, subject, teacher))

def week_for(user):
    return q("SELECT * FROM timetable WHERE college_id=? AND branch=? AND semester=? AND section=? ORDER BY start_time",
             (college_id(), user["branch"], user["semester"], user["section"]))

def set_fee(enrollment, head, due, paid):
    s = q("SELECT id FROM users WHERE college_id=? AND enrollment_id=?", (college_id(), enrollment.strip().upper()))
    if not s: raise ValueError("Enrollment number not found.")
    x("DELETE FROM fees WHERE student_id=? AND head=?", (s[0]["id"], head))
    x("INSERT INTO fees(college_id,student_id,head,due,paid) VALUES(?,?,?,?,?)", (college_id(), s[0]["id"], head, due, paid))

def fees_for(student_id):
    return q("SELECT head,due,paid,due-paid AS pending FROM fees WHERE student_id=? ORDER BY head", (student_id,))

def add_grievance(student_id, body):
    x("INSERT INTO grievances(college_id,student_id,body,created_at) VALUES(?,?,?,?)",
      (college_id(), student_id, body.strip()[:1000], datetime.now().isoformat(timespec="minutes")))

def grievances(student_id=None):
    sql = """SELECT g.id,u.full_name name,u.enrollment_id enrollment,u.branch,g.body,g.status,g.created_at
             FROM grievances g JOIN users u ON u.id=g.student_id WHERE g.college_id=?"""
    return q(sql + (" AND g.student_id=?" if student_id else "") + " ORDER BY g.id DESC",
             (college_id(), student_id) if student_id else (college_id(),))

def resolve(gid):
    x("UPDATE grievances SET status='resolved' WHERE id=? AND college_id=?", (gid, college_id()))
