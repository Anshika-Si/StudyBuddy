"""Results: score, answer review with explanations, score by topic."""
import streamlit as st

import db
from llm import LLMError, ask_json

st.title("📊 Results")

# ---- pick the attempt (defaults to the one just finished) ----
attempts = db.list_attempts()
if not attempts:
    st.info("No quiz attempts yet. Take a quiz first.")
    st.stop()

ids = [a["id"] for a in attempts]
last = st.session_state.get("last_attempt_id")
attempt = st.selectbox(
    "Attempt",
    attempts,
    index=ids.index(last) if last in ids else len(ids) - 1,
    format_func=lambda a: f"#{a['id']} · {a['date']} · {a['score']}/{a['total']}",
)
questions = attempt["questions"]
note = db.get_note(attempt["note_id"])

# ---- overall score ----
total = len(questions)
score = sum(1 for q in questions if q.get("correct"))
pct = round(100 * score / total) if total else 0
c1, c2, c3 = st.columns(3)
c1.metric("Score", f"{score} / {total}")
c2.metric("Percent", f"{pct}%")
c3.metric("Quiz", f"{attempt['difficulty']} · {attempt['qtype']}")
if note:
    st.caption(f"Note: {note['title']} ({note['subject']})")


# ---- stretch: explain my mistake ----
def explain_mistake(q):
    def validate(data):
        if not isinstance(data, dict):
            raise ValueError("expected a JSON object")
        explanation = str(data.get("explanation", "")).strip()
        excerpt = str(data.get("relevant_excerpt", "")).strip()
        if not explanation:
            raise ValueError("explanation is missing")
        if excerpt not in note["content"]:  # the quote must really be in the notes
            raise ValueError("relevant_excerpt is not copied exactly from the notes")
        return {"explanation": explanation, "relevant_excerpt": excerpt}

    prompt = f"""A student answered a quiz question wrongly. Using ONLY the notes, explain why
the correct answer is right and why their answer is wrong, in 2-3 sentences.
Return JSON: {{"explanation": "...", "relevant_excerpt": "a sentence copied EXACTLY from the notes"}}

Question: {q['question']}
Student's answer: {q.get('user_answer') or 'no answer'}
Correct answer: {q['answer']}

NOTES:
\"\"\"{note['content']}\"\"\""""
    return ask_json(prompt, validate)


# ---- per-question review ----
st.subheader("Review")
for i, q in enumerate(questions):
    with st.container(border=True):
        icon = "✅" if q.get("correct") else "❌"
        st.markdown(f"**{icon} Q{i + 1}. {q['question']}**")
        st.caption(f"Topic: {q.get('topic', 'General')}")
        st.write(f"Your answer: {q.get('user_answer') or '— (no answer / time ran out)'}")
        if not q.get("correct"):
            st.write(f"Correct answer: **{q['answer']}**")
        st.info(q.get("explanation", ""))

        if not q.get("correct") and note:
            key = f"explain_{attempt['id']}_{i}"
            if st.button("🤔 Explain my mistake", key=f"btn_{key}"):
                with st.spinner("Asking the AI..."):
                    try:
                        st.session_state[key] = explain_mistake(q)
                    except LLMError as e:
                        st.error(f"⚠️ {e}")
            if key in st.session_state:
                st.write(st.session_state[key]["explanation"])
                st.markdown(f"> 📌 From your notes: *{st.session_state[key]['relevant_excerpt']}*")

# ---- score by topic ----
st.subheader("Score by topic")
by_topic = db.topic_scores(questions)
rows = [
    {"Topic": t, "Correct": s["correct"], "Total": s["total"],
     "Percent": f"{round(100 * s['correct'] / s['total'])}%" if s["total"] else "-"}
    for t, s in by_topic.items()
]
st.dataframe(rows, hide_index=True, use_container_width=True)

topic_total = sum(s["total"] for s in by_topic.values())
topic_correct = sum(s["correct"] for s in by_topic.values())
if topic_total == total and topic_correct == score:
    st.success(f"Topic scores add up to the total ({topic_correct}/{topic_total}).")
else:
    st.warning(f"Topic scores ({topic_correct}/{topic_total}) do not match the total ({score}/{total}).")

# ---- next steps ----
st.divider()
b1, b2 = st.columns(2)
if b1.button("🔁 Retry quiz on this note"):
    st.session_state["selected_note_id"] = attempt["note_id"]
    st.switch_page("pages/3_Quiz.py")
if b2.button("📈 Go to Dashboard", type="primary"):
    st.switch_page("pages/5_Dashboard.py")