"""Notes Library - add, list and delete notes (owner: A)."""
import streamlit as st

import db

st.title("📚 Notes Library")
st.caption(f"Welcome, {db.get_profile_name()}! Add notes, then study or take a quiz.")

# ---------------------------------------------------------------- add a note
st.subheader("Add a note")
upload_tab, paste_tab = st.tabs(["Upload a file", "Paste text"])

with upload_tab:
    uploaded = st.file_uploader("Choose a .md or .txt file", type=["md", "txt"])
    if uploaded is not None:
        try:
            text = uploaded.read().decode("utf-8")
        except UnicodeDecodeError:
            text = ""  # not a normal text file

        if not text.strip():
            st.error("This file is empty or is not a UTF-8 text file.")
        else:
            # Suggest a title and subject from the "# " heading of the file.
            title, subject = db.title_and_subject(text, uploaded.name.rsplit(".", 1)[0])
            with st.form("upload_form"):
                title = st.text_input("Title", value=title)
                subject = st.text_input("Subject", value=subject)
                st.text_area("Preview", value=text, height=150, disabled=True)
                if st.form_submit_button("Save note"):
                    if title.strip() and subject.strip():
                        db.add_note(title.strip(), subject.strip(), text)
                        st.success(f"Saved '{title.strip()}'.")
                    else:
                        st.error("Title and subject cannot be empty.")

with paste_tab:
    # clear_on_submit empties the boxes after a successful save.
    with st.form("paste_form", clear_on_submit=True):
        title = st.text_input("Title")
        subject = st.text_input("Subject")
        content = st.text_area("Notes", height=200, placeholder="Paste your notes here...")
        if st.form_submit_button("Save note"):
            if title.strip() and subject.strip() and content.strip():
                db.add_note(title.strip(), subject.strip(), content.strip())
                st.success(f"Saved '{title.strip()}'.")
            else:
                st.error("Please fill in title, subject and notes.")

# ---------------------------------------------------------------- list notes
st.subheader("Your notes")
notes = db.list_notes()  # always read fresh from the database

search = st.text_input("Search by title or subject", placeholder="e.g. DBMS")
if search.strip():
    word = search.strip().lower()
    notes = [n for n in notes if word in n["title"].lower() or word in n["subject"].lower()]

if not notes:
    st.info("No notes found. Add one above.")

for note in notes:
    with st.container(border=True):
        st.markdown(f"**{note['title']}**")
        st.caption(
            f"Subject: {note['subject']}  |  Added: {note['created_at']}  |  "
            f"{len(note['content'].split())} words"
        )
        with st.expander("Show notes"):
            st.markdown(note["content"])

        col1, col2, col3 = st.columns(3)
        if col1.button("🧠 Study", key=f"study_{note['id']}"):
            st.session_state["selected_note_id"] = note["id"]
            st.switch_page("pages/2_Study_View.py")
        if col2.button("📝 Quiz", key=f"quiz_{note['id']}"):
            st.session_state["selected_note_id"] = note["id"]
            st.switch_page("pages/3_Quiz.py")

        # Deleting takes two clicks, so a note is not removed by accident.
        if st.session_state.get("confirm_delete") == note["id"]:
            col3.warning("Delete this note?")
            yes, no = col3.columns(2)
            if yes.button("Yes", key=f"yes_{note['id']}"):
                db.delete_note(note["id"])
                st.session_state.pop("confirm_delete", None)
                if st.session_state.get("selected_note_id") == note["id"]:
                    st.session_state.pop("selected_note_id", None)
                st.rerun()
            if no.button("No", key=f"no_{note['id']}"):
                st.session_state.pop("confirm_delete", None)
                st.rerun()
        elif col3.button("🗑️ Delete", key=f"delete_{note['id']}"):
            st.session_state["confirm_delete"] = note["id"]
            st.rerun()
