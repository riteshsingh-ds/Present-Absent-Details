import streamlit as st
from views.campus import render_campus_admin
from views.reports import render_reports
import pandas as pd
from components.ui import hero, metric
from services.attendance_service import list_sessions, session_attendance, correct_attendance
from services.auth_service import list_users
from database.connection import get_connection
from services.auth_service import college_id
from utils.export import rows_to_csv

def render_hod(user):
    branch = user.get("branch")
    nav = st.sidebar.radio("HOD MENU", ["Department Dashboard", "Students & Bunks", "Campus", "Section Attendance", "Correction History"])
    if nav == "Campus":
        render_campus_admin(branch)
    elif nav == "Students & Bunks":
        render_reports(branch or "-")
    elif nav == "Department Dashboard":
        hero(f"{branch} • HOD Dashboard", "Department-only attendance monitoring and correction access.")
        students = list_users(role="student", branch=branch)
        sessions = list_sessions(branch=branch)
        total_low = 0
        for student in students:
            with get_connection() as con:
                r = con.execute(
                    """SELECT COUNT(*) total,SUM(CASE WHEN a.status='present' THEN 1 ELSE 0 END) present
                       FROM attendance a JOIN sessions s ON s.id=a.session_id
                       WHERE a.student_id=? AND s.status='closed' AND s.college_id=?""",
                    (student["id"], college_id())
                ).fetchone()
            total, present = r["total"] or 0, r["present"] or 0
            if total and present * 100 / total < 75: total_low += 1
        cols = st.columns(3)
        for col, (label, value) in zip(cols, [("Department students",len(students)),("Lecture sessions",len(sessions)),("Below 75%",total_low)]):
            with col: metric(label,value)
        st.warning(f"{total_low} student(s) in {branch} are below 75% attendance.")
    elif nav == "Section Attendance":
        hero("Section Attendance", f"Review and correct closed-session attendance for {branch}.")
        sessions = [s for s in list_sessions(branch=branch) if s["status"] == "closed"]
        if not sessions:
            st.info("No closed sessions for your department.")
            return
        choices = {f"#{s['id']} • {s['class_date']} • {s['section']} • {s['subject']} • {s['lecture_label']}":s["id"] for s in sessions}
        selected = st.selectbox("Select lecture", list(choices))
        rows = session_attendance(choices[selected])
        st.dataframe(pd.DataFrame(rows), use_container_width=True, hide_index=True)
        st.download_button("Export section lecture CSV", rows_to_csv(rows), "section_attendance.csv", "text/csv")
        if rows:
            options = {f"{r['full_name']} ({r['enrollment_id']}) — {r['status']}":r for r in rows}
            selected_student = st.selectbox("Select student for correction", list(options))
            record = options[selected_student]
            with st.form("hod_correction_form"):
                new_status = st.selectbox("Correct attendance to", ["present","absent"])
                reason = st.text_area("Mandatory correction reason")
                submitted = st.form_submit_button("Save correction", type="primary")
            if submitted:
                try:
                    correct_attendance(user, choices[selected], record["student_id"], new_status, reason)
                    st.success("Correction saved with an audit history entry.")
                    st.rerun()
                except Exception as exc: st.error(str(exc))
    else:
        hero("Correction History", f"Auditable attendance changes in {branch}.")
        with get_connection() as con:
            history = [dict(r) for r in con.execute(
                """SELECT h.changed_at,u.full_name student,u.enrollment_id,s.subject,s.class_date,
                          h.old_status,h.new_status,h.reason,actor.full_name changed_by
                   FROM attendance_history h JOIN users u ON u.id=h.student_id
                   JOIN sessions s ON s.id=h.session_id JOIN users actor ON actor.id=h.changed_by
                   WHERE h.college_id=? AND s.branch=? ORDER BY h.id DESC""",
                (college_id(), branch)
            ).fetchall()]
        st.dataframe(pd.DataFrame(history), use_container_width=True, hide_index=True)
