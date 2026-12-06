"""Progress Dashboard - attempt history, score trend, weak topics (owner: A)."""
import streamlit as st

import db

WEAK_LIMIT = 60  # a topic below 60% correct counts as weak

st.title("📈 Progress Dashboard")

attempts = db.list_attempts()  # oldest first, always read fresh from the database

if not attempts:
    st.info("No quiz attempts yet. Pick a note and take a quiz first.")
    if st.button("Go to Notes Library"):
        st.switch_page("pages/1_Notes_Library.py")
    st.stop()

# Note titles by id. A deleted note keeps its attempts, so give it a label.
titles = {note["id"]: note["title"] for note in db.list_notes()}


def note_title(note_id):
    return titles.get(note_id, "(deleted note)")


# ---------------------------------------------------------------- filter
options = ["All notes"] + sorted({note_title(a["note_id"]) for a in attempts})
choice = st.selectbox("Show progress for", options)
if choice != "All notes":
    attempts = [a for a in attempts if note_title(a["note_id"]) == choice]

# ---------------------------------------------------------------- summary numbers
percents = [round(100 * a["score"] / a["total"]) if a["total"] else 0 for a in attempts]

col1, col2, col3 = st.columns(3)
col1.metric("Attempts", len(attempts))
col2.metric("Average score", f"{round(sum(percents) / len(percents))}%")
if len(percents) >= 2:
    col3.metric("Latest score", f"{percents[-1]}%", delta=f"{percents[-1] - percents[-2]}%")
else:
    col3.metric("Latest score", f"{percents[-1]}%")

# ---------------------------------------------------------------- trend chart
st.subheader("Score trend")
trend = [{"Attempt": i + 1, "Score %": p} for i, p in enumerate(percents)]
st.line_chart(trend, x="Attempt", y="Score %")

# ---------------------------------------------------------------- weak topics
st.subheader("Topics across all these attempts")

# Add up correct/total per topic over every attempt.
totals = {}
for a in attempts:
    for topic, counts in db.topic_scores(a["questions"]).items():
        if topic not in totals:
            totals[topic] = {"correct": 0, "total": 0}
        totals[topic]["correct"] += counts["correct"]
        totals[topic]["total"] += counts["total"]

topic_rows = []
for topic, counts in totals.items():
    percent = round(100 * counts["correct"] / counts["total"])
    topic_rows.append({
        "Topic": topic,
        "Correct": counts["correct"],
        "Questions": counts["total"],
        "Score %": percent,
        "Status": "Weak" if percent < WEAK_LIMIT else "OK",
    })
topic_rows.sort(key=lambda row: row["Score %"])  # weakest first

weak = [row["Topic"] for row in topic_rows if row["Status"] == "Weak"]
if weak:
    st.warning("Needs more work: " + ", ".join(weak))
else:
    st.success(f"No weak topics: every topic is at {WEAK_LIMIT}% or more.")

st.dataframe(topic_rows, hide_index=True)
st.bar_chart(topic_rows, x="Topic", y="Score %")

# ---------------------------------------------------------------- history
st.subheader("Attempt history")
history = []
for a, p in zip(attempts, percents):
    history.append({
        "Attempt id": a["id"],
        "Date": a["date"],
        "Note": note_title(a["note_id"]),
        "Difficulty": a["difficulty"],
        "Type": a["qtype"],
        "Score": f"{a['score']}/{a['total']}",
        "Score %": p,
    })
history.reverse()  # newest at the top of the table
st.dataframe(history, hide_index=True)

# Open the full results of any attempt on the Results page.
labels = {row["Attempt id"]: f"#{row['Attempt id']}  {row['Date']}  {row['Note']}  ({row['Score']})"
          for row in history}
picked = st.selectbox("Open the results of an attempt", list(labels), format_func=lambda i: labels[i])
if st.button("View results"):
    st.session_state["last_attempt_id"] = picked
    st.switch_page("pages/4_Results.py")
