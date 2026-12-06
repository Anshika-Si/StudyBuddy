"""Study View: AI summary, key concepts and flip-style flashcards for one note."""
import streamlit as st

import db
from llm import LLMError, ask_json

st.title("📖 Study View")

# ---- pick the note ----
notes = db.list_notes()
if not notes:
    st.info("No notes yet. Add one in the Notes Library first.")
    st.stop()

ids = [n["id"] for n in notes]
selected = st.session_state.get("selected_note_id")
note = st.selectbox(
    "Note",
    notes,
    index=ids.index(selected) if selected in ids else 0,
    format_func=lambda n: f"{n['title']} ({n['subject']})",
)
st.session_state["selected_note_id"] = note["id"]

with st.expander("Show note text"):
    st.markdown(note["content"])


# ---- LLM prompt + validation ----
def build_prompt(text):
    return f"""Using ONLY the notes below, create study material.
Return JSON exactly in this shape:
{{"summary": "4-6 sentence summary",
  "key_concepts": ["concept: one-line explanation", "..."],
  "flashcards": [{{"front": "question", "back": "short answer"}}]}}
Rules:
- at least 8 flashcards (aim for 10), spread across all "## " sections of the notes
- key concepts should follow the "## " sections
- every fact must come from the notes; add nothing from outside

NOTES:
\"\"\"{text}\"\"\""""


def validate_study(data):
    """Return cleaned study data or raise ValueError explaining what is wrong."""
    if not isinstance(data, dict):
        raise ValueError("expected a JSON object")
    summary = str(data.get("summary", "")).strip()
    if not summary:
        raise ValueError("summary is missing")
    raw_concepts = data.get("key_concepts", [])
    if not isinstance(raw_concepts, list):
        raise ValueError("key_concepts must be a list")
    concepts = [str(c).strip() for c in raw_concepts if str(c).strip()]
    if not concepts:
        raise ValueError("key_concepts is empty")
    cards = []
    for c in data.get("flashcards", []) or []:
        if isinstance(c, dict):
            front = str(c.get("front", "")).strip()
            back = str(c.get("back", "")).strip()
            if front and back:
                cards.append({"front": front, "back": back})
    if len(cards) < 8:
        raise ValueError(f"need at least 8 valid flashcards, got {len(cards)}")
    return {"summary": summary, "key_concepts": concepts, "flashcards": cards}


def generate():
    """Call the LLM, save to cache. Returns True on success."""
    with st.spinner("Asking the AI for a summary and flashcards..."):
        try:
            data = ask_json(build_prompt(note["content"]), validate_study)
        except LLMError as e:
            st.error(f"⚠️ {e}")
            return False
    db.save_study_cache(note["id"], data)
    for key in [k for k in st.session_state if k.startswith(f"flip_{note['id']}_")]:
        del st.session_state[key]  # show fronts again for new cards
    return True


# ---- page body ----
study = db.get_study_cache(note["id"])
if study is None:
    if st.button("✨ Generate summary & flashcards", type="primary") and generate():
        st.rerun()
    st.stop()

st.subheader("Summary")
st.write(study["summary"])

st.subheader("Key concepts")
for concept in study["key_concepts"]:
    st.markdown(f"- {concept}")

cards = study["flashcards"]
st.subheader(f"Flashcards ({len(cards)})")
cols = st.columns(2)
for i, card in enumerate(cards):
    key = f"flip_{note['id']}_{i}"
    flipped = st.session_state.get(key, False)
    with cols[i % 2]:
        with st.container(border=True):
            st.caption(f"Card {i + 1} · {'Answer' if flipped else 'Question'}")
            st.markdown(f"**{card['back'] if flipped else card['front']}**")
            if st.button("🔄 Flip", key=f"btn_{key}"):
                st.session_state[key] = not flipped
                st.rerun()

st.divider()
c1, c2 = st.columns(2)
if c1.button("♻️ Regenerate") and generate():
    st.rerun()
if c2.button("📝 Take a quiz on this note", type="primary"):
    st.switch_page("pages/3_Quiz.py")