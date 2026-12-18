import streamlit as st
from config import APP_TITLE, DB_PATH, COLLEGE_NAME
from database.schema import initialize_database
from views.login import render_login
from views.admin import render_admin
from views.teacher import render_teacher
from views.hod import render_hod
from views.student import render_student

st.set_page_config(page_title=APP_TITLE, page_icon="🎓", layout="wide", initial_sidebar_state="auto")
initialize_database()

def load_css():
    css_path = __import__("pathlib").Path(__file__).parent / "assets" / "style.css"
    st.markdown(f"<style>{css_path.read_text(encoding='utf-8')}</style>", unsafe_allow_html=True)

load_css()

if "user" not in st.session_state:
    render_login()
else:
    user = st.session_state["user"]
    with st.sidebar:
        st.markdown("## 🎓 TIT Attendance")
        st.caption(COLLEGE_NAME)
        st.divider()
        st.markdown(f"**{user['full_name']}**")
        st.caption(user["role"].upper())
        if st.button("Logout", use_container_width=True):
            st.session_state.pop("user", None)
            st.rerun()
        st.divider()
        st.caption("Developed by Ritesh Kumar")
    if user["role"] == "admin":
        render_admin(user)
    elif user["role"] == "teacher":
        render_teacher(user)
    elif user["role"] == "hod":
        render_hod(user)
    elif user["role"] == "student":
        render_student(user)
    else:
        st.error("Unknown account role. Contact administrator.")
