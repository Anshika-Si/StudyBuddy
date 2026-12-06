# PROMPTS.md

Each member lists their most important prompts and one place where the AI got it wrong.

## Anshika (@Anshika-Si) - app.py, Storage (db.py), Notes Library, Progress Dashboard

### Key prompts
1. Shared contract prompt - fixed the db.py function names, the question and attempt formats,
   the navigation keys (selected_note_id, last_attempt_id) and the secrets rules for all
   3 members, so B and C could build against my storage layer without waiting for it.
2. "Analyse the problem statement, the preparation guide and the data pack. I am member A.
   Build app.py, db.py, pages/1_Notes_Library.py and pages/5_Dashboard.py using exactly the
   shared contract. Use only streamlit and sqlite3, keep it simple, I must explain every line."
   - produced the storage layer, both screens, .gitignore, .env.example and requirements.txt.
3. Data rules in db.py: "save_attempt is the only place that sets 'correct'; a timed-out
   answer (None) counts as wrong; topic_scores totals must add up to the overall total;
   use ? placeholders in every SQL query." - turned the business rules into one place in code.
4. Dashboard prompt: "Show attempt history, a score trend chart and weak topics across all
   attempts. A topic is weak below 60% correct. Handle zero attempts and deleted notes
   without crashing." - produced the Progress Dashboard.
5. Self-review: "Check the code against every rule in the problem statement and the guide,
   list what passes and what is limited, and explain how to defend each part." - a
   rule-by-rule checklist (all passed) and six known limits I can explain.

### Where the AI got it wrong
- What it suggested: the sidebar switch "Test: simulate bad LLM output" was created with
  `st.sidebar.checkbox(..., key="simulate_bad")`.
- How I noticed: testing in the browser - after ticking the switch on Notes Library, it was
  off again on the Quiz and Study View pages, so the bad-output demo would not have worked.
- Why it happened: Streamlit removes a widget's key when the user changes page.
- How I fixed it: the value is copied into our own `st.session_state["simulate_bad"]` key,
  with `st.session_state.get("simulate_bad", False)` as the starting value.
- How I checked: ticked the switch, moved to the Quiz and Study View pages and saw the
  warning still shown; unticked it and the warning disappeared.

## Devansh (@theycallme-witty) - llm.py, Study View, Results

### Key prompts
1. llm.py prompt: "Write ask_json(prompt, validate_fn). Call the model, strip ``` fences,
   json.loads the reply, then run validate_fn. On failure, retry with the error message
   added to the prompt, up to 3 tries in total, then raise LLMError with a clear message.
   Read the key, base URL and model from .env." - one safe entry point for every LLM call.
2. Study View prompt: "Using ONLY the note below, return JSON with summary, key_concepts and
   at least 8 flashcards (front, back). No blank fields." - with a validator that checks
   the count and the fields before anything is shown.
3. Caching: "Check get_study_cache first; only call the LLM if nothing is saved, then save
   with save_study_cache." - a refresh does not trigger a new AI call.
4. Results prompt: "Load the attempt from the database, show the score, each question with
   the correct answer and explanation, and the score by topic; check that the topic totals
   equal the overall total."
5. "Explain my mistake" prompt: "Explain why the answer is wrong using ONLY the notes, and
   quote the exact sentence from the notes." - the quote is checked against the note text.

### Where the AI got it wrong
- What it suggested: the default OpenAI client settings, which wait up to 10 minutes and
  retry silently on their own.
- How I noticed: with a slow or failing API the app looked frozen, with no message.
- How I fixed it: `timeout=30` and `max_retries=0` on the client, so my own ask_json loop
  controls retries (3 tries, a 2-second wait after API errors, then a clear st.error message).
- A second mistake: the AI caught `ValueError` before `json.JSONDecodeError`. Because
  JSONDecodeError is a subclass of ValueError, the order matters; I put JSONDecodeError first.
- How I checked: a wrong base URL and a wrong model name (404 and 400 errors) and the
  "Simulate bad LLM output" switch all ended in a clear message, not a crash.

## Rupak Ganvir (@RupakGanvir) - Quiz Setup & Quiz (AI generation + validation)

### Key prompts
1. Shared contract prompt - fixed function names and data shapes for all 3 members;
   I added "type" and "source" to the question format and made save_attempt the only
   place that decides "correct".
2. "Write quiz_validator.py ... A question is kept only if: (8 numbered rules) ...
   add tests ... keep it simple, I must explain every line." - turned the business rules
   into checks the code enforces.
3. Follow-up fix: "match answer and topic ignoring case but keep the official spelling,
   accept number options, drop sources under 4 words, add tests." - fixes from my review.
4. Quiz prompt sent to the LLM: "Using ONLY the notes below ... topic must be one of the
   ## headings ... source must be one exact sentence copied from the notes ... return ONLY JSON."
5. Quiz flow: one question at a time, timer with st.fragment, go_next(expected_index) so the
   timer and the Next button can't both move forward, answers saved by position, no double submit.

### Where the AI got it wrong
- What it suggested: exact-match checks for answer and topic, number options treated as empty,
  and a 1-2 word "source" accepted as proof.
- How I noticed: testing against the real notes - "udp" vs "UDP" and "tcp vs udp" vs
  "TCP vs UDP" would wrongly drop good questions and split topic scores; "80 HTTP" proved nothing.
- How I fixed it: follow-up prompt for case-insensitive matching (keeping the note's spelling),
  numbers as text, and a 4-word minimum for sources.
- How I checked: 4 new tests (10/10 passing) and a manual run on the Networks and OS notes.
