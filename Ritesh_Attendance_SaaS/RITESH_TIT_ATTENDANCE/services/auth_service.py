from datetime import datetime
from database.connection import get_connection
from config import COLLEGE_CODE
from utils.security import hash_password, verify_password
from services.audit_service import log_action

def college_id():
    with get_connection() as con:
        row = con.execute("SELECT id FROM colleges WHERE code=?", (COLLEGE_CODE,)).fetchone()
        return row["id"]

def admin_exists():
    with get_connection() as con:
        row = con.execute(
            "SELECT COUNT(*) AS n FROM users WHERE college_id=? AND role='admin'",
            (college_id(),)
        ).fetchone()
        return row["n"] > 0

def create_first_admin(full_name, username, password):
    if admin_exists():
        raise ValueError("An administrator account already exists.")
    if len(password) < 10:
        raise ValueError("Use a password with at least 10 characters.")
    with get_connection() as con:
        con.execute(
            """INSERT INTO users(college_id,username,password_hash,full_name,role,created_at)
               VALUES(?,?,?,?,?,?)""",
            (college_id(), username.strip(), hash_password(password), full_name.strip(),
             "admin", datetime.now().isoformat(timespec="seconds"))
        )

def authenticate(username, password):
    with get_connection() as con:
        row = con.execute(
            """SELECT * FROM users WHERE college_id=? AND username=? AND active=1""",
            (college_id(), username.strip())
        ).fetchone()
    if row and verify_password(password, row["password_hash"]):
        return dict(row)
    return None

def create_user(full_name, username, password, role, branch="", year="", semester="",
                section="", enrollment_id="", email=""):
    allowed = {"teacher", "hod", "student"}
    if role not in allowed:
        raise ValueError("Invalid account role.")
    if not all([full_name.strip(), username.strip(), password]):
        raise ValueError("Name, username and password are required.")
    if len(password) < 8:
        raise ValueError("Temporary password must contain at least 8 characters.")
    if role == "student" and not all([enrollment_id.strip(), branch, year, semester, section]):
        raise ValueError("Student enrollment, branch, year, semester and section are required.")
    if role == "hod" and not branch:
        raise ValueError("Select the HOD's department.")
    with get_connection() as con:
        con.execute(
            """INSERT INTO users(
                college_id,username,password_hash,full_name,role,enrollment_id,
                branch,academic_year,semester,section,email,created_at
            ) VALUES(?,?,?,?,?,?,?,?,?,?,?,?)""",
            (college_id(), username.strip(), hash_password(password), full_name.strip(),
             role, enrollment_id.strip() or None, branch or None, year or None,
             semester or None, section.strip() or None, email.strip() or None,
             datetime.now().isoformat(timespec="seconds"))
        )

def list_users(role=None, branch=None):
    sql = "SELECT * FROM users WHERE college_id=?"
    params = [college_id()]
    if role:
        sql += " AND role=?"
        params.append(role)
    if branch:
        sql += " AND branch=?"
        params.append(branch)
    sql += " ORDER BY full_name"
    with get_connection() as con:
        return [dict(r) for r in con.execute(sql, params).fetchall()]

def list_branches():
    with get_connection() as con:
        return [r["name"] for r in con.execute(
            "SELECT name FROM branches WHERE college_id=? AND active=1 ORDER BY name",
            (college_id(),)
        ).fetchall()]

def add_branch(name):
    name = name.strip()
    if not name:
        raise ValueError("Branch name is required.")
    with get_connection() as con:
        con.execute(
            "INSERT INTO branches(college_id,name) VALUES(?,?)",
            (college_id(), name)
        )
