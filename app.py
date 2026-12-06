"""app.py - entry point of StudyBuddy (owner: A).

Run with:  streamlit run app.py

This file runs on EVERY page (it is the router), so the sidebar below
is shown everywhere and the database is always ready.
"""
import streamlit as st

import db

st.set_page_config(page_title="StudyBuddy", page_icon="📘", layout="wide")

# Create tables and load the 3 sample notes on first run.
db.init_db()

# The 5 screens. The file paths are the same ones used by st.switch_page().
pages = [
    st.Page("pages/1_Notes_Library.py", title="Notes Library", icon="📚", default=True),
    st.Page("pages/2_Study_View.py", title="Study View", icon="🧠"),
    st.Page("pages/3_Quiz.py", title="Quiz", icon="📝"),
    st.Page("pages/4_Results.py", title="Results", icon="✅"),
    st.Page("pages/5_Dashboard.py", title="Progress Dashboard", icon="📈"),
]
current_page = st.navigation(pages)

# ---------------------------------------------------------------- sidebar
st.sidebar.title("📘 StudyBuddy")

# Single user with a profile name, saved in the database.
saved_name = db.get_profile_name()
name = st.sidebar.text_input("Profile name", value=saved_name)
if name.strip() and name.strip() != saved_name:
    db.set_profile_name(name.strip())

# Test switch for the demo: llm.py reads st.session_state["simulate_bad"].
# We copy the checkbox value into our own session_state key (instead of
# using key="simulate_bad"), because Streamlit forgets widget keys when you
# change page. Our own key is kept until the browser is refreshed.
st.session_state["simulate_bad"] = st.sidebar.checkbox(
    "Test: simulate bad LLM output",
    value=st.session_state.get("simulate_bad", False),
)
if st.session_state["simulate_bad"]:
    st.sidebar.warning("Bad LLM output is being simulated.")

current_page.run()
