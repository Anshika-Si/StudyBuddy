import time
import streamlit as st

from db import list_notes, get_note
from llm import ask_json, LLMError
from quiz_validator import validate_quiz


def get_topics(content):
    """Return the text of every line starting with '## '."""
    topics = []
    for line in content.splitlines():
        if line.startswith("## "):
            topic = line[3:].strip()
            if topic:
                topics.append(topic)
    return topics


def build_prompt(content, n, difficulty, qtype, topics):
    """Build the prompt asking the LLM for quiz questions in JSON."""
    topics_text = ", ".join(topics) if topics else "none"
    return (
        f"Using ONLY the notes below, write {n} {qtype} questions at {difficulty} level.\n"
        f"Every question must be answerable from the notes.\n"
        f"topic must be one of: {topics_text}  (if there are no topics, use a 2-3 word topic from the notes).\n"
        f'For mcq give exactly 4 different options; for true_false the options are ["True", "False"].\n'
        f"answer must exactly match one of the options.\n"
        f"source must be one exact sentence copied word for word from the notes.\n"
        f"Return ONLY JSON, no extra text, in this format:\n"
        f'{{"questions": [{{"id": 1, "type": "...", "topic": "...", "question": "...",\n'
        f'"options": ["..."], "answer": "...", "explanation": "...", "source": "..."}}]}}\n'
        f"NOTES:\n"
        f"{content}"
    )


st.title("📝 Quiz")

# Temporary view when a quiz has started, so we can test the setup output
if st.session_state.get("quiz_started") is True:
    st.json(st.session_state["quiz_questions"])
    if st.button("Cancel quiz"):
        # Remove every quiz_ key from session_state and reload the setup screen
        for key in list(st.session_state.keys()):
            if key.startswith("quiz_"):
                del st.session_state[key]
        st.rerun()
    st.stop()

# 1. Load notes and stop if the user has not added any yet
notes = list_notes()
if not notes:
    st.info("Add a note first")
    if st.button("Go to Notes Library"):
        st.switch_page("pages/1_Notes_Library.py")
    st.stop()

# 2. Pick a note by title, defaulting to selected_note_id if it exists
note_ids = [n["id"] for n in notes]
note_titles = {n["id"]: n["title"] for n in notes}
saved_id = st.session_state.get("selected_note_id")
default_index = note_ids.index(saved_id) if saved_id in note_ids else 0

selected_note_id = st.selectbox(
    "Choose a note",
    note_ids,
    index=default_index,
    format_func=lambda nid: note_titles[nid],
)
note = get_note(selected_note_id)

# 3. Quiz settings inputs
n = st.slider("Number of questions", min_value=5, max_value=10, value=5)
difficulty = st.selectbox("Difficulty", ["easy", "medium", "hard"])
qtype_label = st.selectbox("Question type", ["MCQ", "True/False"])
qtype = "mcq" if qtype_label == "MCQ" else "true_false"
seconds = st.number_input("Seconds per question", min_value=10, max_value=120, value=30)

# 4 & 5. Extract ## headings as topics and prepare the prompt
topics = get_topics(note["content"])
prompt = build_prompt(note["content"], n, difficulty, qtype, topics)

# 6 & 7. Generate and validate the quiz when Start quiz is clicked
if st.button("Start quiz"):
    try:
        with st.spinner("Making your quiz..."):
            questions = ask_json(
                prompt,
                lambda d: validate_quiz(d, n, qtype, note["content"], topics),
            )
    except LLMError as err:
        st.error(f"{err}. Please click Start quiz again.")
    else:
        st.session_state["quiz_questions"] = questions
        st.session_state["quiz_index"] = 0
        st.session_state["quiz_note_id"] = selected_note_id
        st.session_state["quiz_difficulty"] = difficulty
        st.session_state["quiz_qtype"] = qtype
        st.session_state["quiz_seconds"] = seconds
        st.session_state["quiz_q_start"] = time.time()
        st.session_state["quiz_started"] = True
        st.session_state["quiz_submitted"] = False
        st.rerun()
