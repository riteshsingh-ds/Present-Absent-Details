import csv, io
import pandas as pd
import streamlit as st
from services.insights import report, import_students
from services.auth_service import list_branches
from utils.export import rows_to_csv

def render_reports(branch=None):
    st.subheader("Student attendance search")
    a, b, c = st.columns(3)
    br = branch or a.selectbox("Branch", ["All"] + list_branches())
    sec = b.text_input("Section (blank = all)").strip()
    q = c.text_input("Name / enrollment / scan ID card")
    rows = report(None if br == "All" else br, sec or None, q)
    if st.checkbox("Show only below 75%"):
        rows = [r for r in rows if r["status"].startswith("LOW")]
    if st.checkbox("Show only students who bunked"):
        rows = [r for r in rows if r["bunked"]]
    st.dataframe(pd.DataFrame(rows), use_container_width=True, hide_index=True,
                 column_config={"percent": st.column_config.ProgressColumn("Attendance %", min_value=0, max_value=100, format="%.1f")})
    if rows: st.download_button("Download CSV", rows_to_csv(rows), "attendance_report.csv", "text/csv")

def render_import():
    st.subheader("Bulk add students (CSV)")
    st.caption("Columns: name, enrollment, branch, year (e.g. 2nd Year), semester, section, password (8+ characters)")
    f = st.file_uploader("Student CSV", type="csv")
    if f and st.button("Import students", type="primary"):
        ok, errors = import_students(list(csv.DictReader(io.StringIO(f.getvalue().decode("utf-8-sig")))))
        st.success(f"{ok} students added. Login username is the enrollment number.")
        for e in errors[:20]: st.error(e)
