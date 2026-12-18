from pathlib import Path
import streamlit as st
from services.auth_service import admin_exists, create_first_admin, authenticate
from components.ui import hero

def render_login():
    logo = Path(__file__).parents[1] / "assets" / "logo.png"
    if logo.exists(): st.image(str(logo), width=110)
    hero("TIT Attendance Portal", "Secure attendance management • Technocrats Institute of Technology, Bhopal")
    if not admin_exists():
        st.info("Create the first administrator account. This account controls users, attendance sessions and reports.")
        left, center, right = st.columns([1, 1.25, 1])
        with center:
            with st.form("first_admin_form"):
                st.subheader("Initial administrator setup")
                full_name = st.text_input("Administrator full name", placeholder="Enter your full name")
                username = st.text_input("Admin username", placeholder="Choose a username")
                password = st.text_input("Password", type="password", placeholder="Minimum 10 characters")
                confirm = st.text_input("Confirm password", type="password", placeholder="Re-enter password")
                submitted = st.form_submit_button("Create administrator", type="primary", use_container_width=True)
            if submitted:
                if password != confirm:
                    st.error("Passwords do not match.")
                else:
                    try:
                        create_first_admin(full_name, username, password)
                        st.success("Administrator created. Please log in.")
                        st.rerun()
                    except Exception as exc:
                        st.error(str(exc))
        return
    left, center, right = st.columns([1, 1.0, 1])
    with center:
        with st.form("login_form"):
            st.subheader("Sign in")
            username = st.text_input("Username", placeholder="Enter username")
            password = st.text_input("Password", type="password", placeholder="Enter password")
            submitted = st.form_submit_button("Login", type="primary", use_container_width=True)
        if submitted:
            user = authenticate(username, password)
            if user:
                st.session_state["user"] = user
                st.rerun()
            else:
                st.error("Invalid username or password, or account is inactive.")
