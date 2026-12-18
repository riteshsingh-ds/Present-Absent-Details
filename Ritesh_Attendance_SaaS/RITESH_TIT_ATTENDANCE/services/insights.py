from database.connection import get_connection
from services.auth_service import college_id, create_user

def report(branch=None, section=None, query=""):
    """Per-student totals. Bunk = present earlier that day, absent in a later class."""
    sql = """SELECT u.id,u.full_name name,u.enrollment_id enrollment,u.branch,u.semester,u.section,
      s.class_date d,s.start_time t,a.status FROM users u
      LEFT JOIN attendance a ON a.student_id=u.id
      LEFT JOIN sessions s ON s.id=a.session_id AND s.status='closed'
      WHERE u.college_id=? AND u.role='student' AND u.active=1"""
    args = [college_id()]
    if branch: sql += " AND u.branch=?"; args.append(branch)
    if section: sql += " AND u.section=?"; args.append(section)
    with get_connection() as con:
        rows = con.execute(sql + " ORDER BY u.full_name,s.class_date,s.start_time", args).fetchall()
    out, came = {}, set()
    for r in rows:
        x = out.setdefault(r["id"], {k: r[k] for k in ("name","enrollment","branch","semester","section")}
                           | {"total":0,"present":0,"absent":0,"bunked":0})
        if r["d"] is None: continue
        x["total"] += 1
        if r["status"] == "present":
            x["present"] += 1; came.add((r["id"], r["d"]))
        else:
            x["absent"] += 1; x["bunked"] += (r["id"], r["d"]) in came
    q = query.strip().lower()
    for x in out.values():
        x["percent"] = round(100*x["present"]/x["total"],1) if x["total"] else None
        x["status"] = "No classes" if not x["total"] else "LOW (<75%)" if x["percent"] < 75 else "OK"
    return [x for x in out.values() if q in f'{x["name"]} {x["enrollment"]} {x["branch"]}'.lower()]

def import_students(rows):
    ok, errors = 0, []
    for n, r in enumerate(rows, 2):
        try:
            e = r["enrollment"].strip().upper()
            create_user(r["name"], e, r["password"], "student", r["branch"].strip(), r["year"].strip(),
                        r["semester"].strip(), r["section"].strip(), e)
            ok += 1
        except Exception as exc:
            errors.append(f"Row {n}: {exc}")
    return ok, errors
