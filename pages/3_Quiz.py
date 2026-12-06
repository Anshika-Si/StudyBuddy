import time
import streamlit as st

from db import list_notes, get_note, save_attempt
from llm import ask_json, LLMError
from quiz_validator import validate_quiz

# Limit note length sent to the LLM to stay under free-tier token limits
MAX_NOTE_CHARS = 6000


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


def clear_quiz_state():
    """Remove all quiz_ and q_ keys from session_state."""
    for key in list(st.session_state.keys()):
        if key.startswith("quiz_") or key.startswith("q_"):
            del st.session_state[key]


def finish_quiz():
    """Save the quiz attempt once, clean up state, and go to Results."""
    # Stop double submits if finish_quiz is triggered twice
    if st.session_state.get("quiz_submitted") is True:
        return
    st.session_state["quiz_submitted"] = True

    attempt_id = save_attempt(
        st.session_state["quiz_note_id"],
        st.session_state["quiz_difficulty"],
        st.session_state["quiz_qtype"],
        st.session_state["quiz_questions"],
    )
    st.session_state["last_attempt_id"] = attempt_id
    clear_quiz_state()
    st.switch_page("pages/4_Results.py")


def go_next(expected_index):
    """Record the current answer and move to the next question or finish."""
    # Do nothing if quiz_index already moved (prevents timer + button double move)
    if st.session_state.get("quiz_index") != expected_index:
        return

    questions = st.session_state["quiz_questions"]
    choice = st.session_state.get(f"q_{expected_index}")
    questions[expected_index]["user_answer"] = choice

    if expected_index + 1 < len(questions):
        st.session_state["quiz_index"] = expected_index + 1
        st.session_state["quiz_q_start"] = time.time()
    else:
        finish_quiz()


@st.fragment(run_every=1)
def show_timer(expected_index):
    """Show seconds left for the current question and auto-advance at 0."""
    if st.session_state.get("quiz_index") != expected_index:
        return

    elapsed = time.time() - st.session_state["quiz_q_start"]
    remaining = st.session_state["quiz_seconds"] - elapsed
    seconds_left = max(0, int(remaining))
    st.write(f"Time left: {seconds_left}s")

    # When time runs out, record the current choice (or None) and move on
    if remaining <= 0:
        go_next(expected_index)
        st.rerun()


st.title("📝 Quiz")

# Show the active quiz when quiz_started is True
if st.session_state.get("quiz_started") is True:
    questions = st.session_state["quiz_questions"]
    quiz_index = st.session_state["quiz_index"]
    current_q = questions[quiz_index]

    # 1. Question header, topic, and text
    st.subheader(f"Question {quiz_index + 1} of {len(questions)}")
    st.caption(f"Topic: {current_q['topic']}")
    st.write(current_q["question"])

    # 2. Radio options with no default and a per-question key
    st.radio(
        "Choose an answer:",
        current_q["options"],
        index=None,
        key=f"q_{quiz_index}",
    )

    # 3. Live countdown timer for this question
    show_timer(quiz_index)

    # 4. Next / Submit button
    is_last = quiz_index + 1 == len(questions)
    button_label = "Submit" if is_last else "Next"
    if st.button(button_label):
        go_next(quiz_index)
        st.rerun()

    # 7. Cancel quiz without saving
    if st.button("Cancel quiz"):
        clear_quiz_state()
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

# 4 & 5. Extract ## headings as topics and prepare the prompt (trim long notes for the LLM)
topics = get_topics(note["content"])
note_for_prompt = note["content"][:MAX_NOTE_CHARS]
if len(note["content"]) > MAX_NOTE_CHARS:
    st.caption("This note is long, so the quiz uses its first part.")
prompt = build_prompt(note_for_prompt, n, difficulty, qtype, topics)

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
