import calendar, html
from datetime import date
import streamlit as st
from services.attendance_service import attendance_totals, student_attendance_rows
from services.auth_service import college_id
from database.connection import get_connection
from services.campus import week_for, DAYS
from views.campus import render_more
from utils.barcode import make_student_barcode

def go(page):
    st.session_state["page"] = page

def nav(page):
    with st.container(key="bottomnav"):
        items = [("Home","Home"),("Attendance","Month"),("Online Attendance Details","Daily"),("Timetable","Time"),("More","More")]
        for col, (target, label) in zip(st.columns(5), items):
            col.button(label, key=f"nav_{label}", on_click=go, args=(target,), use_container_width=True,
                       type="primary" if page == target else "secondary")

def render_student(user):
    st.markdown("<style>.block-container{max-width:430px!important;padding-left:12px;padding-right:12px}</style>", unsafe_allow_html=True)
    page = st.session_state.get("page", "Home")
    name, roll = html.escape(user["full_name"].upper()), html.escape(user["enrollment_id"])
    total, present, pct = attendance_totals(user["id"])
    rows = student_attendance_rows(user)
    if page == "Home":
        st.markdown(f'<div class="head"><small>Namaste</small><h2>{name}</h2>{roll}<div class="big">{pct:.0f}%</div>attendance</div>', unsafe_allow_html=True)
        if total and pct < 75:
            st.error(f"⚠️ Warning: your attendance is {pct:.1f}%, below the required 75%.")
        st.markdown(f'<div class="card"><b>Exam attendance check</b><br>Attendance {pct:.1f}% · '
                    f'{"Meets 75%" if pct >= 75 else "Below 75%"}</div>', unsafe_allow_html=True)
        nav(page)
        return
    st.markdown(f'<div class="head"><h2>{page}</h2></div>', unsafe_allow_html=True)
    if page == "Online Attendance Details":
        day = st.date_input("Select Date", date.today())
        found = sorted((r for r in rows if r["class_date"] == str(day)), key=lambda r: r["start_time"])
        for n, r in enumerate(found, 1):
            st.markdown(f'<div class="lec {r["status"]}"><span class="num">{n}</span><div><b>{html.escape(r["subject"])}</b>'
                f'<br>{html.escape(r["start_time"])} · {html.escape(r["lecture_label"])} · {html.escape(r["teacher_name"])}</div>'
                f'<span class="pill">{r["status"].title()}</span></div>', unsafe_allow_html=True)
        if not found: st.info("No lectures recorded on this date.")
    elif page == "Attendance":
        day = st.date_input("Month", date.today())
        marks = {}
        for r in rows:
            marks.setdefault(r["class_date"], []).append(r["status"])
        grid = "".join(f"<b>{d}</b>" for d in ["Mon","Tue","Wed","Thu","Fri","Sat","Sun"])
        for d in calendar.Calendar().itermonthdates(day.year, day.month):
            s = marks.get(str(d))
            cls = "" if not s else "present" if "present" in s else "absent"
            grid += f'<span class="{cls}">{d.day if d.month == day.month else ""}</span>'
        st.markdown(f'<div class="card"><b>{day:%B %Y}</b><div class="cal">{grid}</div></div>', unsafe_allow_html=True)
        st.caption("Green: attended at least one class. Red: absent in all classes.")
        a, b, c = st.columns(3)
        a.metric("Present", present); b.metric("Absent", total-present); c.metric("Attendance", f"{pct:.1f}%")
    elif page == "Timetable":
        slots = week_for(user)
        for d in DAYS:
            day_slots = [t for t in slots if t["day"] == d]
            if day_slots:
                st.markdown(f"**{d}**")
                for t in day_slots:
                    st.markdown(f'<div class="card">{html.escape(t["start_time"])}-{html.escape(t["end_time"])} · <b>{html.escape(t["subject"])}</b> · {html.escape(t["teacher"] or "")}</div>', unsafe_allow_html=True)
        if not slots: st.info("Timetable not added yet.")
    elif page == "More":
        c1, c2 = st.columns(2)
        c1.button("📢 Notices", on_click=go, args=("Notice",), use_container_width=True)
        c2.button("🪪 ID Card", on_click=go, args=("ID Card",), use_container_width=True)
        render_more(user, pct)
    elif page == "Notice":
        with get_connection() as con:
            notes = con.execute("SELECT title,body,created_at FROM notices WHERE college_id=? AND active=1 ORDER BY id DESC", (college_id(),)).fetchall()
        for n in notes:
            with st.container(border=True):
                st.subheader(n["title"]); st.write(n["body"]); st.caption(n["created_at"])
        if not notes: st.info("No notices yet.")
    else:
        with st.container(border=True):
            st.markdown(f"### {user['full_name']}")
            st.write(f"{user['branch']} · Semester {user['semester']} · Section {user['section']}")
            st.image(make_student_barcode(user["enrollment_id"]), caption=user["enrollment_id"])
            st.caption("Attendance project ID. Not an official college identity card.")
    nav(page)
