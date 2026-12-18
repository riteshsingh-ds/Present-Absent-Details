import pandas as pd
import streamlit as st
from services import campus
from services.auth_service import list_branches

def render_campus_admin(branch=None):
    t1, t2, t3 = st.tabs(["Timetable", "Fees", "Grievances"])
    with t1, st.form("slot", clear_on_submit=True):
        a, b, c = st.columns(3)
        br = branch or a.selectbox("Branch", list_branches() or ["-"])
        sem, sec = b.text_input("Semester"), c.text_input("Section")
        day = a.selectbox("Day", campus.DAYS); s, e = b.text_input("Start (10:10)"), c.text_input("End (11:10)")
        sub, tea = a.text_input("Subject"), b.text_input("Teacher")
        if st.form_submit_button("Add lecture", type="primary"):
            if all([sem, sec, s, e, sub]): campus.add_slot(br, sem, sec, day, s, e, sub, tea); st.success("Added.")
            else: st.error("Fill semester, section, times and subject.")
    with t2:
        if branch: st.info("Fees are managed by the admin.")
        else:
            with st.form("fee", clear_on_submit=True):
                a, b, c, d = st.columns(4)
                en, head = a.text_input("Enrollment"), b.selectbox("Fee", ["Tuition","Bus","Book","Training","Uniform","T-shirt"])
                due, paid = c.number_input("Total due", 0.0), d.number_input("Paid", 0.0)
                if st.form_submit_button("Save fee", type="primary"):
                    try: campus.set_fee(en, head, due, paid); st.success("Saved.")
                    except ValueError as exc: st.error(str(exc))
    with t3:
        rows = campus.grievances()
        if branch: rows = [r for r in rows if r["branch"] == branch]
        for r in rows:
            with st.container(border=True):
                st.write(f"**{r['name']}** ({r['enrollment']}) · {r['created_at']} · {r['status']}"); st.write(r["body"])
                if r["status"] == "open" and st.button("Mark resolved", key=f"g{r['id']}"):
                    campus.resolve(r["id"]); st.rerun()
        if not rows: st.info("No grievances.")

def render_more(user, pct):
    t1, t2, t3, t4 = st.tabs(["Fees", "Exam", "Help", "Info"])
    fees = campus.fees_for(user["id"]); pending = sum(f["pending"] for f in fees)
    with t1:
        if fees: st.dataframe(pd.DataFrame(fees), hide_index=True, use_container_width=True)
        else: st.info("No fee record yet.")
        st.metric("Pending", f"₹{pending:,.0f}")
    with t2:
        ok = pending <= 0 and pct >= 75
        (st.success if ok else st.error)(f"{'Eligible' if ok else 'Not eligible'} · Fee pending ₹{pending:,.0f} · Attendance {pct:.1f}%")
    with t3:
        msg = st.text_area("Write your grievance", max_chars=1000)
        if st.button("Submit", type="primary") and msg.strip():
            campus.add_grievance(user["id"], msg); st.success("Sent to admin.")
        for g in campus.grievances(user["id"]): st.caption(f"{g['created_at']} · {g['status']}: {g['body']}")
    with t4: st.write("Events, scholarships, medical and campus-drive updates appear in **Notice**.")
