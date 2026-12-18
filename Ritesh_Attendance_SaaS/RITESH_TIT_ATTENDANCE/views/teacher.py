import streamlit as st
import pandas as pd
from datetime import date, datetime
from utils.barcode import read_barcode
from components.ui import hero, metric
from services.auth_service import list_branches
from services.attendance_service import start_session, scan_student, close_session, open_sessions_for_teacher, session_attendance

def render_teacher(user):
    nav = st.sidebar.radio("TEACHER MENU", ["Teacher Dashboard", "Take Attendance", "My Sessions"])
    if nav == "Teacher Dashboard":
        hero("Faculty Dashboard", f"Welcome, {user['full_name']}. Manage your lecture attendance.")
        sessions = open_sessions_for_teacher(user["id"])
        metric("Your active attendance sessions", len(sessions))
        st.info("Before scanning, select the correct branch, academic year, semester, section, subject, lecture and date.")
    elif nav == "Take Attendance":
        hero("Take Attendance", "Complete class details before opening the barcode scanner.")
        branches = list_branches()
        with st.form("start_session_form"):
            branch = st.selectbox("Department / Branch", branches)
            a, b = st.columns(2)
            year = a.selectbox("Academic year", ["1st Year", "2nd Year", "3rd Year", "4th Year"])
            semester = b.selectbox("Semester", [str(i) for i in range(1, 9)])
            a, b = st.columns(2)
            section = a.text_input("Section", "A")
            subject = b.text_input("Subject name")
            a, b = st.columns(2)
            lecture = a.text_input("Lecture / period", "Lecture 1")
            class_date = b.date_input("Class date", value=date.today())
            start_time = st.text_input("Class start time (HH:MM)", value=datetime.now().strftime("%H:%M"))
            submitted = st.form_submit_button("Start attendance session", type="primary")
        if submitted:
            try:
                sid, count = start_session(user, branch, year, semester, section, subject, lecture, class_date, start_time)
                st.session_state["active_session_id"] = sid
                st.success(f"Session #{sid} started for {count} students.")
                st.rerun()
            except Exception as exc: st.error(str(exc))
        active = open_sessions_for_teacher(user["id"])
        if active:
            st.subheader("Open sessions")
            for session in active:
                st.markdown(f"**Session #{session['id']} — {session['branch']} / {session['section']} / {session['subject']}**")
                sid = session["id"]
                with st.form(f"scan_form_{sid}"):
                    enrollment = st.text_input("Scan existing ID-card barcode / enter enrollment number", key=f"scan_{sid}")
                    scan = st.form_submit_button("Record scan", type="primary")
                if scan:
                    try:
                        name = scan_student(sid, enrollment, user)
                        st.success(f"Present recorded: {name}")
                        st.rerun()
                    except Exception as exc: st.error(str(exc))
                if st.toggle("📷 Scan with camera", key=f"cam_{sid}"):
                    n = st.session_state.get("shot", 0)
                    photo = st.camera_input("Hold the ID card barcode close and capture", key=f"photo_{sid}_{n}")
                    if photo:
                        code = read_barcode(photo)
                        try:
                            if not code: raise ValueError("Barcode not readable. Retake the photo.")
                            st.toast(f"Present: {scan_student(sid, code, user)}")
                            st.session_state["shot"] = n + 1
                            st.rerun()
                        except ValueError as exc: st.error(str(exc))
                records = session_attendance(sid)
                present = sum(1 for r in records if r["status"] == "present")
                st.caption(f"Scanned present: {present}")
                if st.button(f"Close session #{sid} and mark unscanned students absent", key=f"close_{sid}"):
                    try:
                        p, a = close_session(sid, user)
                        st.success(f"Session closed. Present: {p}; Absent: {a}.")
                        st.rerun()
                    except Exception as exc: st.error(str(exc))
    else:
        hero("My Attendance Sessions", "Review your recently conducted lectures.")
        from services.attendance_service import list_sessions
        sessions = [s for s in list_sessions() if s["teacher_id"] == user["id"]]
        st.dataframe(pd.DataFrame(sessions), use_container_width=True, hide_index=True)
