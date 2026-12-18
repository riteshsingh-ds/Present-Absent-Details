import streamlit as st
from views.campus import render_campus_admin
from views.reports import render_reports, render_import
import pandas as pd
from datetime import date
from components.ui import hero, metric, section_title
from services.auth_service import college_id, list_users, list_branches, create_user, add_branch
from services.attendance_service import list_sessions, session_attendance, attendance_totals
from services.audit_service import log_action
from database.connection import get_connection
from utils.export import rows_to_csv

def render_admin(user):
    nav = st.sidebar.radio("ADMIN MENU", ["Overview", "Student Reports", "Bulk Import", "Students & Staff", "Branches", "Attendance Records", "Campus", "Notices", "Audit Logs"])
    if nav == "Campus":
        render_campus_admin()
    elif nav == "Student Reports":
        render_reports()
    elif nav == "Bulk Import":
        render_import()
    elif nav == "Overview":
        hero("College Dashboard", "Institution-wide attendance monitoring and administration.")
        users = list_users()
        students = [u for u in users if u["role"] == "student"]
        teachers = [u for u in users if u["role"] == "teacher"]
        hods = [u for u in users if u["role"] == "hod"]
        sessions = list_sessions()
        closed = [s for s in sessions if s["status"] == "closed"]
        open_now = [s for s in sessions if s["status"] == "open"]
        low = 0
        for s in students:
            total, present, pct = attendance_totals(s["id"])
            if total and pct < 75:
                low += 1
        cols = st.columns(4)
        for col, (label, value) in zip(cols, [
            ("Students", len(students)), ("Teachers", len(teachers)),
            ("HODs", len(hods)), ("Completed lectures", len(closed))
        ]):
            with col: metric(label, value)
        st.warning(f"{low} students currently have attendance below 75%.")
        if open_now:
            st.info(f"{len(open_now)} attendance session(s) are currently open.")
        st.subheader("Recent attendance sessions")
        st.dataframe(pd.DataFrame(sessions[:12]), use_container_width=True, hide_index=True)
    elif nav == "Students & Staff":
        hero("Students & Staff", "Create student, teacher and department HOD accounts.")
        with st.expander("＋ Create account", expanded=True):
            with st.form("create_user_form"):
                role = st.selectbox("Account type", ["student", "teacher", "hod"])
                full_name = st.text_input("Full name")
                username = st.text_input("Login username")
                password = st.text_input("Temporary password", type="password")
                email = st.text_input("Email (optional)")
                branches = list_branches()
                branch = st.selectbox("Department / Branch", branches) if branches else st.text_input("Branch")
                year = semester = section = enrollment = ""
                if role == "student":
                    a, b = st.columns(2)
                    enrollment = a.text_input("Enrollment number (existing ID-card barcode)")
                    year = b.selectbox("Academic year", ["1st Year", "2nd Year", "3rd Year", "4th Year"])
                    a, b = st.columns(2)
                    semester = a.selectbox("Semester", [str(i) for i in range(1, 9)])
                    section = b.text_input("Section", value="A")
                submitted = st.form_submit_button("Create account", type="primary")
            if submitted:
                try:
                    create_user(full_name, username, password, role, branch, year, semester, section, enrollment, email)
                    log_action(college_id(), user["id"], "ACCOUNT_CREATED", f"{role}: {username}")
                    st.success(f"{role.title()} account created.")
                    st.rerun()
                except Exception as exc:
                    st.error(str(exc))
        st.subheader("Current accounts")
        records = list_users()
        display = [{k: u.get(k) for k in ["full_name","username","role","enrollment_id","branch","academic_year","semester","section","active"]} for u in records]
        st.dataframe(pd.DataFrame(display), use_container_width=True, hide_index=True)
    elif nav == "Branches":
        hero("Department Management", "Maintain department names used in student and HOD records.")
        with st.form("add_branch_form"):
            name = st.text_input("New branch / department name")
            submitted = st.form_submit_button("Add branch", type="primary")
        if submitted:
            try:
                add_branch(name); st.success("Branch added."); st.rerun()
            except Exception as exc: st.error(str(exc))
        st.dataframe(pd.DataFrame({"Department": list_branches()}), use_container_width=True, hide_index=True)
    elif nav == "Attendance Records":
        hero("Attendance Records", "Search attendance by enrollment number, student name, branch or lecture.")
        branches = ["All"] + list_branches()
        branch = st.selectbox("Filter branch", branches)
        sessions = list_sessions(branch=None if branch == "All" else branch)
        if sessions:
            choices = {f"#{s['id']} • {s['class_date']} • {s['branch']} • {s['subject']} • {s['section']}": s["id"] for s in sessions}
            selected = st.selectbox("Select lecture session", list(choices))
            rows = session_attendance(choices[selected])
            query = st.text_input("Search student name / enrollment number")
            if query:
                rows = [r for r in rows if query.lower() in r["full_name"].lower() or query.lower() in (r["enrollment_id"] or "").lower()]
            st.dataframe(pd.DataFrame(rows), use_container_width=True, hide_index=True)
            st.download_button("Download this lecture CSV", rows_to_csv(rows), "lecture_attendance.csv", "text/csv")
        else:
            st.info("No attendance sessions found.")
    elif nav == "Notices":
        hero("Student Notices", "Publish notices visible in the student portal.")
        with st.form("notice_form"):
            title = st.text_input("Notice title")
            body = st.text_area("Notice message")
            submitted = st.form_submit_button("Publish notice", type="primary")
        if submitted and title.strip() and body.strip():
            with get_connection() as con:
                con.execute("INSERT INTO notices(college_id,title,body,created_by,created_at) VALUES(?,?,?,?,?)",
                            (college_id(), title.strip(), body.strip(), user["id"], date.today().isoformat()))
            log_action(college_id(), user["id"], "NOTICE_PUBLISHED", title)
            st.success("Notice published.")
        with get_connection() as con:
            notices = [dict(r) for r in con.execute("SELECT title,body,created_at FROM notices WHERE college_id=? AND active=1 ORDER BY id DESC", (college_id(),)).fetchall()]
        st.dataframe(pd.DataFrame(notices), use_container_width=True, hide_index=True)
    else:
        hero("Audit Logs", "Review administrative and attendance actions.")
        with get_connection() as con:
            logs = [dict(r) for r in con.execute(
                """SELECT a.created_at,u.full_name actor,a.action,a.details
                   FROM audit_logs a LEFT JOIN users u ON u.id=a.actor_id
                   WHERE a.college_id=? ORDER BY a.id DESC LIMIT 500""", (college_id(),)
            ).fetchall()]
        st.dataframe(pd.DataFrame(logs), use_container_width=True, hide_index=True)
        st.download_button("Download audit CSV", rows_to_csv(logs), "audit_logs.csv", "text/csv")
